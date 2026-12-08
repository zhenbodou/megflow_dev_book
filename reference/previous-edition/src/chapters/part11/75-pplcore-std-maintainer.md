# 第 75 章 在 pplcore-std 中新增 Filler 并追踪一批样本

> **这一节要做出的具体结果**：在真实 pplcore-std 源码副本中新增 `LabScoreFiller`，用 `register!` 注册；让它把分数写进 `ItemResult.regressed_results["lab_score"]`，标签为 `score`；用集成测试通过 `FillerRegistry::get("LabScoreFiller")` 解析并验证写回。起始版本写错域，测试失败；完成版本通过。
>
> **前置**：第 20—26、44、54 章；Rust 的 `Arc`、`BlobProxy`、trait 对象。
>
> **工作目录**：本书根目录；真实源码：`$MEGFLOW_STAND_ROOT/pplcore-rs-std`（核查包版本 0.6.63）。

## 75.1 前置条件与起始状态

```bash
test -d "${MEGFLOW_STAND_ROOT:-../../../code/megflow_stand}/pplcore-rs-std/src/models" && echo OK
```

起始：`labs/pplcore-std-filler/start/lab_score_filler.rs`  
完成：`labs/pplcore-std-filler/solution/lab_score_filler.rs`  
测试：`labs/pplcore-std-filler/tests/lab_filler.rs`

起始实现：

```rust
{{#include ../../../labs/pplcore-std-filler/start/lab_score_filler.rs}}
```

## 75.2 先复现失败

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/pplcore-std-filler/run_lab.sh
```

**真实结果**：

```text
== START (expected failure) ==
running 2 tests
test registered_filler_writes_documented_regression_domain ... FAILED
test result: FAILED. 1 passed; 1 failed
== SOLUTION (expected pass) ==
test result: ok. 2 passed; 0 failed
LAB OK: start failed, solution passed
```

失败断言是：消费者读 `regressed_results["lab_score"]`，起始实现写的是 `wrong_score`。注册本身是成功的，所以第二个“未知键报错”测试仍然通过。

## 75.3 读 Filler 与 registry

### 1. `Filler` trait

打开：

```text
pplcore-rs-std/src/models/mod.rs
```

```rust
pub type ResultView<'a> = HashMap<&'a str, ArrayViewD<'a, f32>>;

pub trait Filler: Sync {
    fn fill_frame(&self, result_view: &ResultView, mat: &BlobProxy<f64>,
                  frame_result: &mut FrameResult, bind_id: usize) -> usize { 0 }
    fn fill_item(&self, result_view: &ResultView, mat: &BlobProxy<f64>,
                 tag: &str, item_result: &mut ItemResult,
                 frame_height: usize, frame_width: usize) {}
    async fn fill<'a>(&self, output_list: OutputList<'a>, datas: &[(Vec<&'a Image>, &'a ArcFrameResult)]) { ... }
}
```

- 检测模型通常实现 `fill_frame`，向 `FrameResult` 添加 item。
- 属性/分类/回归模型通常实现 `fill_item`，把结果挂到已有 item。
- 默认 `fill` 负责把输出 Tensor 转成 `ResultView`，再按 batch 切片调用 `fill_frame/fill_item`。
- `Filler: Sync`：同一个 Filler 可能被多个推理实例共享，所以实现必须是线程安全的。

### 2. 注册键

打开：

```text
pplcore-rs-std/src/core/registry.rs
```

```rust
pub fn get(name: &str, arg: Arg) -> Result<T> {
    for elem in inventory::iter::<Self>() {
        if elem.name == name { return (elem.cons)(arg); }
    }
    bail!("unexpected key[{}] in registry", name)
}

