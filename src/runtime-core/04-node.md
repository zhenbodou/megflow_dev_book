# 04 节点：从具体函数到异步接口和工厂

第一版把 Double 写死在线程启动代码里。现在要支持任意运算，运行器就不能知道每个具体节点的结构。我们先定义一个统一接口，再用注册表根据字符串类型名创建节点。

## 依赖和异步基础

```toml
{{#include ../../labs/runtime-core/Cargo.toml}}
```

Tokio 负责执行 Future；serde 把结构和配置关联起来；toml 负责解析 TOML 文本。项目包含自己的 `[workspace]`，放在别的仓库里也不会意外加入对方 Cargo 工作区。

`async` 函数产生一个 Future。只有被运行时轮询时，计算才会推进。`.await` 遇到尚未完成的异步操作，会把执行机会交还运行时；它不会自动把 CPU 重计算变成后台工作。阻塞的设备调用或长时间 CPU 计算需要单独评估 `spawn_blocking` 或专用执行线程。

## 完整节点实现

自己复写时，本章先在 `src/config.rs` 放下面这个最小声明，下一章再用完整的配置模块替换它。这里先定义工厂的输入形状，尚不解析 TOML。

```rust
#[derive(Clone, Debug)]
pub struct NodeSpec {
    pub name: String,
    pub ty: String,
    pub value: i64,
    pub delay_ms: u64,
}
```

此时 lib.rs 增加 `pub mod config; pub mod node;`，并导出 `pub use config::NodeSpec;` 和 `pub use node::{FlowError, Node, Registry, Resources};`。将本章 manifest 的 dependencies 加入自己的 Cargo.toml，然后就能编译 `03_node` 示例。第五章再替换 config.rs，并导出 GraphSpec/Edge；第六章加入 runtime 模块并导出 Graph/RunningGraph；第八章加入 reorder 模块；第十章加入注册宏。

下面包含错误类型、共享资源、接口、工厂和内置节点。先读 `Node`，再读 `Registry`，最后看 `Arithmetic`。

```rust
{{#include ../../labs/runtime-core/src/node.rs}}
```

### 读懂接口中较长的类型

`Box<dyn Node>` 允许运行器统一持有不同具体节点。`dyn` 表示运行时分派；调用 `process` 时，由对象实际类型决定执行哪段实现。

`ProcessFuture<'a>` 把不同实现产生的 Future 统一成一个可返回的类型。`Box` 把它放在堆上，`Pin` 约束它在等待过程中不被随意移动，`Send` 允许任务在线程之间转移，`'a` 表示 Future 可以借用这次调用的节点。

虽然现代 Rust 可以在 trait 中写 `async fn`，这里为了直接使用 `Box<dyn Node>`，显式返回装箱 Future，避免把对象安全问题藏在宏后面。每条消息会产生一次装箱开销，这是教学版的取舍，不能据此声称它具备生产版性能。

### 工厂为什么要收 NodeSpec

注册表中保存的不是某个正在运行的节点，而是一个构造函数。`name` 是节点实例名，`ty` 是工厂名。配置可以声明两个不同名字的 `add` 节点，并给它们不同的 `value`。状态属于实例，不属于字符串类型名。

工厂还接收同一个 `Arc<Resources>`。创建节点时克隆 Arc，只增加引用计数；不会给每个节点创建独立统计对象。

### 为什么使用 checked_add

直接整数运算在溢出时的行为可能随构建配置不同。教程将溢出变成 `FlowError`，这样调试和发布构建都能通过同一错误通道报告。`fail` 类型则专门用于注入故障，验证运行器收尾。

## 先单独运行节点，不急着建图

```rust
{{#include ../../labs/runtime-core/examples/03_node.rs}}
```

```bash
cargo run --locked --manifest-path labs/runtime-core/Cargo.toml --example 03_node
```

预期输入 3，得到 4，处理次数为 1。示例故意不通过图：接口本身应该可以独立验证。

真实源码对照：`flow-rs/src/node/mod.rs` 的 `NodeSlice` 包含构造器和 `NodeInfo`，`load_static` 按 `ty` 找节点或子图构造器，并支持克隆实例。教学表只保存普通节点工厂，未实现子图查找和实例克隆配置。

**练习：** 新增 `square` 节点一定要改运行器吗？

**答案：** 不需要。实现 `Node`、提供工厂并注册即可。第十章会完整实现这个扩展。
