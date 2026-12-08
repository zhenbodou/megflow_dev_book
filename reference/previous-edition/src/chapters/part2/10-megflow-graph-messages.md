# 第 10 章 MegFlow 图、节点、消息与并发

> **本章解决什么问题**：为什么同一个模型节点只实例化一次，却能服务多路流？为什么加一个 `cloned` 会改变延迟？为什么 `Envelope` 里既有 payload 又有 `skipped/weight/from_addr`？本章解释 MegFlow 的执行模型。

> **前置知识**：第 4、8、9 章。  
> **完成后你能**：读懂生成 TOML 的节点/连接/子图，理解 Actor、通道、反压、共享资源与动态子图。

## 10.1 Actor 模型

每个节点是一个 Actor：

```text
┌─────────┐   channel(cap=4)   ┌─────────┐
│ Node A  │ ─────────────────→ │ Node B  │
│ exec()  │                    │ exec()  │
└─────────┘                    └─────────┘
```

- 节点在异步任务里循环执行 `exec()`。
- `exec()` 内从输入端口 `recv().await`，处理，再 `send().await`。
- 节点之间用有界 MPMC 通道连接，容量 `cap` 形成反压：下游慢，上游会被阻塞/丢弃（取决于策略）。

> **证据（文档记录 + 源码）**：MegFlow `flow-rs` 的 `Builder::build` 负责解析、优化、类型检查、实例化；`flow-message` 定义 `Envelope`。具体符号见第 43 章。

## 10.2 消息：`Envelope` + `ArcFrameResult`

通道里传的不是裸帧，而是：

```rust
Envelope<ArcFrameResult>
```

`Envelope` 携带路由与调度元数据：

```text
skipped       是否被跳过
weight        批处理权重
partial_id    重排用
from_addr     来源地址/通道
to_addr       目标地址/通道
extra_data    额外信息
payload       实际消息
```

`ArcFrameResult` 是共享帧对象：

```rust
Arc<RwLock<FrameResult>>
```

一帧的所有节点读写同一个 `FrameResult`：

```text
FrameResult
  ├── frame_id / pts / recv_ts
  ├── items: HashMap<item_id, ItemResult>
  ├── images: HashMap<name, Image>
  ├── output_images
  ├── binds: [(item_id, item_id)]
  ├── failed_tracks
  └── metas: 报警/事件 JSON
```

`ItemResult` 包含：

```text
category, rect, normed_rect, score
track_id, track_state
keypoints, segmentation
classified_results[domain]
regressed_results[domain]
features, metas
```

**节点不是返回新帧，而是就地修改共享帧。** 这解释了为什么过滤器链可以逐个 `retain`，也解释了为什么锁粒度很重要。

> **证据（源码已证实）**：`flow-message/src/algo_base/frame.rs` 的 `FrameResult`、`item.rs` 的 `ItemResult`（参考仓 `megflow`）；本仓 `src/nodes/crop_skeleton_attr_inference.rs` 直接读写 `frame.items` 与 `item.metas`。

## 10.3 子图与共享

两类节点：

| 类型 | 生命周期 | 典型内容 |
| --- | --- | --- |
| 顶层 `[[nodes]]` / `[[resources]]` | 应用级，所有流共享 | 模型、内存池、数据库池 |
| `[[graphs.nodes]]` | 每个流一份 | 业务分支、AlarmV2、跟踪器 |

为什么模型要放顶层？如果每个流都加载一份模型，显存/内存会随流数线性增长，模型加载也会重复。共享节点在顶层声明一个逻辑入口，通过路由信息分发结果；cloned 仍可能创建多个 Actor，模型/session 是否复用还要检查实现。related_nodes 是图构建关系，运行回传需追 transfer_addr，详见第 43 章。

```toml
[[nodes]]
name = "building_hvc_det_sync_inf"
ty = "pplcore_std::SyncInference"
cloned = 4
related_nodes = ["MainGraphInference::...", ...]
```

`cloned = 4` 是**同一逻辑节点的 4 个实例**，用于吞吐；不是 4 份不同模型。共享关系要看图拓扑，不要看模型目录名。

> **证据（源码已证实）**：`ppls/v3.0.0/bw10/building_all.toml` 的 `[[nodes]]` 与 `related_nodes`；`building_hvc_det_sync_inf` 被多个 `MainGraphInference::*` 分支引用。

## 10.4 动态子图

