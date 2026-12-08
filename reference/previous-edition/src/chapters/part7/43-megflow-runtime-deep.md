# 第 43 章 MegFlow 运行时深入

> **本章解决什么问题**：第 10 章讲了“图、节点、消息”的概念，本章回答源码级问题：TOML 在哪里被解析/优化/类型检查？Actor 如何 spawn？共享节点如何把结果分发回每路流？`ty` 到底在哪里解析？

> **前置知识**：第 4、10 章。  
> **完成后你能**：从错误信息定位到 MegFlow 的具体阶段与源码文件。

## 43.1 workspace 与 crate 分工

参考仓 `megflow` 的 workspace：

```text
flow-rs       核心运行时：配置解析/优化/类型推断/图/节点/通道/资源
flow-derive   过程宏：Node/Actor/Parser、inputs/outputs/methods、注册宏
flow-message  消息类型：FrameResult/ItemResult/Rect/Image/...
flow-plugins  内置服务节点：glider、python/limbo 等
flow-python   pyo3 cdylib，导出 Python 模块 megflow
flow-cffi     C ABI（条件成员）
```

`flow-cffi` 在 `GITHUB-REMOVE` 块内；`flow-quickstart` 不是成员。

## 43.2 图构建十步

```text
1. Parser::from_str(current_dir, template, dynamic)
     templar 渲染 {{...}} + dynamic TOML
2. toml::from_str → Config/Graph
3. preprocess：为每个 graph 建 GraphSlice/端口占位
4. translate_config：
     translate_node → node::inputs/outputs(local_key, ty)
     translate_conn → ports 解析/rx/tx
     global_res 传播
5. optimizer：flatten、graph 构建、PassManager
6. postprocess：连接检查 + 类型推断
7. 可选 graphviz dump
8. load_impl：
     全局 resources
     顶层 [[nodes]] add_shared
     每个 GraphSlice.cons → Graph::load
9. 每路流：
     Graph::load → AnyNode::new → 节点/子图实例
     AnyChannel::make → ChannelStorage
     DynPorts 配置
10. Graph::start → spawn actors
```

对应源码：

```text
flow-rs/src/config/parser.rs
flow-rs/src/config/presentation.rs
flow-rs/src/config/preprocess/port_info.rs
flow-rs/src/config/mod.rs
flow-rs/src/config/optimizer/mod.rs
flow-rs/src/config/postprocess/{conn_check,type_infer}.rs
flow-rs/src/lib.rs
flow-rs/src/graph/mod.rs
flow-rs/src/graph/node.rs
flow-rs/src/channel/storage.rs
```

> **证据（源码已证实）**：参考仓 `megflow` 的上述文件与符号；核查版本见附录 C。

## 43.3 `ty` 解析

`translate_node` 调用 `node::inputs/outputs(local_key, ty)`：

```text
先查 NodeSlice registry（Rust/Python 注册的节点）
再查 GraphSlice registry（子图名）
都没有 → "unexpected node type"
```

`load_static` 重复同样的查找：

```text
NodeSlice.cons / GraphSlice.cons
否则 "unexpected node type"
```

因此 `ty` 必须与注册名完全一致：

- Rust `node_register!("Name", Ty)` 的 `"Name"`；
- Python `@register(name=...)` 的 name；
- 或子图名。

本仓的 `CropSkeletonAttrInference`、`AlarmV2`、`pplcore_std::SyncInference`、`image`/`video` 都走这个解析。

## 43.4 Actor 与 `exec`

`Node` trait 负责端口/生命周期；`Actor` 负责 spawn：

```rust
pub trait Actor: Node + Send + 'static {
    fn start(self: Box<Self>, Context, ResourceCollection, Arc<NodeStats>) -> JoinHandle<Result<()>>;
}
```

`exec` 不是 trait 方法，而是由宏生成：

- `#[methods]` 生成 `impl Actor`：`initialize` → 循环 `exec` → `finalize`。
- `#[derive(Actor)]` 生成类似循环。
- `#[derive(Node)]` 只实现端口/`forward_empty`/`get_name`。

> **证据（源码已证实）**：`flow-rs/src/node/mod.rs`；`flow-derive/src/{methods,actor,node}.rs`。

## 43.5 端口与宏

```rust
#[inputs(inp: ArcFrameResult)]
#[outputs(out: ArcFrameResult)]
#[derive(Node)]
struct MyNode { ... }

#[methods]
impl MyNode {
    fn new(name: String, args: &Args) -> Result<Self> { ... }
    async fn exec(&mut self) -> Result<()> { ... }
}
```

端口类型：

```text
T       单个
[T]     Vec
{T}     HashMap
dyn T   动态端口
```

宏生成 `ReceiverT<T>`/`SenderT<T>`，并在 `exec` 中收发。

## 43.6 通道与反压

```text
cap > 0  → bounded(cap)
cap == 0 → unbounded
send 满 → 等待 send_ops
recv 空 → 等待
batch_recv(n, dur) 可批收
```

空消息 flush 协议：

