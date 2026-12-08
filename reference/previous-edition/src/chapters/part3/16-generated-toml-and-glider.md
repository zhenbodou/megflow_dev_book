# 第 16 章 生成 TOML、Glider 与图编译产物

> **本章解决什么问题**：生成 TOML 有两千多行，但结构只有五种：`[[graphs]]`、`[[graphs.nodes]]`、`[[graphs.connections]]`、`[[nodes]]`、`[[resources]]`。本章教你按结构读，而不是逐行读。

> **前置知识**：第 10、15 章。  
> **完成后你能**：从 TOML 还原图拓扑、找出共享节点、识别模板变量、定位 Glider 入口与报警节点。

## 16.1 顶层结构

`ppls/v3.0.0/bw10/building_all.toml`：

```toml
main = "Glider"

[[graphs]]
name = "Glider"
  [[graphs.nodes]]
  name = "source"
  ty = "GliderServer"
  [[graphs.nodes]]
  name = "building_image_all"
  ty = "building_image_all"
  [[graphs.nodes]]
  name = "building_video_all"
  ty = "building_video_all"

[[graphs]]
name = "building_image_all"
  ...
[[graphs]]
name = "building_video_all"
  ...
[[graphs]]
name = "image"
  ...
[[graphs]]
name = "video"
  ...
```

阅读顺序：

1. `main` 指向入口图。
2. `Glider` 图里有两个子图节点：图片与视频。
3. `building_image_all`/`building_video_all` 是每路流的包装图（预处理、converter）。
4. `image`/`video` 是业务图（AlarmV2、Reorder、SkipNode）。

> **证据（源码已证实）**：`building_all.toml` 的 `main` 与 `[[graphs]]` 顺序；`ty = "image"`/`"video"` 是子图复用。

## 16.2 五种结构

### `[[graphs]]`

一个子图定义。子图可以被另一个节点用 `ty = "<graph_name>"` 复用。

### `[[graphs.nodes]]`

子图内节点：

```toml
[[graphs.nodes]]
name = "uncovered_skin_alert"
ty = "AlarmV2"
event_config_path = "{{WORKSPACE}}/configs/v3.0.0/bw10/image/uncovered_skin.json"

[graphs.nodes.params]
fps = 2
alert_api_version = "ai-paas"
[graphs.nodes.params.alert_kind]
ai-paas = "UNCOVERED_SKIN"
legacy = "uncovered_skin"
```

- `ty`：节点类型或子图名。
- `event_config_path`：报警配置路径。
- `params`：节点参数。
- `alert_kind`：事件类型映射。

### `[[graphs.connections]]`

```toml
[[graphs.connections]]
cap = 16
ports = ["building_hvc_det_sync_inf:out", "building_hvc_det_reorder:inp"]
```

`ports` 至少两个；超过两个是扇出。`cap` 是通道容量。

### `[[nodes]]`

顶层共享节点：

```toml
[[nodes]]
name = "building_hvc_det_sync_inf"
ty = "pplcore_std::SyncInference"
cloned = 4
related_nodes = ["MainGraphInference::...", ...]

[nodes.params]
batch_size = 8
timeout = 1000
device = "cma_uncached"
[nodes.params.model_params]
model_path = "{{WORKSPACE}}/models/bw10/hvc_det/..."
model_type = "DetectorAnchorBase"
```

共享节点只实例化一次，`related_nodes` 列出所有消费者。

### `[[resources]]`

```toml
[[resources]]
name = "mem_pool"
ty = "MemoryPool"
[resources.params]
device = "cma_uncached"
nbytes = ...
```

资源由 `res = ["mem_pool"]` 注入节点。

## 16.3 模板变量

生成 TOML 里到处都是：

```toml
port = {{ PORT }}
width = {{ WIDTH }}
height = {{ HEIGHT }}
model_path = "{{WORKSPACE}}/models/..."
```

这些不是 TOML 字面量，必须渲染后才能解析。渲染由 `app/server.py` 的 `dynamic_str` 完成：

```python
config = {
  "WORKSPACE": ".", "PORT": port, "GPUS": gpu_id, "GPU_ID": gpu_id[0],
  "MAX_STREAMS": args.max_streams, "MAX_QUOTA": args.max_streams,
  "DECODE_INTERVAL": args.decode_interval,
  "WIDTH": 1280, "HEIGHT": 720,
  "KEY_FRAME_ONLY": args.key_frame_only,
}
dynamic_str = toml.dumps(config)
```

**模板变量在启动时固化。** 改 `PORT`/`WIDTH` 后必须重启。静态检查要先用 Jinja 渲染，再解析；`check_bw10.py` 正是这么做的。

## 16.4 图拓扑：从 Glider 到报警

```text
Glider
 ├─ source: GliderServer
 ├─ building_image_all ──┐
 └─ building_video_all ──┘
        │
        ▼
  building_*_all
   ├─ converter: FrameConverterV2
   ├─ main_graph_preprocess: pplcore_std::MainGraphPreprocess
   └─ MainGraphInference: image/video
        │
        ▼
  image/video
   ├─ *_alert: AlarmV2
   ├─ *_reorder: Reorder
   ├─ skip_0: SkipNodeV2
   ├─ skip_exporter: OrderedMergeV2
   ├─ exporter: ToAlgoResultV2
   └─ encoder: pplcore_std::Encode
        │
        ▼
  顶层共享推理节点（SyncInference / CropSkeletonAttrInference）
```

