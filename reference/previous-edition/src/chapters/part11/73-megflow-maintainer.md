# 第 73 章 在真实 MegFlow 中添加节点、参数并保留 Envelope 元数据

> **这一节要做出的具体结果**：在一个真实的 MegFlow 源码副本中，新增 `EnvelopeProbe` 节点；给它一个可选 `tag` 参数；让它转发消息时保留 `from_addr`/`skipped` 并写入 `partial_id`；正确处理空消息（flush）和关流。起始版本必须失败，完成版本必须通过。
>
> **前置**：第 10、43、48 章；Rust 的所有权/借用/`Result`（第 4 章）。
>
> **工作目录**：本书根目录。真实源码：`MEGFLOW_STAND_ROOT` 下的 `megflow`（本次核查为 0.8.42）。

## 73.1 前置条件与起始状态

需要：

```text
rsync
cargo（可离线使用私有 registry 缓存）
MegFlow 源码：$MEGFLOW_STAND_ROOT/megflow
```

确认源码存在：

```bash
test -d "${MEGFLOW_STAND_ROOT:-../../../code/megflow_stand}/megflow/flow-rs" && echo OK
```

本节从 `labs/megflow-node/start/lab_probe.rs` 开始，完成版本是 `labs/megflow-node/solution/lab_probe.rs`。运行脚本会把源码复制到 `labs/.work/`，不会修改参考仓。

先看起始文件的关键部分：

```rust
{{#include ../../../labs/megflow-node/start/lab_probe.rs}}
```

## 73.2 先复现失败

```bash
cd <book-root>
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/megflow-node/run_lab.sh
```

**真实结果**（2026-12-08）：

```text
== START (expected failure) ==
running 2 tests
test test_default_tag_is_zero ... FAILED
test test_probe_preserves_metadata_and_applies_tag ... FAILED
test result: FAILED. 0 passed; 2 failed; 0 ignored; 0 measured; 0 filtered out
== SOLUTION (expected pass) ==
running 2 tests
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
LAB OK: start failed, solution passed
```

起始失败的两条断言：

```text
left: None, right: Some(7)    # from_addr 丢了
left: None, right: Some(0)    # partial_id 没写
```

这证明“消息内容 42 转发成功”不等于“路由元数据也保留”。

## 73.3 先读会在这条路径上执行的源码

按调用顺序读，不要先读整个项目。

### 1. `Envelope` 有什么

打开：

```text
megflow/flow-rs/src/envelope/envelope.rs
```

看 `EnvelopeInfo`：

```rust
pub struct EnvelopeInfo {
    pub skipped: bool,
    pub weight: Option<usize>,
    pub partial_id: Option<u64>,
    pub from_addr: Option<u64>,
    pub to_addr: Option<u64>,
    pub transfer_addr: Option<u64>,
    pub extra_data: Option<Arc<dyn Any + Send + Sync>>,
}
```

再读：

- `Envelope::new`：创建空 info。
- `with_info`：带 info 创建。
- `repack`：保留 info，换 payload。
- `get_ref/get_mut`：读写 payload；空消息时 panic。
- `AnyEnvelope::is_none/info/info_mut`：读写元数据、判断空消息。

**关键结论**：`Envelope::new(payload)` 会得到一份默认 info，原来的 `from_addr`/`skipped` 不会自动带过来。要保留元数据，必须转发原 `env`，或显式复制 info。

### 2. 端口字段从哪里来

打开：

```text
megflow/flow-derive/src/node.rs
megflow/flow-derive/src/ports.rs
```

`#[inputs(inp: i32)]` 展开成节点结构体的 `inp: ReceiverT<i32>` 字段；`#[outputs(out: i32)]` 展开成 `out: SenderT<i32>`。这解释了两件事：

1. `#[derive(Node)]` 会改结构体，构造时不能只写 `Self {}`，要带端口字段。
2. `#[derive(Node)]` 只实现 `Node`（端口/生命周期），不负责 spawn；还需要 `#[methods]` 生成 `Actor` 循环。

### 3. `exec` 什么时候被调用

打开：

```text
megflow/flow-derive/src/methods.rs
```

`#[methods]` 生成：`initialize` → 循环 `exec` → `finalize`。我们的 `exec` 每次 `recv` 一条，处理，再 `send`。

### 4. 注册名如何解析

打开：

```text
megflow/flow-rs/src/node/mod.rs
```

`load_static` 先在 `NodeSlice` 查找 `ty`，再在 `GraphSlice` 查找子图；找不到就报 `unexpected node type`。测试图里的 `ty="EnvelopeProbe"` 必须与 `node_register!("EnvelopeProbe", ...)` 完全一致。

## 73.4 为什么起始版本失败

起始代码：

```rust
let payload = *env.get_ref();
self.out.send(Envelope::new(payload)).await.ok();
```

- `get_ref()` 只拿到 payload，`Envelope::new` 新建默认 info → `from_addr`/`skipped` 丢失。
- `tag` 参数根本没有读取 → `partial_id` 一直是 `None`。
- 空消息分支虽然写了，但这是后来补的；真正的问题是“重建 Envelope”。

用一句可检验的话概括：**要传递路由信息，就要传递原 Envelope，而不是只传 payload。**

## 73.5 修改：逐处解释

完整完成版本：

```rust
{{#include ../../../labs/megflow-node/solution/lab_probe.rs}}
```

