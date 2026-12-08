# 第 44 章 pplcore-rs 与 pplcore-std 的实际消费路径

> **本章解决什么问题**：`pplcore-rs` 和 `pplcore-std` 名字相似、职责不同，且各自维护独立的注册表。改错 crate、查错 registry，是“后处理不生效”的常见原因。

> **前置知识**：第 20、27、43 章。  
> **完成后你能**：判断一个节点/过滤器/Filler 属于哪个 crate，并追踪到实际消费版本。

## 44.1 职责分工

| crate | 包名 | 职责 |
| --- | --- | --- |
| `pplcore-rs` | `pplcore-rs` 1.7.x | AlarmV2、过滤器、legacy 推理、模型注册、部分节点 |
| `pplcore-rs-std` | `pplcore-std` 0.6.x | 标准视觉节点、Sync/AsyncInference、Filler、图像操作、dump |

本仓依赖：

```toml
pplcore-rs = { version = ">=1.7.65, <1.8.0" }
pplcore-std = { version = "~0.6.0" }
```

`Cargo.lock` 锁定：

```text
pplcore-rs 1.7.65
pplcore-std 0.6.30
```

镜像构建日志记录实际消费：

```text
pplcore-rs 1.7.104
pplcore-std 0.6.65
```

**锁文件 ≠ 镜像版本。** 见第 48 章。

## 44.2 pplcore-std 的标准节点

| `ty` | 源码 | 作用 |
| --- | --- | --- |
| `pplcore_std::MainGraphPreprocess` | `nodes/graph_preprocess.rs` | 设备内存/颜色转换/整帧 item |
| `pplcore_std::SyncInference` | `nodes/sync_inference.rs` | 预处理+推理+后处理 |
| `pplcore_std::AsyncInference` | `nodes/async_inference.rs` | 消费已裁剪图像 |
| `pplcore_std::ImageProcess` | `nodes/image_process.rs` | 裁剪/缩放 |
| `pplcore_std::IoUTracker` | `nodes/trackers/iou_tracker.rs` | IoU 跟踪 |
| `pplcore_std::Reorder` | `nodes/reorder.rs` | 按 partial_id 重排 |
| `pplcore_std::Encode` | `nodes/encode.rs` | 编码报警图 |

注册通过 `std_node_register!`，`ty` 带 `pplcore_std::` 前缀。

## 44.3 SyncInference 的执行

```text
输入 ArcFrameResult
  → 按 class_names/filtered_nodes 选 item
  → Batching.push
  → TimeoutScaler.timeout
  → get_batch
  → Model.borrow_input
  → 预处理（ImageOp）/ 推理
  → Filler.fill
  → 写回 FrameResult
  → send
```

关键参数：

```text
batch_size / timeout / device
model_params / image_process
```

`TimeoutScaler`：

- 最小 40ms，最大 160ms；
- 默认取 ppl timeout；
- `PPLCORE_STD_DISABLE_TIMEOUT_SCALER` 或 `batch_size==1` 可关闭。

批处理等待会提高单帧延迟，但提高吞吐。

## 44.4 `Filler` 与 `FillerRegistry`

```rust
pub trait Filler {
    fn fill_frame(&self, view: &ResultView, mat: &BlobProxy<f64>,
                  target: &mut FrameResult, bind_id: usize) -> usize;
    fn fill_item(&self, view: &ResultView, mat: &BlobProxy<f64>,
                 tag: &str, item: &mut ItemResult, h: usize, w: usize);
    async fn fill<'a>(&self, outputs: OutputList<'a>, datas: &[...]);
}
```

注册：

```rust
register!(MyFiller => FillerRegistry);
```

本参考版本的 `register!` 用 `stringify!($elem)` 作为键。
在示例 `register!(MyFiller => FillerRegistry)` 中，键是 `MyFiller`，有效 `model_type` 必须逐字匹配它。
这是该宏的注册契约，不是 Rust 对所有注册机制的规则；带路径的类型或其他注册入口必须检查实际键。
生成器也可能覆盖原始 `param.json.model_type`，最终核对生成 TOML 与运行时 registry。
证据：`pplcore-rs-std / src/core/registry.rs :: register`。

`Model::new`：

```text
param_json_to_args
  → ModelFile 缓存
  → 每个 batch size 一个 ModelSession
  → FillerRegistry::get(model_type)
```

`Model::exec`：

```text
按 max batch 切块/补齐
  → session.execute
  → Filler::fill
```

## 44.5 `param_json_to_args`