**顶层节点在文件后半部分，业务子图在前半部分。** 不要因为先看到 AlarmV2 就以为模型节点在前。

## 16.5 共享关系怎么证明

看 `related_nodes` 与连接：

```text
building_hvc_det_sync_inf
  related_nodes = [
    "MainGraphInference::building_clean_det_reorder",
    "MainGraphInference::fire_alert",
    "MainGraphInference::building_skeleton_det_reorder",
    ...
  ]
```

这表示一个人体检测节点同时服务车辆、火焰、皮肤等分支。**不要从模型目录名或事件名推断共享。**

一个阅读 Caveat：本仓生成的 TOML 中，`image` 与 `video` 两套图各有一组同名顶层节点定义（当前文件中有 10 个 `[[nodes]]`，5 个名字重复出现），`related_nodes` 也不同。不要只按名字去重，也不要在没有运行时证据时断言“只实例化了一次”。以图编译/运行时日志为准；共享关系的可靠证据是 `related_nodes` 与连接，而不是名字出现次数。

```bash
# 统计每个共享节点被多少分支引用
rg -n '^name = |related_nodes' ppls/v3.0.0/bw10/building_all.toml
```

## 16.6 `ty` 如何解析

`ty` 先查已注册节点，再查子图名：

- `pplcore_std::SyncInference`：pplcore-std 注册的标准节点。
- `AlarmV2`：pplcore-rs 注册的报警节点。
- `FrameConverterV2`/`SkipNodeV2`/`ToAlgoResultV2`：pplcore-rs 的 bare-name 节点。
- `image`/`video`：子图名，作为节点复用。
- `CropSkeletonAttrInference`：本仓 `node_register!`。
- `building_image_all`：本仓生成器创建的子图。

**找不到 `ty` 时的错误通常是 `unexpected node type`。** 检查是否漏了 `mod.rs`、是否用了旧 crate 版本、是否拼写错误。

## 16.7 模型契约在 TOML 中长什么样

以皮肤节点为例：

```toml
[[nodes]]
name = "building_skin_attr_sync_inf"
ty = "CropSkeletonAttrInference"
cloned = 2
[nodes.params]
batch_size = 32
timeout = 1000
device = "cma_uncached"
[nodes.params.image_process]
class_names = ["body"]
device = "cma_uncached"
width = 128
height = 128
pixel_format = "BGR"
op_type = "CropSkeletonPartByKps"
attr_domain_name = "skin"
attr_exclude_names = ["skin.uncovered"]
attr_exclude_scores = [0.9]
skeleton_point_thr = 0.5
[nodes.params.model_params]
model_path = "{{WORKSPACE}}/models/bw10/skin/..."
model_type = "Classifier"
softmax = true
[[nodes.params.model_params.outputs]]
tensor_name = "convert_net_out"
output_format = "NC"
domain_name = "skin"
domain_type = "classes"
score_norm = "SOFTMAX"
```

读这张表，可以还原完整契约：

```text
输入：body 框 + 关键点 → 裁剪四肢 → 128×128 BGR
模型：Classifier，softmax，NC 输出
输出域：skin，类别 skin.covered/skin.uncovered
过滤：exclude skin.uncovered > 0.9 的局部
```

**模型路径、类型、输入布局、输出映射、域/类别都在这里。** 不要只看 `param.json`，生成 TOML 才是运行时实际参数。

## 16.8 TOML 阅读练习

```bash
# 工作目录：算法仓根
rg -n '^\[\[graphs\]\]|^name = |^ty = |event_config_path|model_type|cloned|related_nodes' \
  ppls/v3.0.0/bw10/building_all.toml | less
```

按顺序回答：

1. 入口图是什么？
2. 有几个业务子图？
3. 哪些节点是共享的？
4. 每个事件对应哪个 `event_config_path`？
5. 哪些节点有 `cloned`？
6. 哪些路径还是模板变量？

## 本章检查清单

- [ ] 能说出 TOML 的五种结构。
- [ ] 能还原 `Glider → building_*_all → image/video → AlarmV2` 的嵌套。
- [ ] 能用 `related_nodes` 证明共享关系。
- [ ] 能识别模板变量并知道渲染来源。
- [ ] 能从节点参数还原模型契约。

## 练习

1. **概念题**：为什么 `ty = "video"` 能作为节点类型？
2. **源码追踪题**：找出 `building_all.toml` 中所有 `event_config_path`，逐一确认文件存在。
3. **实操题**：渲染 TOML 并统计节点数、连接数、共享节点数。
4. **故障诊断题**：生成 TOML 中出现 `model_type = "FacePostFilter"`，但本仓没注册该 Filler，说明发生了什么？如何修复？

## 与下一章的关系

TOML 是图期产物；下一章向上看构建期：`project.toml`、repacker、Dockerfile 如何把它变成镜像或包。
