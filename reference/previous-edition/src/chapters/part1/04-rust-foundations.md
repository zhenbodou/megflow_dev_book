# 第 4 章 Rust：为阅读 MegFlow 而学

> **本章解决什么问题**：算法仓的核心逻辑在 Rust 里：节点、过滤器、Filler、后处理。你不需要成为 Rust 专家，但必须能读懂类型、所有权、错误传播、trait 实现、宏注册、feature 和 async，否则无法判断“这段代码到底会不会执行”。

> **前置知识**：第 1—3 章。  
> **完成后你能**：读懂 `src/filters/*.rs`、`src/models/*.rs`、`src/nodes/*.rs` 的骨架，并知道修改后要跑什么检查。

## 4.1 类型：先看结构，再看行为

Rust 是静态类型语言。读代码先找 `struct`、`enum`、`type`：

```rust
pub struct ItemResult {
    pub item_id: usize,
    pub category: String,
    pub rect: Rect,
    pub track_id: usize,
    pub classified_results: HashMap<String, Classify>,
    // ...
}
```

每个字段的类型告诉你它能做什么：

- `String`：拥有所有权的字符串。
- `&str`：借用的字符串切片。
- `usize`：无符号整数，常用于索引/ID。
- `Option<T>`：可能有值，也可能没有；必须显式处理。
- `Result<T, E>`：成功或失败；必须显式处理。
- `HashMap<K, V>`：键值表。

### 枚举与模式匹配

```rust
pub enum TrackState {
    No, New, Update, Miss, Die, Filtered, Select, Max,
}
```

`match` 强制覆盖所有分支：

```rust
match item.track_state {
    TrackState::New => { /* ... */ }
    TrackState::Update => { /* ... */ }
    _ => { /* ... */ }
}
```

读代码时，`match` 的分支就是业务状态机。

## 4.2 所有权、借用与 `Arc<RwLock<_>>`

Rust 的核心规则：

1. 每个值有一个所有者。
2. 同一时刻要么一个可变借用，要么多个不可变借用。
3. 所有者离开作用域，值被释放。

MegFlow 的帧结果被多个节点共享，因此用：

```rust
Arc<RwLock<FrameResult>>
```

- `Arc`：原子引用计数，多所有者共享。
- `RwLock`：读多写少；读锁可并发，写锁独占。
- 代码里常见 `let frame = arc_frame.read().await;` 与 `let mut frame = arc_frame.write().await;`。

**读代码时要看锁的持有范围**：持锁做 IO、编码、设备拷贝，会阻塞其他节点。这是性能与死锁排查的重点。

> **证据（源码已证实）**：`src/nodes/crop_skeleton_attr_inference.rs :: exec()` 中先 `arc_frame.read().await` 收集 item，再 `drop(frame)`，之后才做裁剪/推理；写结果时重新 `arc_frame.write().await`。这是有意的锁粒度控制。

### 生命周期与借用

```rust
fn run(&mut self, item_results: &mut ItemList<'_>, ...)
```

`'_` 是匿名生命周期：`ItemList` 借用某些数据，但具体多久由调用方决定。你不需要手写复杂生命周期，先能读懂：

- `&T`：不可变借用。
- `&mut T`：可变借用。
- `'a`：生命周期参数，表示引用至少活多久。

## 4.3 错误处理：`Result`、`?` 与 `Context`

```rust
fn new(name: String, args: &Args) -> Result<Self> {
    let params: Params = args["params"]
        .clone()
        .try_into()
        .with_context(|| format!("in node {}", name))?;
    // ...
}
```

- `Result<T>` 是 `Result<T, Error>` 的别名。
- `?`：成功则取值，失败则提前返回错误。
- `with_context`：给错误加“发生在哪”的上下文。
- `unwrap()` / `expect()`：失败即 panic；生产代码应尽量避免，测试/原型可用。
- `panic!`：默认可能展开栈并终止当前任务/线程；是否终止进程以及退出码取决于 panic 策略、panic 是否被处理和 FFI 边界。abort 常见 shell 状态为 134，但不能据此把所有 panic 都判为 abort。

读日志时，`with_context` 的字符串往往就是定位节点的关键。

## 4.4 trait：接口与扩展点

trait 类似接口。算法仓最重要的两个：

```rust
pub trait FilterBase {
    fn new(name: String, params: Value) -> Self;
    fn name(&self) -> &str;
    fn run(
        &mut self,
        item_results: &mut ItemList<'_>,
        rule: &AlarmRule,
        internal_info: &mut AlarmIntermediateInfo,
        related_items: &mut RelatedItems,
    );
}
```

```rust
pub trait Filler {
    fn fill_frame(&self, ... ) -> usize;
    fn fill_item(&self, ... );
    async fn fill<'a>(&self, output_list: OutputList<'a>, datas: &[...]);
}
```

- `FilterBase`：报警过滤器，在 `AlarmV2` 的过滤链里运行。
- `Filler`：模型后处理器，在 `SyncInference` 节点里把原始张量变成 `ItemResult`。

**看到 `impl FilterBase for X`，就知道 X 是一个报警过滤器；看到 `impl Filler for X`，就知道 X 是一个模型后处理器。** 两者不是一回事，注册机制也不同。