`utils/parse/model.rs`：

- 读取 `model_path/param.json`；
- 自动生成 `image_process`（分辨率、颜色、backend、device、pad_mode）；
- 绝对化文件/anchor 路径；
- `batch_size = max(inputs[].batch_size, files[].batch_size)`；
- `timeout` 默认 1000ms；
- sync 包装进 `params.model_params`，async 放顶层。

因此生成 TOML 的参数是展开后的结果。

## 44.6 pplcore-rs 的 AlarmV2

```text
AlarmV2 节点
  → DynamicAlarmConfigs（event^^target）
    → general_alarm（alarm_type）
      → AlarmIntermediateInfo
        → FilterBase.run
          → PostprocessBase.run
```

`FilterBase`：

```rust
fn new(name: String, params: Value) -> Self;
fn run(&mut self, &mut ItemList, &AlarmRule, &mut AlarmIntermediateInfo, &mut RelatedItems);
fn skip(...); fn reset(); fn name() -> &str;
```

注册：

```rust
register_filter_v2!("name", Type);
```

`make_filter` 线性扫描 inventory，找不到就 panic。

## 44.7 两套 registry 的对照

```text
pplcore-std:
  Filler / FillerRegistry
  register!(Type => FillerRegistry)
  消费：SyncInference / AsyncInference
  键：结构体名

pplcore-rs:
  ModelProcessTrait / register_model_v2!
  消费：InferenceV2 / PostFilter
  键：model_type 字符串
```

同一个 `model_type` 可能在两边都有/都没有。**先看生成 TOML 的 `ty`。**

本仓：

- 火焰：`pplcore_std::SyncInference` + `BuildingBw10FireDetector`（std Filler）。
- 皮肤：自定义 `CropSkeletonAttrInference`，内部用 `pplcore_std::Model`。
- 报警：`AlarmV2` + `pplcore-rs` filters。

## 44.8 模型会话与缓存

`ModelFile` 按 `ModelKey`  memoize；每个 batch size 一个 session；`Model::new` 可能复用已加载文件。

影响：

- 同一模型多处引用可能共享会话；
- batch 变化会新建 session；
- 修改模型文件后需要重启/清缓存。

## 44.9 dump 与环境变量

两个 crate 都有 inference dump：

```text
PPLCORE_STD_DUMP_MODELS
PPLCORE_STD_DUMP_DIR
PPLCORE_STD_DUMP_RUN_ID
PPLCORE_STD_DUMP_MAX_SAMPLES
PPLCORE_STD_DUMP_EVERY_N
PPLCORE_STD_DUMP_TOPK
PPLCORE_STD_DUMP_JPEG_QUALITY
ALGO_OUTPUT_PATH（fallback）
```

注意：`pplcore-rs` 也使用 `PPLCORE_STD_*` 前缀（历史原因），没有 `PPLCORE_RS_DUMP_*`。

另外：

```text
PPLCORE_RS_DESCRIBE
PPLCORE_STD_DESCRIBE
PPLCORE_RS_INFERENCE_DEBUG
PPLCORE_STD_INFERENCE_DEBUG
```

**变量名必须逐字匹配。** 同名不同前缀不通用。

## 44.10 实际消费路径的确认

```bash
rg -n 'pplcore-rs|pplcore-std' Cargo.toml Cargo.lock
cargo tree -e features -i pplcore-std
cargo tree -e features -i pplcore-rs
rg -n 'ty = "pplcore_std|ty = "AlarmV2|model_type' ppls/v3.0.0/bw10/building_all.toml
```

再看镜像构建日志的版本。**源码 checkout、锁文件、镜像三者可能不同。**

## 本章检查清单

- [ ] 能区分两个 crate 的职责。
- [ ] 能说出 SyncInference 的执行步骤。
- [ ] 知道 `register!` 用结构体名。
- [ ] 能对照两套 registry。
- [ ] 知道 dump/describe 环境变量。

## 练习

1. **概念题**：为什么 `model_type` 存在不等于 Filler 会被解析？
2. **源码追踪题**：在 `pplcore-std` 中找到 `param_json_to_args` 的 batch 计算。
3. **实操题**：用 `cargo tree` 查看本仓实际解析的两个 crate 版本。
4. **故障诊断题**：`unexpected key in registry`，列出从 model_type 到镜像版本的检查链。

## 与下一章的关系

PPLCore 最终调用 MPP。下一章进入 MPP 的 Rust FFI、C++ 实现与动态库来源。
