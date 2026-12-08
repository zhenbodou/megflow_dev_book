# 第 15 章 逐行读懂 BW10 图生成器

> **本章解决什么问题**：`building_bw10.graph.py` 只有 90 行，却决定了整个 BW10 镜像的节点、模型、共享关系与报警链。本章逐段解释每个构建器产生什么，以及哪些参数会进入生成 TOML。

> **前置知识**：第 9、10、14 章。  
> **完成后你能**：修改生成器并预测生成 TOML 的变化；判断一个改动应该改生成器还是改配置。

## 15.1 完整结构

```python
"""BW10 image/video cards; raw AIS params remain unchanged."""
from megflow_compile import Template
from megflow_compile.optimize import optimize, flatten_dag_with_merge_node
from pplcore_template import (
    AlertGraph, Attribute, Detector, DetectorTracker, DetectorTrackerAttribute,
    KeyPointDetector, CropKeypointAttributeStd, add_glider_server,
    init_related_nodes, insert_mem_pool, insert_skip_node_v2,
)
from pplcore_template.nodes.detector import DetectorStd
from pplcore_template.graphs import make_main_graph
from pplcore_template.utils import get_mpp_preprocess_device
```

这些导入不是装饰：

- `Detector`/`Attribute`/`KeyPointDetector`：节点构建器。
- `DetectorTracker`/`DetectorTrackerAttribute`：把检测、跟踪、属性串起来。
- `CropKeypointAttributeStd`：按关键点裁剪的复合构建器。
- `AlertGraph`：把一个事件接到一个 stem 上，生成 `AlarmV2`。
- `optimize` + 优化器：生成最终图。
- `Template`：把 `WIDTH/HEIGHT/GPU_ID` 等留到启动时渲染。

> **证据（源码已证实）**：`ppls/v3.0.0/building_bw10.graph.py` 的导入与函数结构。

## 15.2 `FireDetector`：替换后处理类型

```python
class FireDetector(DetectorStd):
    def make_inference_params(self):
        params = super().make_inference_params()
        params['model_type'] = 'BuildingBw10FireDetector'
        return params
```

作用：火焰模型原始 `param.json` 的 `model_type` 是 `IndividualDetectorAnchorBase`，但本仓要使用修正过的自定义 Filler。子类在生成参数时把它改成 `BuildingBw10FireDetector`。

关键点：

- **只改生成图参数，不改原始 `param.json`。** 文档明确说“原始 param.json 不改写”。
- 这个字符串必须与 `register!(BuildingBw10FireDetector => FillerRegistry)` 完全一致。
- 如果只改 `param.json` 而不注册 Filler，运行时会 `unexpected key`。

> **证据（源码已证实）**：`src/models/bw10_fire_detector.rs` 末尾 `register!(BuildingBw10FireDetector => FillerRegistry)`；生成 TOML 的 `model_type = "BuildingBw10FireDetector"`。

## 15.3 `tracked()`：图片与视频的分叉

```python
def tracked(det, name, classes, mode):
    if mode == 'image':
        return det
    return DetectorTracker(name=name, detector_node=det, tracker_params=dict(
        max_history_len=25, min_boxes=1, miss_tolerance=25,
        sigma_h=0.3, sigma_iou=0.05, class_names=classes,
        input_width=Template('WIDTH'), input_height=Template('HEIGHT'),
    ))
```

- 图片：直接返回检测器，没有跟踪器。
- 视频：包一层 `DetectorTracker`，参数进入 `pplcore_std::IoUTracker`。
- `Template('WIDTH')/Template('HEIGHT')` 在启动时渲染，用于跟踪器的坐标尺度。

**同一个模型、同一个 stem，图片和视频的图拓扑不同。** 这解释了两套配置与两套 TOML。

## 15.4 `build()`：三张卡的 stem

### 人体/车辆共享检测器

```python
human = Detector(node_type='pplcore-std', name='building_hvc',
                 det_params_path=f'{models_path}/hvc_det',
                 insert_workspace=True, sync_inference=True, parallelism=4)
```

- `node_type='pplcore-std'`：选择 `DetectorStd` 分支，生成 `pplcore_std::SyncInference`。
- `det_params_path` 指向目录（不是 `param.json`），构建器读取目录内 `param.json`。
- `sync_inference=True`：预处理 + 推理融合。
- `parallelism=4`：生成 `cloned = 4`。

**这是共享节点**：后面的人、车、火焰都从 `human` 取结果。

### 车辆：检测 + 跟踪 + 清洗分类

