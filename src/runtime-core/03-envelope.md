# 03 信封：计算改变正文，消息身份继续传递

上一章使用了一个局部 `Envelope`。现在把它提取成库模块，增加处理路径 `route`，用于观察消息到底经过哪些节点。

从现在起，工程叫 `mini-megflow-runtime`，Cargo 中的连字符在 Rust 导入时写成下划线。参考目录如下：

```text
labs/runtime-core/
├── Cargo.toml
├── src/lib.rs
├── src/envelope.rs
├── examples/
├── configs/
└── tests/contracts.rs
```

## 先写消息模块

如果你正在从空目录复写，可以先执行下面的命令，再只创建本章需要的模块。后续章节出现新模块时才向 lib.rs 加声明，不能提前声明尚不存在的模块。

```bash
cargo new --lib /tmp/my-mini-megflow
cd /tmp/my-mini-megflow
```

将 Cargo.toml 的 package.name 改成 `mini-megflow-runtime`。本章的 `src/lib.rs` 暂时只需要：

```rust
pub mod envelope;
pub use envelope::Envelope;
```

写好下面的 `src/envelope.rs`，把本章示例保存成 `examples/02_envelope.rs`，然后在自己的工程里执行 `cargo run --example 02_envelope`。正文其余带 manifest-path 的命令运行的是书中完整参考工程，注意区分两种工作目录。

```rust
{{#include ../../labs/runtime-core/src/envelope.rs}}
```

`map<U>` 的意思是允许变换后的正文采用另一种类型。`FnOnce(T) -> U` 表示传入一个处理函数，它可以取得原正文所有权并产生新正文。`self` 按值传入，所以这次转换不会留下另一个还可修改的旧信封。

比如输入是 `Envelope<i64>`，正文 3，序号 7，处理路径 `source`。把正文转成字符串后，应该是 `Envelope<String>`，正文 `value=6`，序号仍为 7，路径仍为 `source`。

```rust
{{#include ../../labs/runtime-core/examples/02_envelope.rs}}
```

```bash
cargo run --locked --manifest-path labs/runtime-core/Cargo.toml --example 02_envelope
```

## 为什么不能每个节点都重新 new

如果每个节点都 `Envelope::new(0, result)`，计算数值也许正确，但所有消息身份都变成 0。并发分支回来后，无法知道结果属于哪次请求。错误会出现在业务配对层，却起源于处理节点丢了元信息。

教学运行器会在节点成功处理后向 `route` 加入节点实例名。这个字段用于观察和测试，真实系统如果每帧都累积字符串，会有额外内存成本，不应不加分析就搬进高吞吐路径。

## Clone 是否意味着复制图像

这里的正文是 `i64`，复制成本很小。但泛型 `Clone` 的代价由正文决定：`Vec<u8>` 通常复制像素，`Arc<Image>` 通常只增加共享引用计数。框架层出现 `.clone()`，不能直接推断是零拷贝，也不能直接推断它复制了整张图。

实际 `flow-rs/src/envelope/envelope.rs` 把 `EnvelopeInfo` 和 `Option<M>` 放在一起，`unpack()` 取出正文，`repack()` 换正文并克隆元信息。本地 `EnvelopeInfo` 包含 `partial_id`、地址、weight、skipped 和扩展数据等。教学 `seq`、`route` 是为了便于理解，自行设计的字段，不是生产 API 的复制。

**练习：** 为什么正文用 `Option<M>`？

**答案：** 允许从信封中取走正文后，仍保留信封及元信息。真实 `unpack()` 在正文已取走时会 panic，因此不要对同一个信封重复取正文。教学版使用所有权转换，先不引入“空正文信封”的状态。
