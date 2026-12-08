# 第 46 章 MMCV 与 AVRS：流生命周期与解码

> **本章解决什么问题**：嵌入式算法包由 MMCV C SDK 驱动；服务端的视频解码由 AVRS 选择后端。两者都不是“算法逻辑”，但它们的生命周期/帧契约错误会让算法看起来“没输出”。

> **前置知识**：第 1、45 章。  
> **完成后你能**：说清 MMCV 的创建/发送/回调/释放，以及 AVRS 的后端选择与帧尺寸。

## 46.1 MMCV 是什么

**本项目的 MMCV 是 MegFlow C SDK，不是 OpenMMLab MMCV。**

参考仓 workspace：

```text
mmcv-core
mmcv-common
mmcv-message
mmcv-sample（workspace 外）
```

C 头文件：

```text
mmcv-common/include/interface.h（cbindgen 生成）
mmcv-common/include/common_struct.h（手写结构）
```

## 46.2 C API 生命周期

```text
mmcv_init_framework
  → create_stream_handle
    → set_stream_config
    → send_stream_frame / analyze_image
    → register_*_callback
    → get_detect_result / get_algorithm_result
    → release_algorithm_result
  → stream_flush
  → release_stream_handle
→ deinit_framework
```

关键语义：

- `init` 解包算法包到 `deployment_path`，构建 `ppls/main.toml`。
- `init` 失败后所有 API 返回 `MMCV_RET_FAILURE`。
- `deinit` 是 no-op（参考实现）。
- `stream_flush` 只调用 pipeline `close()`。
- `release_stream_handle` `Box::from_raw`，`Drop` 关闭 pipeline 并等待回调任务。
- `set_config` 会重建 stream，但保留回调。

> **证据（源码已证实）**：`mmcv / mmcv-core/src/lib.rs`、`stream.rs`；`mmcv-common/include/interface.h`。

## 46.3 所有权与回调

结果结构：

```text
MMCV_ALGORITHM_RESULT_S
  frame_id, meta_info, images, objects, user_data
MMCV_OBJECT_ITEM_S
  detect_rect, score, track_state, quality,
  feature_list, meta_info, object_bind, reserve[48]
```

规则：

- 结果是快照。
- 调用方必须 `mmcv_release_algorithm_result`。
- 回调里拿到的快照也要释放。
- 端口：`frame`/`det`/`algo`。

**不释放会泄漏；释放后继续用会悬垂。** 读 C 示例时先看所有权注释。

## 46.4 MMCV 监控

```text
mmcv-core/src/monitor.rs
  Profiler（FPS/耗时/剩余计数）
mmcv-core/src/monitor_handler.rs
  /mmcv 路由，通过 glider_monitor::register_router_with_ui
```

环境：

```text
MONITOR_OPEN
MMCV_DEBUG
MMCV_THREAD_PRIORITY（默认 70，当变量含 MC40）
```

监控不是算法逻辑；但它能影响性能/线程优先级。

## 46.5 AVRS 是什么

AVRS 是解码/解复用抽象：

```text
src/backend/mavc
src/backend/megcodec
src/registry.rs（GlobalAPI + inventory）
src/{demux,packet,frame,find_lib}.rs
```

后端选择：

```text
AVRS_BACKEND=mavc      → libavc_sdk.so
AVRS_BACKEND=megcodec  → libmgc-video-*.so
无环境变量            → registry 依次尝试（顺序不保证）
```

库查找：

```text
AVRS_LIB_PATH
AVRS_LIB_DIR
LD_LIBRARY_PATH
```

## 46.6 帧契约

`DemuxI`：

```text
stream_info()
read() -> Packet
```

`Packet`：

```text
data, id, codec_type, frame_type, pts
```

`FrameI`：

```text
id
origin_width/origin_height
display_width/display_height
width/height（注释：stride，不是显示尺寸）
fmt
pts
device/data
```

**`width()/height()` 可能是 stride。** 预处理/ dump 必须用 `display_*` 或明确 stride。

## 46.7 `target_size`

`VDecOpt/IDecOpt/IEncOpt` 带 `target_size: (width,height)`。

mavc：

```text
target_width = target_size.0
target_height = target_size.1
```

解码输出分析尺寸。

一个已发现的 megcodec 缺陷（版本相关）：

```rust
MGC_Resize { width: target_size.0, height: target_size.0 }
```

高度误用宽度。**不要推广到所有后端；用实际 frame 尺寸验证。**

## 46.8 设备类型

`DeviceType::xpu()` 探测：

```text
/dev/nvidiactl        → Nvidia
/dev/davinci_manager  → Atlas
/dev/bm-vpp           → Sophgo
/dev/kfd              → Hygon
否则                  → CPU
```

解码设备与张量内存位置是两件事：

- `dev_id` 可能决定解码设备。
- `MAVC_INIT_CPU_IMAGE_POOL=1` 只是额外 CPU 池，不等于强制 CPU 解码。
- `fmt=bgr`/`cma_uncached`/GPU ID 都不能单独证明解码位置。

需要看解码日志/设备挂载/实际帧。

## 46.9 常见故障

| 现象 | 首查 |
| --- | --- |
| `libavc_sdk.so` 找不到 | `AVRS_LIB_PATH`/`AVRS_LIB_DIR`/`LD_LIBRARY_PATH` |
| 解码后端不支持 | `AVRS_BACKEND`/库/平台 |
| 帧尺寸不对 | `target_size`/`display_*`/stride |
| 黑图/错色 | 像素格式/stride/内存域 |
| MMCV 回调不触发 | 流创建/发送/flush/释放顺序 |
| 结果泄漏 | `release_algorithm_result` |
| 线程优先级异常 | `MMCV_THREAD_PRIORITY` |

## 46.10 最小检查

```bash
# 后端库
find libs -name 'libavc_sdk.so' -o -name 'libmgc-video-*.so'
readelf -d libs/bw10/mavc/lib/libavc_sdk.so | grep NEEDED

# 进程实际加载
grep -E 'avc|mgc|mmcv' /proc/<pid>/maps

# 帧尺寸（运行日志）
rg -n 'display_width|display_height|target_size|stride' dist/test -g '*.log'
```

## 本章检查清单

- [ ] 知道 MMCV 是本生态 C SDK。
- [ ] 能背出 MMCV 生命周期。
- [ ] 知道结果必须释放。
- [ ] 能说出 AVRS 后端选择与帧字段。
- [ ] 不把 `MAVC_INIT_CPU_IMAGE_POOL` 当强制 CPU 解码。

## 练习

1. **概念题**：为什么 `Frame.width()` 不能直接当可见宽度？
2. **源码追踪题**：在 `avrs/src/frame.rs` 中找到 stride 注释。
3. **实操题**：列出 MMCV 从 init 到 release 的 8 个调用。
4. **故障诊断题**：嵌入式算法无输出，列出流/回调/释放各两条检查。

## 与下一章的关系

服务端由 Glider 提供 gRPC/监控。下一章讲 Glider 的服务、流生命周期与监控边界。