```python
car = tracked(human, 'building_car_track', ['vehicle'], mode)
clean = Attribute(node_type='pplcore-std', name='building_clean',
                  attr_params_path=f'{models_path}/clean',
                  process_class_names=['vehicle'], ...)
car = DetectorTrackerAttribute('building_car_clean', car, clean)
```

`DetectorTrackerAttribute` 把“检测→跟踪→属性”串成一个 stem。属性模型只处理 `vehicle` 类别，输出域是 `clean`。

### 人：检测 + 跟踪 + 关键点 + 皮肤分类

```python
person = tracked(human, 'building_person_track', ['body'], mode)
kps = KeyPointDetector(node_type='pplcore-std', name='building_skeleton',
                       det_params_path=f'{models_path}/skeleton_skin/param.json',
                       process_class_names=['body'], preprocess_op_type='CropResize',
                       pad_mode={'name':'Distortion'}, ...)
person = DetectorTrackerAttribute('building_person_skeleton', person, kps)
```

关键点模型是“属性”的一种：输入是人的框，输出关键点。`pad_mode=Distortion` 表示直接缩放到 384×384，不保持比例。

### 皮肤：自定义节点 + 自定义预处理

```python
skin = Attribute(node_type='std-format-self-defined', name='building_skin',
                 attr_params_path=f'{models_path}/skin',
                 process_class_names=['body'],
                 preprocess_params=dict(
                     class_names=['body'],
                     device=get_mpp_preprocess_device('BW10'),
                     width=128, height=128, pixel_format='BGR',
                     op_type='CropSkeletonPartByKps'),
                 inference_entrypoint='CropSkeletonAttrInference',
                 inference_entrypoint_params=dict(
                     attr_domain_name='skin',
                     attr_exclude_names=['skin.uncovered'],
                     attr_exclude_scores=[0.9],
                     skeleton_point_thr=0.5))
skin = CropKeypointAttributeStd('building_skin_parts', person, skin, cap=4)
```

这里有三个自定义点：

1. `node_type='std-format-self-defined'`：走自定义 Attribute 分支。
2. `op_type='CropSkeletonPartByKps'`：使用本仓 `src/image_ops/crop_skeleton_part.rs` 注册的裁剪算子。
3. `inference_entrypoint='CropSkeletonAttrInference'`：使用本仓 `src/nodes/crop_skeleton_attr_inference.rs` 注册的节点。

`get_mpp_preprocess_device('BW10')` 把设备字符串映射到 MPP 预处理后端（BW10 属于 `MC_MPP_DEVICES`，预处理/内存为 `cma_uncached`，模型设备保持 `BW10`）。

> **证据（源码已证实 + 文档）**：`pplcore-template/pplcore_template/utils.py` 的设备映射；生成 TOML 中 `device = "cma_uncached"`、`model_params.device = "BW10"`。

### 火焰：独立检测与短时跟踪

```python
fire = FireDetector(name='building_fire', det_params_path=f'{models_path}/fire',
                    insert_workspace=True, sync_inference=True, parallelism=2)
if mode == 'video':
    fire = DetectorTracker('building_fire_track', fire, dict(
        max_history_len=1, min_boxes=1, miss_tolerance=1,
        sigma_h=0.0, sigma_iou=0.05, class_names=['fire'],
        input_width=Template('WIDTH'), input_height=Template('HEIGHT')))
```

当前源码不再构造 `DetectorTrackerAttribute('building_body_fire', human, fire)`。
纯火焰卡不依赖人体或骨骼点祖先，不能因为其他卡共享 hvc 就让 FIRE 依赖人体结果。
检查脚本应同时验证图祖先与报警过滤器中没有人员抑制；图片没有这层视频跟踪。

### 组装三张卡

```python
stems = {'uncovered_skin': skin, 'uncleaned_car': car, 'fire': fire}
graphs = {name: AlertGraph(node_type='pplcore-rs-v2', name=name,
                           stem_graph=stem,
                           event_params_path=f'{configs_path}/{mode}/{name}.json',
                           insert_workspace=True) for name, stem in stems.items()}
```

每个事件一个 `AlertGraph`，生成一个 `AlarmV2` 节点，`event_config_path` 指向对应 JSON。

## 15.5 优化器：从业务图到运行图

