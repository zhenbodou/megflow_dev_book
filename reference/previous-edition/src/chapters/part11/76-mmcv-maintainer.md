# 第 76 章 用真实 MMCV C 头文件调试回调与关流生命周期

> **这一节要做出的具体结果**：编译一个真实 C 调用方，包含 `mmcv_init_framework → create_stream_handle → register_algorithm_result_callback → send_stream_frame → flush → release_stream_handle → deinit`；用两个 stub 复现“send 成功但 flush 丢回调”和“flush 正确交付”的差异。起始 stub 回调数为 0，完成 stub 为 1。
>
> **前置**：第 45、46 章；C 指针/结构体/回调基础。
>
> **边界**：本实验使用**从参考源码复制的真实头文件**，但链接的是教学 stub，不是 `libmmcv_core.so`。它验证 ABI 声明、所有权和生命周期推理，不代表真实设备/算法包通过。

## 76.1 前置条件与起始状态

```bash
test -f "${MEGFLOW_STAND_ROOT:-../../../code/megflow_stand}/mmcv/mmcv-common/include/interface.h" && echo OK
cc --version | head -1
```

实验文件：

```text
labs/mmcv-c-harness/headers/common_struct.h   从参考源码复制
labs/mmcv-c-harness/headers/interface.h       从参考源码复制
labs/mmcv-c-harness/harness.c                 C 调用方
labs/mmcv-c-harness/stub_start.c              丢回调的反例
labs/mmcv-c-harness/stub_solution.c           正确交付
```

先读 C 调用方：

```c
{{#include ../../../labs/mmcv-c-harness/harness.c}}
```

## 76.2 先复现失败

```bash
cd <book-root>
./labs/mmcv-c-harness/run_lab.sh
```

**真实结果**：

```text
== START (expected failure) ==
callbacks=0
exit=1
== SOLUTION (expected pass) ==
callbacks=1
exit=0
LAB OK: start lost the callback, solution delivered it
```

这复现了第 76.3 节的真实症状：`send` 返回成功，调用方却收不到结果。原因不是发送失败，而是 **flush/release 没有把已排队的结果交给回调**。

## 76.3 从 C 头文件读契约

打开真实头文件（实验目录里的是副本）：

```text
mmcv/mmcv-common/include/interface.h
mmcv/mmcv-common/include/common_struct.h
```

关键声明：

```c
typedef void (*MMCV_ALGORITHM_RESULT_CALLBACK)(MMCV_STREAM_HANDLE_T handle,
                                               MMCV_ALGORITHM_RESULT_S *algorithm_result,
                                               void *user_data);

MMCV_RET_CODE_E mmcv_register_algorithm_result_callback(...);
MMCV_RET_CODE_E mmcv_send_stream_frame(MMCV_STREAM_HANDLE_T handle,
                                       const MMCV_FRAME_S *frame);
MMCV_RET_CODE_E mmcv_stream_flush(MMCV_STREAM_HANDLE_T handle);
MMCV_RET_CODE_E mmcv_release_stream_handle(MMCV_STREAM_HANDLE_T handle);
MMCV_RET_CODE_E mmcv_release_algorithm_result(MMCV_ALGORITHM_RESULT_S *algorithm_result);
```

结果结构：

```c
typedef struct {
    size_t frame_id;
    MMCV_META_INFO_S* meta_info;
    size_t meta_info_size;
    MMCV_URI_IMAGE_S* images;
    size_t images_size;
    MMCV_OBJECT_ITEM_S * objects;
    size_t objects_size;
    void *user_data;
} MMCV_ALGORITHM_RESULT_S;
```

要点：

1. `user_data` 在 `send` 时随帧传入，又在结果里出现；调用方要用它关联请求。
2. 回调收到的是结果快照，调用方必须 `mmcv_release_algorithm_result`。
3. `flush` 的语义不是“清空队列”，而是“把已完成/排队结果交付并结束”。具体实现要看 Rust 侧。

## 76.4 读 Rust 侧如何排队/回调

打开：

```text
mmcv/mmcv-core/src/stream.rs
mmcv/mmcv-core/src/callback.rs
mmcv/mmcv-core/src/dispatcher.rs
```

读的时候只回答四个问题：

1. `send` 之后，帧/结果由谁持有？
2. `flush` 发出什么信号？谁等待？
3. 回调任务在哪个线程/任务里执行？
4. `release_stream_handle` 返回后，是否还可能有回调？

本实验的 stub 故意把第 2/4 问做错：`send` 排队结果，`flush` 不交付，`release` 直接释放队列。完成版在 `flush` 和 `release` 都调用 `drain`：

