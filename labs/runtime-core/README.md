# MegFlow 框架核心复写实验

对应 mdBook 的“从零实现 MegFlow 框架核心”篇。完整参考答案使用 Tokio + serde + toml，不依赖私有 MegFlow crate、模型和设备。

从书根目录运行：

```bash
cargo test --locked --manifest-path labs/runtime-core/Cargo.toml
cargo run --locked --manifest-path labs/runtime-core/Cargo.toml --example 04_linear
cargo run --locked --manifest-path labs/runtime-core/Cargo.toml --example 05_diamond
python3 scripts/verify_runtime_core.py
```

例子 01 可单独 rustc 编译，后续例子逐个展示消息、异步接口、建图、分支、取消、重排、扩展节点。书中直接 include 本目录源码。教学版只有一个外部入口/出口、静态 DAG、i64 数据通道；完整边界与生命周期约定见正文。