- sender 每个 epoch 递减；
- 所有 sender flush 后投递一个 dummy；
- receiver 收到 `Err`，统计 `empty_n`；
- `forward_empty` 在 fan-out 中保留 flush。

**`cap` 不是越小越省内存**：太小会频繁阻塞，太大增加延迟。

## 43.7 `Envelope`

```rust
pub struct Envelope<M> {
    info: EnvelopeInfo,
    msg: Option<M>,
}
pub struct EnvelopeInfo {
    skipped, weight, partial_id,
    from_addr, to_addr, transfer_addr,
    extra_data: Option<Arc<dyn Any + Send + Sync>>,
}
```

- `skipped`：节点可跳过但仍转发。
- `weight`：批处理权重。
- `partial_id`：Reorder 排序。
- `from_addr`/`to_addr`：路由。
- `transfer_addr`：共享节点回传。
- `extra_data`：任意扩展。

`take/seal/repack/unpack` 用于在保留元数据的同时换 payload。

## 43.8 共享节点

```text
顶层 [[nodes]] → load_impl 调 node::add_shared
  → SharedNodeCollection 懒加载 SharedRunner
    → 每个端口建通道，cap = 所有图中最大 cap
    → 输入打 transfer_addr
    → 输出按 transfer_addr 分发回各图
```

`cloned=N`：N 个 Actor 实例，仍是一个逻辑共享节点。

共享节点让多路图复用同一逻辑入口，但不能由此断言“只加载一份模型”。
`SharedRunner::new` 调用 `load_static` 创建 Actor 集合，`cloned` 影响实例数；
模型/session 是否复用还取决于节点构造、缓存键和资源实现。需检查实际会话和设备内存后下结论。
证据：`flow-rs/src/node/shared/runner.rs :: SharedRunner::new` 与 `flow-rs/src/node/mod.rs :: load_static`。

## 43.9 动态子图

- `DynDemux`：按 `to_addr` 创建/路由每流子图。
- `DynPorts`：`broker` 按 topic 管理子图实例；`create/fetch` 返回通道。
- `DynOutTransform`/`DynInTransform`：动态端口适配。

Glider 的每路流就是通过 `DynPorts::create_spec` 创建对应 pipeline 图。

## 43.10 GliderServer

`flow-plugins/src/glider/mod.rs`：

```rust
#[inputs(inp: dyn ArcFrameResult)]
#[outputs(out: dyn ArcFrameResult)]
#[derive(Node, Actor, Default)]
struct GliderServer { ... }
node_register!("GliderServer", GliderServer);
```

`initialize` 把 `pipeline_names` 传给 `AnalyzeServiceOption`；`exec` 构建 `AlgoPipelineBuilder`，启动 `AnalyzeService`。

`flow-plugins/src/glider/pipeline.rs`：

- `send`：注入 task_info/custom settings，pack Envelope。
- `recv`：把 FrameResult.metas/output_images 转成 AnalyzeImageResponse。
- `build`：`req2toml` + `build_graph` + `DynPorts`。

## 43.11 flow-python

`flow-python/src/lib.rs`：

```text
#[pymodule] megflow
GraphBuilder(config_path/config_str, dynamic_path/dynamic_str,
             plugin_path/module_path, dump, debug)
Graph(inputs/outputs)
version/finalize/list_plugins
```

`GraphBuilder::build` 释放 GIL 并启动 MainGraph；`Graph.wait/close` 停止/等待。

Python 节点通过 `megflow.registry.register` 注册，`PythonLoader` 加载，`PyNode` 每帧调用 Python `exec`。

## 43.12 从错误定位阶段

| 错误 | 阶段 | 首查 |
| --- | --- | --- |
| TOML 解析失败 | 1-2 | 模板未渲染/语法 |
| `unexpected node type` | 4/9 | `ty` 注册名/子图名 |
| 连接类型不匹配 | 6 | 端口类型/连线 |
| 共享节点嵌套错误 | 8 | 顶层/子图声明 |
| `shared node` 无输出 | 8 | `transfer_addr`/端口 |
| Python 节点找不到 | 4/9 | `plugin_path`/注册 |
| Glider 起不来 | 10 | 端口/图名/环境 |

## 本章检查清单

- [ ] 能背出图构建十步。
- [ ] 知道 `ty` 的两级查找。
- [ ] 能解释 Actor/exec 由宏生成。
- [ ] 能说出共享节点/动态子图的机制。
- [ ] 能从错误定位阶段。

## 练习

1. **概念题**：为什么 `#[derive(Node)]` 单独不足以让节点跑起来？
2. **源码追踪题**：在 `flow-rs/src/config/mod.rs` 中找到 `translate_node`/`translate_conn`。
3. **实操题**：为一个自定义节点写出端口/宏/注册的最小骨架。
4. **故障诊断题**：日志 `unexpected node type [X]`，列出四级检查。

## 与下一章的关系

MegFlow 提供运行时；下一章进入 PPLCore 的两个 crate：标准视觉节点、AlarmV2、Filler 与模型会话。