```c
static void drain(lab_stream_t *stream) {
    if (stream->pending == NULL) return;
    MMCV_ALGORITHM_RESULT_S *result = stream->pending;
    stream->pending = NULL;
    if (stream->callback != NULL) {
        stream->callback((MMCV_STREAM_HANDLE_T)stream, result,
                         stream->registered_user_data);
    } else {
        free(result);
    }
}
```

注意：`drain` 把 `result` 交给回调后，不再 `free`；回调负责 `release_algorithm_result`。这是所有权转移，不是双重释放。

## 76.5 修改解释

起始 `flush`：

```c
MMCV_RET_CODE_E mmcv_stream_flush(MMCV_STREAM_HANDLE_T handle) {
    ...
    /* BUG: flush does not deliver pending results. */
    return MMCV_RET_SUCCESS;
}
```

起始 `release`：

```c
free(stream->pending);
stream->magic = 0;
free(stream);
```

完成版：

- `flush` → `drain(stream)`；
- `release` → `drain(stream)` 后再释放 stream；
- `drain` 先清空 `pending`，再回调，避免回调重入时重复交付；
- 没有回调时释放结果，避免泄漏。

完整完成 stub：

```c
{{#include ../../../labs/mmcv-c-harness/stub_solution.c}}
```

## 76.6 验证

```bash
./labs/mmcv-c-harness/run_lab.sh
```

应看到：

```text
START callbacks=0 exit=1
SOLUTION callbacks=1 exit=0
LAB OK
```

`callbacks=1` 证明：

- 回调注册生效；
- `user_data` 匹配；
- `frame_id` 从 send 传到 result；
- flush 交付了结果；
- 回调释放后没有崩溃。

## 76.7 失败分支

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `interface.h: No such file` | `-I` 路径不对 | 检查 `headers/` 与编译命令 |
| `undefined reference to mmcv_*` | 只编了 harness，没链 stub | 同时编译 `stub_*.c` |
| `callbacks=0` | flush 未 drain / 回调未注册 / user_data 不匹配 | 先加计数日志，再查 drain/注册 |
| 段错误 | 回调后 stub 又 `free(result)` | 所有权转移后不要重复释放 |
| 回调两次 | flush 和 release 都 drain 且未清 pending | drain 先 `pending=NULL` |
| 没有 flush 也能过 | 测试没覆盖“send 后直接 release” | 增加 release-only 用例 |
| C++ 编译失败 | 头文件用 C 链接 | `extern "C"`/按头文件宏编译 |

## 76.8 与真实 MMCV 的差距

本实验**没有**：

- 解包真实 `.pkg` 到 `deployment_path`；
- 调用 `libmmcv_core.so`；
- 运行真实图/模型；
- 设备内存/线程优先级。

真实接入时：

1. 用真实头文件与库编译/链接；
2. `mmcv_init_framework` 的 `package_path`/`deployment_path` 必须是有效包；
3. 回调内部不要持锁做重活；
4. `release_stream_handle` 返回后是否允许迟到回调，要由实现/需求定义；
5. 用 `/proc/<pid>/maps` 确认实际库来源。

## 76.9 练习与完整答案

### 练习 1：两帧回调

要求：send 两个不同 `frame_id`，flush 后 `callbacks=2`。

参考：`stub` 把 `pending` 改成数组/链表；或每次 `send` 立即同步回调（但这就绕过了 flush 语义，不能证明你理解了生命周期）。推荐队列：

```c
typedef struct pending { MMCV_ALGORITHM_RESULT_S *result; struct pending *next; } pending_t;
```

`drain` 遍历链表，逐个回调并清空。测试断言两个 `frame_id` 都出现。

### 练习 2：release-only

要求：send 后不 flush，直接 release，回调仍应交付（如果需求规定 release 必须 drain）。

测试：注释掉 flush，期望 `callbacks=1`；完成 stub 的 release 已经 drain。这个用例区分“只在 flush 交付”和“release 兜底交付”。

### 练习 3：无回调

要求：不注册回调，send/flush/release 不崩溃且结果被释放。用 `valgrind` 或 ASan 运行：

```bash
cc -fsanitize=address -g -Iheaders harness.c stub_solution.c -o /tmp/mmcv_asan
/tmp/mmcv_asan
```

`drain` 的 `callback == NULL` 分支负责释放；否则泄漏/崩溃。

## 76.10 迁移任务

1. 在真实 MMCV 副本中找一个“send 成功无输出”的路径；
2. 画 `send → queue → flush → callback → release` 的所有权图；
3. 用关联 ID/user_data 在每一跳打计数；
4. 先证明丢在算法路径还是交付路径；
5. 做最小修复，跑零帧/慢回调/重复 flush/两流同 frame_id 回归。

下一章进入 Glider：把“名称不存在时静默 fallback”改成可选严格模式，并保持旧客户端兼容。