macro_rules! register {
    ($elem: ty => $registry: ty) => {
        inventory::submit! { <$registry>::new(stringify!($elem), |arg| <$elem>::new(arg).map(...)) }
    };
}
```

**注册键是结构体名的字符串**。`register!(LabScoreFiller => FillerRegistry)` 的键是 `"LabScoreFiller"`；`param.json` 的 `model_type` 或测试的 `get` 必须逐字一致。

### 3. Model 如何取 Filler

打开：

```text
pplcore-rs-std/src/models/model/mod.rs
```

找到 `Model::new` 中的：

```rust
let filler = FillerRegistry::get(&params.model_type, others)?;
```

这证明：模型加载成功之后，才会按 `model_type` 找 Filler；找不到就是 `unexpected key[...] in registry`。

## 75.4 完成版本逐段解释

```rust
{{#include ../../../labs/pplcore-std-filler/solution/lab_score_filler.rs}}
```

### 1. 构造函数

```rust
impl LabScoreFiller {
    fn new(_arg: flow_rs::Arg) -> flow_rs::error::Result<Self> {
        Ok(Self)
    }
}
```

`register!` 会调用 `<$elem>::new(arg)`，所以必须有这个关联函数。参数类型是 `flow_rs::Arg`（即 `toml::Value`），不是 `Args` 表。

### 2. 写回归域

```rust
item_result.regressed_results.insert(
    "lab_score".to_owned(),
    Regression {
        tags: Arc::from(vec!["score".to_owned()]),
        scores: BlobProxy::from(vec![0.75f32]),
    },
);
```

- `regressed_results` 的键是**域键**；下游过滤器按同一个键读取。
- `tags` 与 `scores` 一一对应；消费方可用 `Regression::score("score")`。
- `Arc<[String]>` 与 `BlobProxy<f32>` 是真实结构字段类型，不能换成 `Vec`。

### 3. 注册

```rust
register!(LabScoreFiller => FillerRegistry);
```

模块还必须被 `src/models/mod.rs` 声明，否则 `inventory` 不会链接，运行/测试都找不到。

## 75.5 验证

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/pplcore-std-filler/run_lab.sh
```

测试 1：

```rust
let filler = FillerRegistry::get("LabScoreFiller", flow_rs::Arg::Table(Default::default()))?;
filler.fill_item(&HashMap::new(), &identity_mat(), "lab", &mut item, 100, 100);
assert_eq!(item.regressed_results["lab_score"].score("score"), Some(0.75));
```

测试 2：`FillerRegistry::get("DefinitelyNotRegistered", ...)` 必须返回错误，错误文本包含 `unexpected key`。

**真实结果**：start `1 passed; 1 failed`，solution `2 passed`。

## 75.6 继续追踪一批样本

Filler 只是最后一步。真实一批样本的路径是：

```text
SyncInference::exec
  → 选 item / 跳过已过滤
  → Batching::push
  → TimeoutScaler 超时 flush
  → Batching::get_batch
  → Model::borrow_input / BatchInput
  → ModelSession::exec
  → Filler::fill
  → 写回 FrameResult / ItemResult
```

逐个打开：

```text
pplcore-rs-std/src/nodes/sync_inference.rs :: exec
pplcore-rs-std/src/utils/batching.rs :: Batching
pplcore-rs-std/src/models/model/mod.rs :: Model::exec
pplcore-rs-std/src/models/model/batch_input.rs
pplcore-rs-std/src/models/model/shadow.rs
```

读的时候为每个样本画一行：

```text
(stream, frame_id, item_id, crop, batch_slot, output_slice, result_owner)
```

特别问：

1. `batch_size` 是容量还是有效样本数？
2. 不足一批时 `flush` 如何触发？
3. 补齐/分块后，输出切片怎么对应回原 item？
4. `borrow_input` 的 buffer 什么时候释放？
5. Filler 写回的是原 `ArcFrameResult` 吗？

`Batching` 的公开行为可用现有单测验证：

```bash
cd <megflow_stand>/pplcore-rs-std
cargo test -p pplcore-std --lib --offline batching -- --nocapture
```

**真实结果**：

```text
running 3 tests
test utils::batching::tests::test_basis ... ok
test utils::batching::tests::test_big_inputs ... ok
test utils::batching::tests::dump_channels_follow_split_batches ... ok
test result: ok. 3 passed; 0 failed; 74 filtered out
```

这证明批处理/拆分的基本行为；它不证明你的 Filler 在所有模型/布局上正确。

## 75.7 失败分支

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `unexpected key[LabScoreFiller]` | 模块未声明/注册名不一致/镜像版本旧 | `src/models/mod.rs`、`register!`、重新编译 |
| `cannot find type Arg` | 只 `use crate::prelude::*` | 用 `flow_rs::Arg` |
| `unresolved module pplcore_std` | 在 crate 内部误用外部 crate 名 | 用 `crate::models::ResultView` |
| `missing fields`/`Self` 构造错误 | Filler 结构体有字段 | 用 `Self { ..Default::default() }` 或零字段结构体 |
| 属性域读不到 | Filler 写 `wrong_score`，消费者读 `lab_score` | 统一域键，测试断言 |
| 找不到测试目标 | `tests/` 目录不存在 | `mkdir -p tests` |
| 单测通过但模型加载失败 | `param.json` 的 `model_type` 不是 `LabScoreFiller` | 改 `param.json`/生成图并重打包 |

## 75.8 与真实模型/设备的关系

本实验验证：

- Filler trait 的签名与注册；
- `FillerRegistry` 的键；
- `regressed_results` 的写入结构；
- 未知键错误。

**未验证**：真实 Tensor 输出、batch 切片、MPP 内存域、设备性能。要完成这些，需要真实模型和 `SyncInference` 图；步骤见第 20—26、44 章，结果必须来自设备日志/测试，不能用本 Lab 代替。

## 75.9 练习与完整答案

### 练习 1：同时写两个域

要求：写 `lab_score`（0.75）和 `lab_quality`（0.5）。

参考：

```rust
for (domain, tag, value) in [("lab_score", "score", 0.75f32), ("lab_quality", "quality", 0.5f32)] {
    item_result.regressed_results.insert(domain.to_owned(), Regression {
        tags: Arc::from(vec![tag.to_owned()]),
        scores: BlobProxy::from(vec![value]),
    });
}
```

测试分别 `get` 两个域，断言 `score("score")`/`score("quality")`。

### 练习 2：验证缺失域

测试一个没有 `lab_score` 的 item，断言 `item.regressed_results.get("lab_score").is_none()`；这证明 Filler 不会被错误调用到其他 item。若真实 Filler 会无条件写所有 item，应增加 `tag` 或参数判断。

### 练习 3：解释 `unexpected key`

答案要点：`Model::new` 在模型文件加载后调用 `FillerRegistry::get(model_type)`；registry 是 `inventory` 收集的；键是 `stringify!(Type)`；模块未链接/名称不一致/镜像里是旧 crate 都会导致错误。修复顺序：`mod.rs` → 注册名 → `param.json` → 重新编图 → 重新打包 → 运行版本。

## 75.10 迁移任务

1. 在你的模型目录新增一个 Filler；
2. 用 `register!` 注册并通过 `FillerRegistry::get` 测试；
3. 先写“错误域”反例，再修对；
4. 用现有 `batching` 单测理解容量/有效样本；
5. 记录哪些结论是真实编译/测试，哪些仍需设备。

下一章进入 MMCV：用真实 C 头文件编译一个调用方，验证回调与释放生命周期。