多路流场景用 `DynDemux` + `DynPorts` 按 `from_addr` 动态创建/路由子图。每个流有自己的业务状态，但共享模型/资源。

这解释了两个常见现象：

1. 监控里只有一个模型节点，但有多路流的结果。
2. 过滤器的状态必须按 `track_id`/流隔离，不能用一个全局变量。

## 10.5 TOML 图结构

```toml
main = "Glider"

[[graphs]]
name = "Glider"
  [[graphs.nodes]]
  name = "source"
  ty = "GliderServer"

[[graphs]]
name = "building_video_all"
  [[graphs.nodes]]
  name = "converter"
  ty = "FrameConverterV2"
  [[graphs.connections]]
  ports = ["converter:out", "main_graph_preprocess:inp"]
```

关键规则：

- `main`：入口图。
- `ty`：先查注册的节点类型，再查子图名。`ty = "video"` 表示复用名为 `video` 的子图。
- `ports = ["a:out", "b:inp"]`：连接；超过两个表示扇出。
- `:tag` 后缀：选择带标签的端口（SkipNode 分流）。
- `res = ["mem_pool"]`：注入资源。
- `cloned = N`：克隆节点。
- 节点上的额外键会作为 `args` 传给构造函数。

> **证据（源码已证实）**：`building_all.toml` 的 `Glider → building_image_all/building_video_all → image/video → AlarmV2` 结构；`ty = "image"`/`"video"` 是子图复用。

## 10.6 编译与优化阶段

```text
解析 TOML
  → 预处理
  → 翻译
  → 优化 passes（插入 demux/transform/reorder、融合、内存池）
  → 连接检查 + 类型推断
  → 实例化共享资源/节点
  → MainGraph
```

优化器会改变图：

- `flatten_dag_with_merge_node`：展平 DAG，插入合并节点。
- `init_related_nodes`：为 Reorder/skip 建立关联。
- `insert_skip_node_v2`：按事件分流。
- `insert_mem_pool`：共享内存池。
- `add_glider_server`：包一层 Glider source。

**因此，生成 TOML 不是手写图的简单序列化，而是优化后的结果。** 读图时要对照生成器与优化器。

## 10.7 端口、通道与背压

```toml
[[graphs.connections]]
cap = 16
ports = ["building_hvc_det_sync_inf:out", "building_hvc_det_reorder:inp"]
```

`cap=16` 表示这条边最多缓存 16 条消息。容量太小会频繁阻塞；太大增加内存和延迟。生成器通常按节点类型设置不同容量（检测输出 16，报警输入 4）。

背压的表现：

- 上游 `send` 等待；
- 队列增长；
- 端到端延迟上升；
- 严重时丢帧或超时。

性能章节会讲如何用队列深度与节点计时区分“模型慢”和“下游堵”。

## 10.8 Python 与 Rust 的边界

`flow-python` 让 Python 节点/图与 Rust 运行时交互。算法仓的 Python 主要做**图生成与启动**，真正的每帧处理在 Rust。`app/server.py` 用 `megflow.Graph` 加载 TOML 与插件目录 `./nodes`。

```python
g = Graph(config_path=..., plugin_path="./nodes", dynamic_str=..., dump=False, debug=...)
g.wait()
```

`plugin_path` 指向 Python 节点目录；Rust 插件通过 `export()` 注册。两者都必须在图构建前就绪。

## 本章检查清单

- [ ] 能解释 Actor、通道、`cap` 与反压。
- [ ] 能说出 `Envelope` 与 `FrameResult` 的分工。
- [ ] 能区分顶层共享节点与每流子图节点。
- [ ] 能读懂 `ty`、`ports`、`res`、`cloned`、`related_nodes`。
- [ ] 知道生成 TOML 经过优化器，不是手写图的直译。

## 练习

1. **概念题**：为什么模型节点要放顶层，而报警节点放子图？
2. **源码追踪题**：在 `building_all.toml` 中找出一个被多个事件共享的节点，列出所有引用它的分支。
3. **实操题**：画出 `Glider → building_video_all → video → AlarmV2` 的子图嵌套关系。
4. **故障诊断题**：多路流下模型只加载一次但内存持续增长，优先怀疑哪类状态？

## 与下一章的关系

理论讲完，下一章用教学模拟器把 Actor、帧结果、跟踪与过滤链跑起来。模拟器不是 MegFlow，但能让你看到状态如何流动。