### 修改 1：读取可选参数

```rust
let tag = args
    .get("tag")
    .and_then(|value| value.as_integer())
    .unwrap_or(0) as u64;
```

- `args: &Args` 是 TOML 表。
- 缺失 `tag` 时用 0，旧图不传参数仍可构造。
- `as_integer()` 返回 `Option<i64>`；`unwrap_or` 只处理缺失，不掩盖类型错误以外的问题。

### 修改 2：结构体保存参数并带端口默认值

```rust
struct EnvelopeProbe { tag: u64 }
...
Ok(Self { tag, ..Default::default() })
```

`#[derive(Default)]` 为端口字段生成默认值；`..Default::default()` 填 `inp/out`。这正是起始版本 `Ok(Self {})` 会报 `missing fields inp/out` 的原因。

### 修改 3：转发原 Envelope

```rust
if env.is_none() {
    self.out.send(env).await.ok();
    return Ok(());
}
env.info_mut().partial_id = Some(self.tag);
self.out.send(env).await.ok();
```

- 空消息是 flush 信号，必须原样转发，不能 `get_ref`。
- 非空消息原地改 `partial_id`，payload 不动。
- `send(env)` 转移所有权；后面不能再使用 `env`。

### 修改 4：不要用 `recv::<i32>()`

```rust
self.inp.recv().await
```

端口已经有类型 `ReceiverT<i32>`，`recv` 不需要 turbofish；加了会报 `method takes 0 generic arguments`。

## 73.6 验证

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/megflow-node/run_lab.sh
```

应看到：

```text
START ... 2 failed
SOLUTION ... 2 passed
LAB OK: start failed, solution passed
```

测试分别验证：

1. 配置 `tag=9` 时，`from_addr=7`、`skipped=true` 保留，`partial_id=9`，payload 仍是 42。
2. 不配置 `tag` 时，`partial_id=0`。
3. 空 Envelope 被转发，`is_none()` 仍为真。
4. `inp.close()` 后，`out.recv()` 结束，`handle.await` 正常返回。

## 73.7 失败分支

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `custom attribute panicked: internal error` | 节点是 unit struct（`struct X;`），`Node` 宏对字段做 `unreachable!()` | 改成 `struct X {}` 或带字段结构体 |
| `cannot find type EnvelopeProbe` | 上面的宏 panic 导致结构体未生成 | 先修 unit struct |
| `missing fields inp and out` | `Self {}` 没有端口字段 | `Self { tag, ..Default::default() }` |
| `method takes 0 generic arguments` | `recv::<i32>()` | `recv()` |
| `from_addr` 为 `None` | 用 `Envelope::new` 重建 | 转发原 `env` 或用 `repack` |
| 空消息时 panic `message not found` | 对 `is_none()` 的 Envelope 调 `get_ref` | 先判断 `is_none` 并转发 |
| 测试卡住 | 没有 `inp.close()` 或没有 `handle.await` | 按测试模板关闭并等待 |
| `unexpected node type` | 注册名/`ty` 不一致或测试没编入模块 | 检查 `node_register!` 与图 |

## 73.8 本节结果与边界

已经证明：

- 真实 MegFlow 源码可编译；
- 节点注册、端口、`#[methods]`、`Envelope` 元数据、空消息/关流行为；
- 起始失败、完成通过。

仍未证明：

- 在算法仓镜像中的消费；
- 多流/共享节点/`cloned` 的路由；
- 性能与生产稳定性。

这些在 73.9 和后续维护任务中继续。

## 73.9 练习与完整答案

### 练习 1：增加可选 `weight`

要求：参数 `weight` 可选；存在时写 `env.info_mut().weight = Some(weight)`；缺失不改变原值。

参考修改：

```rust
struct EnvelopeProbe { tag: u64, weight: Option<usize> }
...
let weight = args.get("weight").and_then(|v| v.as_integer()).map(|v| v as usize);
...
if let Some(weight) = self.weight {
    env.info_mut().weight = Some(weight);
}
```

测试：发送 `weight=Some(3)` 的 Envelope，配置 `weight=5`，输出应为 5；不配置时保留 3。

### 练习 2：保留 `to_addr` 并解释 `repack`

要求：把 payload 改成 `payload + 1`，但保留所有 info。

参考：

```rust
let next = *env.get_ref() + 1;
self.out.send(env.repack(next)).await.ok();
```

`repack` 克隆 info，换 payload；比 `Envelope::new` 多保留元数据。测试断言 `to_addr`、`from_addr`、`skipped`、`partial_id` 不变。

### 练习 3：两路输出

要求：节点有 `out_a`/`out_b` 两个输出，同一条消息两边都能收到。

参考：`#[outputs(out_a: i32, out_b: i32)]`；处理时 `let copy = env.repack(*env.get_ref()); self.out_a.send(env).await.ok(); self.out_b.send(copy).await.ok();`。测试分别 `recv` 两个输出，不能假设哪个先返回；按 payload/元数据关联。

## 73.10 迁移任务

把同样的方法用到你的仓库节点：

1. 选一个已有节点，给它加一个**可选参数**；
2. 写一个旧配置不传参数的回归测试；
3. 写一个新参数生效的反例；
4. 证明空消息/关流没有被破坏；
5. 记录源码版本与测试命令。

下一章把这套“先失败、再最小修改、再回归”的方法用到 pplcore-rs 的过滤器。
