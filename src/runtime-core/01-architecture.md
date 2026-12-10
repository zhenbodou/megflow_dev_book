# 01 从一条业务链看框架分工

先想一个具体需求：输入若干数字，先加 1，再乘以 2，最终返回结果。最直接的写法是 `double(add(value))`。它能算对，但处理所有阶段的执行路径只有一条；一个阶段很慢时，其他阶段无法独立推进。

把两个函数拆成独立节点，中间放队列，就有了流水线。节点只处理自己的输入，框架负责连接和启动。视频里的“解码 → 检测 → 跟踪”也是同样的组织思路，区别在于数据类型、资源和时序更复杂。

## 真实仓库的职责边界

本次阅读的真实框架根目录是 `/data/code/megflow_stand/megflow`。当前建筑算法仓位于 `/data/algorithm_warehouse/megflow-building-std`。二者不是同一个项目。

| 工程 | 主要负责什么 | 不应混淆的地方 |
| --- | --- | --- |
| `flow-rs` | 建图、端口、通道、节点执行、资源 | 框架运行核心 |
| `flow-derive` | 为节点生成端口连接和执行代码 | 宏生成代码也需要阅读 |
| `flow-message` | Frame、Image、Item 等算法数据 | 框架信封定义在 `flow-rs/envelope` |
| `flow-python`、loader | Python API 与节点桥接 | 涉及 GIL 和跨语言生命周期 |
| `pplcore-rs`、`pplcore-std` | 模型、图像处理、告警等公共节点 | 算法能力建立在框架之上 |
| 建筑算法仓 | 组合业务图、配置和算法扩展 | 使用框架的应用 |

这里的 `Node` 与 `Actor` 也有分工。真实 `Node` trait 负责设置端口、关闭端口、判断输入关闭等图交互；`Actor::start` 负责把节点放进运行时。教学版先把业务处理抽象成一个 `Node::process`，接线和启动统一交给运行器，避免一上来被宏展开和动态端口淹没。

## 沿外部入口读一次

打开真实 `flow-rs/src/lib.rs`，找 `Builder::build`、`build_dup` 和 `load_impl`。配置经过解析、预处理、内部表示转换、优化和后处理后，框架为图注册构造器；之后才创建 `MainGraph`。

再打开 `flow-rs/src/graph/mod.rs`，查 `MainGraph::input`、`output`、`start` 和 `stop`。获取端口与启动图是不同动作。`start` 返回一个句柄，调用者还需要等待结果；`stop` 关闭图，并不意味着所有异步任务已经同步结束。

```text
Builder.build()
    → 解析与校验
    → 节点/图构造器、资源和连接
    → MainGraph
    → input()/output() 获取边界
    → start() 启动
    → 等待返回句柄，确认退出结果
```

本地 README 仍提到 async-std，但本地 `flow-rs/src/rt/mod.rs` 已经封装 Tokio。读框架时，README 帮你找方向，实际运行语义要回到当前代码。

## 先记住三个问题

遇到任何数据结构，都问：谁持有它？谁能修改它？什么时候释放它？例如队列中的消息归队列持有，节点收到后归节点处理过程持有；发送端多保留一个副本，就可能影响“什么时候结束”。后面死锁和 EOF 问题大多能从这三个问题推出来。

**练习：** `flow-message` 和 `Envelope` 是同一层吗？

**答案：** 不是。Frame 等是业务数据，Envelope 是框架携带业务数据及附加信息的外壳。一个框架可以传数字，也可以传 Frame，不必把图像结构写死在调度器里。
