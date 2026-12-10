# 11 验证、源码对照和下一步

一本实现教程至少需要证明两件事：书中的代码确实能运行，代码的行为与文字描述一致。这里把验证分成正常路径和容易被遗漏的失败路径。

## 一次性运行

在书根目录执行：

```bash
python3 scripts/verify_runtime_core.py
```

脚本运行格式检查、契约测试、全部八个示例和 mdBook 构建；任何一步失败都会停止。默认使用离线和锁定依赖模式；没有缓存时先执行：

```bash
cargo fetch --locked --manifest-path labs/runtime-core/Cargo.toml
```

也可以只检查代码：

```bash
cargo fmt --manifest-path labs/runtime-core/Cargo.toml -- --check
cargo test --locked --manifest-path labs/runtime-core/Cargo.toml
```

## 契约测试全文

```rust
{{#include ../../labs/runtime-core/tests/contracts.rs}}
```

| 关注点 | 测试证据 | 为什么需要 |
| --- | --- | --- |
| 信封换类型 | 身份和 route 保留 | 防止业务结果配错请求 |
| 坏图 | 容量、重名、未知节点、重复边、环 | 在启动任务前失败 |
| 背压和 EOF | try_send 返回 Full，关闭后排空 | 不靠睡眠猜队列行为 |
| 连续输入 | 容量 2、发送 100 条 | 暴露先发送后接收导致的等待环 |
| 分支 | 六条结果、路径、计数 15 | 防止误实现为负载均衡 |
| 未知类型 | start 返回错误 | 防止启动半张图 |
| 业务错误 | 下游 fail，输入 100 条 | 确认上游可以收尾 |
| 算术溢出 | checked 运算返回 Err | 避免构建模式影响语义 |
| 取消 | 图等输入时显式取消 | 确认无数据也可退出 |
| panic | 注入节点 panic | 区分 JoinError 与业务 Err |
| 重排 | 连续前缀、重号、缺号、缓存上限 | 避免无限等待和无限缓存 |

超时测试不是实时性能承诺，三秒只是为教学环境中的死锁设一个检查边界。并发图的测试比较结果身份和值，不依赖分支到达的先后。

## 源码证据

本篇依据的框架快照 HEAD 为 `95f870bfefd48fa31f9cf88320de4cc177985c72`。还记录了实际读到文件的 SHA-256，因为工作区文件可能与 HEAD 不同。指纹文件在 `labs/runtime-core/source-map.json`，验证记录在本篇的“本次交付记录”页面。

| 教学实现 | 真实路径（相对 megflow 根） | 重要差异 |
| --- | --- | --- |
| Envelope | `flow-rs/src/envelope/envelope.rs` | 教学 seq/route 自定义；真实有 EnvelopeInfo 和空正文 |
| 有界队列 | `flow-rs/src/channel/storage.rs` | 真实 cap=0 为无界；教学拒绝 0 |
| Node/Registry | `flow-rs/src/node/mod.rs` | 真实另有 Actor、元信息、端口和子图构造器 |
| GraphSpec | `flow-rs/src/config/` | 真实支持更丰富的模板、优化和端口检查 |
| Graph/start | `flow-rs/src/graph/mod.rs` | 本教程仅静态、单入口出口、统一 i64 |
| 任务运行时 | `flow-rs/src/rt/mod.rs` | 本地核心已封装 Tokio |
| 广播 | `flow-rs/src/node/bcast.rs` | 教学每路都 clone |
| 重排 | `flow-rs/src/node/reorder.rs` | 真实使用 partial_id；教程有显式错误和缓存上限 |
| 共享资源 | `flow-rs/src/resource/collection.rs` | 教学无名称映射和多层作用域 |
| 注册宏 | `flow-derive/src/actor.rs` 等 | 教学宏不生成 Actor/端口代码 |

## 建筑算法仓如何接到这条链

当前仓的 `src/lib.rs::export` 调用公共算法库 export，注册通用和仓内能力；图生成器及配置再引用这些能力。需要继续沿“生成器 → 生成 TOML → 节点 ty → Rust 注册 → 节点处理”追踪，不能看到某个目录就断定它已进入运行图。

当前仓的 Cargo.toml 使用 registry 版本依赖，旁边有框架 checkout 并不自动替换它。验证真实二进制对应哪份源码，需要查看最终根项目 manifest、Cargo.lock 和构建输入。

## 下一轮独立实现任务

完成本篇后，先做一个改动证明你掌握了核心：增加 subtract 节点，不改 runtime；给不同实例配置不同减数；写一张分支图；测试故障不会挂住；最后解释每个 Sender 由谁持有。

接着再依次增加：异构消息与命名端口、统一节点统计、取消安全的会话守卫、静态子图展开、共享节点和动态子图。每增加一种能力，先写清消息身份、缓存与结束协议，再写实现。

真实模型推理、视频解码、Glider/MMCV 接入和算法仓交付继续阅读原书主线。那些能力涉及硬件和外部服务，本篇的离线单元测试没有验证它们。
