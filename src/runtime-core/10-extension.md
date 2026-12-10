# 10 扩展节点和注册宏：理解宏之前先会手写

当前运行器只依赖 `dyn Node`，所以增加一个平方节点无需修改运行器或图解析器。扩展接口是否真的有效，应该用一个不在框架内置列表里的节点验证。

## 完整扩展程序

```rust
{{#include ../../labs/runtime-core/examples/08_plugin.rs}}
```

```bash
cargo run --locked --manifest-path labs/runtime-core/Cargo.toml --example 08_plugin
```

预期 `[4,9,16]`。Square 的实现只处理业务数字，不需要知道通道、图结构、任务取消和输出接线。这些责任仍由运行器承担。

这个例子不更新内置 Resources.processed，因此不能拿该计数器当自动统计所有扩展节点的指标。若要统一统计所有节点，把统计放到运行器调用 process 的边界，并对成功、失败、耗时分别定义口径。

## 库入口和宏全文

```rust
{{#include ../../labs/runtime-core/src/lib.rs}}
```

这里的 `register_node!` 只是把参数转发给 `registry.register`，返回值仍是 Result，所以调用处能使用 `?`。`$crate` 常用于宏中引用所属库的路径；本宏只调用传入对象的方法，没有内部库路径需要解析。

这个宏没有动态库扫描、自动收集和过程宏生成，也不会根据字段声明生成端口。它只是一个非常薄的声明宏。先看到这么薄的一层，才能避免把“宏”想成框架自动理解代码的神秘机制。

## 回到真实 flow-derive

真实 `flow-derive/src/actor.rs` 会生成 `Actor::start`。本地版本先初始化节点，再生成循环调用 `exec` 的任务；循环涉及 profile、forward_empty 和输入关闭判断；退出后执行 close/finalize。

真实 `Node` derive 还要生成端口接线等实现，`#[methods]` 处理方法接口。注册机制还维护节点元信息，建图时不仅要找业务构造器，还要知道端口形状和消息类型。

因此继续实现生产风格宏的顺序应是：先手写完整 Node/Actor → 为一种固定节点生成同样代码 → 对比展开结果 → 再支持多端口、泛型和动态端口。不要先写一个覆盖不了语义的 derive，再让用户替宏修错。

## Python 插件为什么需要单独一层

可以从 `flow-rs/src/loader/python/node.rs` 的 `PyNode` 开始读。真实实现涉及 PyObject、Python GIL、输入输出端口包装和对象析构；相关路径还使用 stackful。简单调用一个 Python 函数，不能替代这一整套跨语言执行协议。

若继续扩展教学框架，需要先定义：消息正文怎样转换；Python 异常怎样变成 FlowError；等待端口时能否让出执行；图取消后谁释放 Python 对象；对象析构在哪条线程执行。本篇没有提供经过验证的 Python 插件实现。

**练习：** 两个节点实例都用 square 类型，会共享可变业务状态吗？

**答案：** 不会自动共享。工厂每调用一次创建一个新对象。只有显式传入同一个 Arc 资源等共享对象，才会共享对应状态。