```python
return optimize(make_main_graph(graphs, main_graph_name=mode), optimizers=[
    {'func': flatten_dag_with_merge_node},
    {'func': init_related_nodes},
    {'func': insert_skip_node_v2, 'params': {
        'config_path': f'{configs_path}/{mode}/demux',
        'server_exporter': 'ToAlgoResultV2', 'add_encoder': True, 'driver_type': ''}},
    {'func': insert_mem_pool, 'params': {'device': 'cma_uncached', 'force': True}},
])
```

- `make_main_graph`：把三个事件图合并为一个主图。
- `flatten_dag_with_merge_node`：展平 DAG，插入合并节点。
- `init_related_nodes`：把 `alert_kind` 反向传播到 `related_nodes`。
- `insert_skip_node_v2`：插入 `SkipNodeV2` 分流，配置目录 `configs/.../demux`。
- `insert_mem_pool`：共享内存池，设备 `cma_uncached`。

**优化器会重写图。** 生成 TOML 中的 `skip_0`、`skip_exporter`、`ordered merge` 不是你手写的，而是优化器插入的。

## 15.6 `main()`：服务端图与 Glider

```python
def main(graph_type='server', configs_path='configs/v3.0.0/bw10',
         models_path='models/bw10', device='bw10'):
    if graph_type != 'server' or device != 'bw10':
        raise ValueError('This entry builds BW10 server image/video graphs')
    graphs = {f'building_{mode}_all': build(mode, configs_path, models_path)
              for mode in ['image', 'video']}
    return optimize(graphs, [{'func': add_glider_server, 'params': {
        'single_ppl_name': 'building_video_all',
        'video_option': dict(dev_id=Template('GPU_ID'), width=Template('WIDTH'),
                             height=Template('HEIGHT'), keydecode=Template('KEY_FRAME_ONLY'),
                             interval=Template('DECODE_INTERVAL'), block=True),
        'image_option': {'batch_size': 1}, 'need_converter': True,
    }}])
```

- 只接受 `server` + `bw10`；MC40 用另一个生成器。
- 同时生成 `building_image_all` 与 `building_video_all`。
- `add_glider_server` 在两层图外面再包一个 `Glider` 图，插入 `GliderServer` source。
- `single_ppl_name='building_video_all'` 与 `PPLNAME_VIDEO` 对齐；图片走 `PPLNAME_IMAGE`。
- `video_option` 的 `dev_id/width/height/keydecode/interval` 是模板变量，启动时由 `app/server.py` 填充。

## 15.7 修改生成器的预测练习

| 改动 | 生成 TOML 预期变化 | 还要改什么 |
| --- | --- | --- |
| `parallelism=4 → 1` | `cloned = 1` | 重新生成；当前工作区已有此未提交修改 |
| 新增一个 `Detector` | 新增 `[[nodes]]` 与 `SyncInference` | 模型目录、config、AlertGraph |
| 把 `Detector` 换成 `BindingDetectorStd` | 生成 `bind_relations` | `param.json`、下游类别 |
| 改 `AlertGraph` 的 `event_params_path` | `event_config_path` 变化 | 对应 JSON 必须存在 |
| 改 `device='bw10'→'mc40'` | `main` 直接报错 | 用 MC40 生成器 |

**不要直接改生成 TOML 来“试试看”。** 先改生成器，再 `make graph-bw10`，再 diff。

> **证据（源码已证实）**：当前工作区 `building_bw10.graph.py` 的 `parallelism` 已从 HEAD 的 4 改为 1，生成 TOML 的 `cloned` 同步为 1；这是未提交修改，本书未改动它。

## 本章检查清单

- [ ] 能说出 `FireDetector` 为什么要覆盖 `model_type`。
- [ ] 能解释 `tracked()` 在图片/视频下的不同返回。
- [ ] 能列出皮肤链的四层自定义点。
- [ ] 能说出每个优化器的作用。
- [ ] 能预测 `parallelism` 改动对生成 TOML 的影响。

## 练习

1. **概念题**：为什么火焰模型不直接改 `param.json` 的 `model_type`？
2. **源码追踪题**：在生成 TOML 中找到 `building_skin_attr_sync_inf`，列出它的 `ty`、`cloned`、`image_process.op_type`、`inference` 相关参数。
3. **实操题**：把 `tracked()` 的 `miss_tolerance` 从 25 改成 10，预测并（在副本上）生成 TOML 验证。
4. **故障诊断题**：新增 `Detector` 后生成图失败，报 `model path not found`，列出从 `models_path` 到 `param.json` 的检查链。

## 与下一章的关系

生成器输出 TOML。下一章不写生成器，专门练习读生成 TOML：节点、连接、共享、模板变量与 Glider。