## 4.5 宏：注册与代码生成

Rust 宏以 `!` 结尾。算法仓里常见：

```rust
register_filter_v2!("[uncleaned_car]template_relation_filter", TemplateRelationFilter);
register!(BuildingBw10FireDetector => FillerRegistry);
node_register!("CropSkeletonAttrInference", CropSkeletonAttrInference);
```

它们的作用：

- `register_filter_v2!`：把过滤器类型注册到 `inventory`，运行时按名字查找。
- `register!`：把 Filler 按**结构体名字**注册到 `FillerRegistry`。
- `node_register!`：把 MegFlow 节点按名字注册，TOML 的 `ty` 用它解析。

**注册名必须与配置里的 `process_name` / `model_type` / `ty` 字节级一致。** 多了空格、少了前缀、大小写不同，都会在运行时找不到。

> **证据（源码已证实）**：`src/filters/multicrop_threshold_filter.rs` 注册名是 `multicrop_threshold_filter`，BW10 配置里引用的正是该字符串；`src/models/bw10_fire_detector.rs` 注册 `BuildingBw10FireDetector`，生成 TOML 的 `model_type` 也是它。

### 派生宏

```rust
#[derive(Node)]
#[inputs(inp: ArcFrameResult)]
#[outputs(out: ArcFrameResult)]
#[methods]
```

这些宏生成节点的端口、`new`/`exec` 调度代码。你只需实现 `new` 和 `exec`，框架负责收发。

## 4.6 feature、workspace 与条件编译

`Cargo.toml` 里：

```toml
[features]
debug = []
describe = []
profile = []
python = ["flow-message/python", "flow-rs/python", "pplcore-std/python", "pplcore-rs/python"]
```

- `--features python`：启用 Python 绑定相关代码。
- `--features describe`：启用 describe 相关分支。
- `#[cfg(feature = "describe")]`：只有启用时才编译。

读代码时看到 `#[cfg(...)]`，要确认当前构建是否启用；否则你读的代码可能根本没进产物。

workspace 是多个 crate 的集合。`Cargo.toml` 的 `[workspace]` 决定成员；`Cargo.lock` 锁定整个依赖图。**改了一个 sibling checkout，不等于最终应用会用它**，见第 48 章。

## 4.7 async/await 与并发

```rust
async fn exec(&mut self) -> Result<()> {
    let mut env = self.inp.recv().await?;
    // ...
    self.out.send(env).await.ok();
    Ok(())
}
```

- `async fn` 返回 `Future`，需要 executor 驱动。
- `.await` 在 Future 返回 Pending 时把控制权交还执行器；如果 Future 内部执行同步计算、阻塞 IO 或 FFI，仍会占住当前线程。
- 节点是 actor：每个节点循环 `recv` → 处理 → `send`。
- 通道有容量（`cap`），满了会反压。

读并发代码时问：

1. 谁在等谁？
2. 锁持有多久？
3. 通道容量多大？
4. 超时/批处理会不会让单帧延迟上升？

## 4.8 FFI：Rust 如何调用 C/C++

`mpp-sys` 用 `bindgen` 生成 C API 绑定，`mpp-rs` 提供安全封装。你会看到：

```rust
extern "C" { ... }
unsafe { ... }
```

`unsafe` 表示编译器无法保证内存安全，调用者要遵守契约。读 FFI 代码时关注：

- 指针是否可能为空。
- 谁负责释放。
- 结构体布局是否与 C 头文件一致。
- 动态库版本/ABI 是否匹配。

## 4.9 修改 Rust 后的最小检查

```bash
# 工作目录：算法仓根
cargo fmt --check
cargo check --locked
cargo test --locked --lib
```

如果改了 Python feature 相关代码：

```bash
cargo check --locked --features python
```

如果改了 `model_type` 注册，还要检查生成 TOML 与 `param.json` 是否一致。编译通过不代表运行时能解析到注册类型。

## 本章检查清单

- [ ] 能区分 `FilterBase`、`Filler`、MegFlow 节点三种扩展点。
- [ ] 能读懂 `Arc<RwLock<FrameResult>>` 的共享与锁粒度。
- [ ] 能说出 `register_filter_v2!`、`register!`、`node_register!` 的查找键。
- [ ] 能判断 `#[cfg(feature = "...")]` 是否在当前构建启用。
- [ ] 知道 `unsafe`/FFI 代码要核对 ABI 与所有权。

## 练习

1. **概念题**：为什么 `param.json` 的 `model_type` 必须等于 Filler 的结构体名？
2. **源码追踪题**：阅读 `megflow-mclz / src/filters/flame_wo_human_filter.rs`，说明它如何读取 `human_category`，以及为什么它能在没有 `body` 时保留 `fire`。
3. **实操题**：运行 `cargo fmt --check` 与 `cargo check --locked`，记录结果与耗时。
4. **故障诊断题**：日志报 `process_name not found`，列出至少三条与注册相关的检查。

## 与下一章的关系

Rust 代码读的是结构；配置读的是数据。下一章讲 JSON/YAML/TOML/Schema/模板，它们是把两者接起来的“语言”。
