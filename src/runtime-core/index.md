# 从零实现 MegFlow 框架核心

这一篇从一条能运行的消息流水线开始，逐步做出一个支持 TOML 建图、异步节点、有界队列、分支合流、重排、共享资源和错误取消的小框架。每章给出实现原因、完整代码入口、运行命令、具体结果和练习答案。

建议先读本篇，再进入原书从 Actor 到算法服务的 40 章。这里解决“框架是怎样写出来的”，原书主线继续解决“真实视频、模型和规则怎样接上框架”。两者共用真实源码背景，但教学工程独立位于 `labs/runtime-core`，不需要修改算法仓。

## 学完能得到什么

```text
TOML → GraphSpec → 校验 → Registry 创建 Node → 通道接线 → Tokio 执行
                                                   ↓
输入 Envelope → 节点处理 → 广播/合流 → 输出 Envelope
                  ↓
              共享资源、错误监督、显式取消
```

最终可以只改配置，把 `(x + 1) × 2` 换成分支图。还可以新增一个平方节点，注册后直接在配置中使用，不改运行器。

## 学习方式和文件约定

所有终端命令默认在**书根目录**执行，也就是含 `book.toml` 的目录。代码块通过 mdBook `include` 从真实 `.rs` 和 `.toml` 文件嵌入，书里的完整代码和可编译代码来自同一个文件。

| 阅读顺序 | 产物 | 对应文件 |
| --- | --- | --- |
| 01 | 框架地图 | 真实 `flow-rs` 模块 |
| 02 | 三节点线程流水线 | `examples/01_pipeline.rs` |
| 03 | 泛型消息信封 | `src/envelope.rs` |
| 04 | 异步节点、工厂和注册表 | `src/node.rs` |
| 05 | TOML 结构和图校验 | `src/config.rs` |
| 06 | 异步运行器 | `src/runtime.rs` |
| 07 | 分支、合流和计数 | `configs/diamond.toml` |
| 08 | 增量重排 | `src/reorder.rs` |
| 09 | 故障、取消和退出 | `supervise`、契约测试 |
| 10 | 自定义节点和注册宏 | `examples/08_plugin.rs` |
| 11 | 验证、源码对照和后续扩展 | 测试全文、源码指纹 |

不要一开始抄下整个最终工程。第二章先只用 `rustc` 写自己的第一版；后续按章节逐个添加模块。读到尚未完成的模块时，只运行当前示例，最终运行器在第六章才组装完成。附带的 `labs/runtime-core` 是完整参考答案，可随时对照。

## 先诚实约定实现范围

这是 MegFlow 核心思想的独立教学实现，不兼容生产版配置/API。数据通道固定传 `Envelope<i64>`，每个节点只有一个逻辑输入，多个上游通过同一个输入队列合流；不做异构端口类型推导。静态有向无环图只有一个外部入口和出口。

真实 MegFlow 的动态/共享子图、多层资源作用域、过程宏、Python/C 插件和性能监控在最后给出源码阅读方向，不能把本篇的简单注册宏等同于这些完整机制。教程不需要 GPU、模型、私有 registry 或视频解码器。

## 环境准备

需要 Rust/Cargo、mdBook。第一例只依赖标准库；异步部分依赖 Tokio、serde、toml，版本由提交的 `Cargo.lock` 锁定。

```bash
rustc --version
cargo --version
mdbook --version
cargo test --locked --manifest-path labs/runtime-core/Cargo.toml
mdbook build
mdbook serve --hostname 127.0.0.1 --port 3000
```

已有依赖缓存时，可以加 `--offline`。没有缓存时需要先在可联网环境下载依赖，`--offline` 不会替你安装依赖。实际验证记录见最后一章。
