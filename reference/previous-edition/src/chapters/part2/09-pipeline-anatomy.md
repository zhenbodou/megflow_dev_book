# 第 9 章 图片与视频流水线的解剖

> **本章解决什么问题**：同样是“检测 + 报警”，图片和视频的节点、状态、过滤链并不相同。本章把一条流水线拆成可命名的阶段，并指出每个阶段在本仓的真实节点。

> **前置知识**：第 6—8 章。  
> **完成后你能**：拿到任意一张卡片，列出它的输入、预处理、模型、跟踪、过滤、输出，并判断它是图片还是视频语义。

![视频与图片流水线](../../assets/diagrams/pipeline.svg)

## 9.1 八个阶段

```text
输入 → 解码 → 图前处理 → 推理/后处理 → 跟踪 → 过滤/报警 → 编码/合并 → 输出
```

### 输入

- 图片：`AnalyzeImage`，单张图。
- 视频：`CreateStream` + `SendAnalyzeStreamFrame`，连续帧。
- 文件：pplinf 用本地/S3 的 `.jpg`、`.mp4`、`.ts`、`.264`。

### 解码

- 图片：JPEG/PNG/BMP 解码。
- 视频：H.264/H.265 解复用 + 解码，输出 YUV/RGB 帧。
- 后端：AVRS（`AVRS_BACKEND=mavc`），设备可能不同。

### 图前处理

`pplcore_std::MainGraphPreprocess`：

- 把帧转到设备内存；
- 颜色转换到配置的 `pixel_format`；
- 生成整帧 `IMAGE` item，供后续裁剪。

### 推理/后处理

- `SyncInference`：预处理 + 推理 + Filler 一体。
- `AsyncInference`：消费已裁剪的图像。
- Filler 把原始张量变成 `ItemResult`（检测框、分类属性、关键点等）。

### 跟踪

视频独有：

- `pplcore_std::IoUTracker` 或 `pplcore_rs` 跟踪器；
- 分配 `track_id`、维护 `TrackState`；
- 过滤链里的 `with_track`、时长、冷却依赖它。

图片没有跟踪，`wo_track=True`；同一卡片的图片配置会移除时序过滤器。

### 过滤/报警

`AlarmV2` 每个事件一个节点，运行配置里的过滤链：

```text
rect_size → mask → threshold → ROI → duration → cooldown → 自定义
```

### 编码/合并

- `OrderedMergeV2`：并行分支重排。
- `ToAlgoResultV2`：序列化成对外协议。
- `pplcore_std::Encode`：编码报警图（可选）。

### 输出

- Glider 返回 `AlgoCabinResult`；
- 嵌入式输出给 MMCV/SDK；
- pplinf 保存结果 JSON/可视化。

## 9.2 图片与视频的真实差异

以皮肤卡为例：

| 维度 | 图片 `image/uncovered_skin.json` | 视频 `video/uncovered_skin.json` |
| --- | --- | --- |
| 跟踪 | 无 | `DetectorTracker` + `IoUTracker` |
| fps | 2 | 2 |
| 过滤链 | size → mask → multicrop → roi | size → mask → multicrop → roi → window_duration → cooldown |
| 时序 | 不适用 | `window_duration_filter`、`cooldown_filter` |
| 布控 | 无 duration/cooldown | 有 duration/cooldown |
| 语义 | 单帧是否存在裸露皮肤 | 持续一段时间才报，报警后有冷却 |

> **证据（源码已证实）**：对比 `configs/v3.0.0/bw10/{image,video}/uncovered_skin.json`；`ppls/v3.0.0/building_bw10.graph.py :: tracked()` 在 `mode == 'image'` 时直接返回检测器，不建跟踪器。

### 车辆卡的特殊性

车辆未清洗的视频语义不是“单帧 clean.no”：

```text
入口线 → 出口线 → 期间累计有效喷淋时间 → 离开时不足下限才报警
```

图片语义只能是“当前帧 clean.no”，**单张图不能证明历史未清洗**。文档明确写了这一点。

> **证据（文档记录）**：`docs/bw10-development.md` 的卡片表与“车辆视频沿用入口/出口双线通行算法”段落。

### 火焰卡：纯火焰与人员抑制是两种不同业务

当前工地仓使用纯火焰 `FIRE`，仅筛选 category=fire。图中直接连接火焰检测器，
不以人体检测为上下文，人员出现不应成为禁止报警条件。视频附带短时跟踪及通用时序过滤。
证据：`ppls/v3.0.0/building_bw10.graph.py :: build`、`configs/v3.0.0/bw10/{image,video}/fire.json`。

明厨亮灶参考仓的 `[megflow-mclz]flame_wo_human_filter` 则在候选中有人时清空列表。
它是另一种业务规则，第 11 章教学模拟用它练习过滤顺序，不能据此解释当前 FIRE。

## 9.3 图生成器如何表达这些阶段

`building_bw10.graph.py` 的 `build(mode, ...)`：

```python
human = Detector(...)                    # 检测 body/vehicle
car = tracked(human, ...)                # 视频才加跟踪
clean = Attribute(...)                   # 车辆清洗分类
car = DetectorTrackerAttribute(...)      # 检测→跟踪→属性
person = tracked(human, ...)             # 人跟踪
kps = KeyPointDetector(...)              # 关键点
person = DetectorTrackerAttribute(...)   # 人→关键点
skin = Attribute(...)                    # 皮肤分类
skin = CropKeypointAttributeStd(...)     # 关键点局部裁剪
fire = FireDetector(...)                 # 火焰检测
fire = tracked(fire, ...)                # 视频跟踪
fire = DetectorTrackerAttribute(human, fire)  # body→fire 绑定
stems = {...}                            # 三张卡的 stem
graphs = {AlertGraph(...)}               # 每个事件一个报警图
```

**同一检测器可以被多个事件共享**（`human` 同时供皮肤、车辆、火焰使用）。共享关系体现在生成 TOML 的 `related_nodes` 与连接上。

> **证据（源码已证实）**：`ppls/v3.0.0/building_bw10.graph.py`；生成 TOML `building_all.toml` 中 `building_hvc_det_sync_inf` 被多个 `related_nodes` 引用。

## 9.4 一条帧的生命周期

以视频为例：

```text
frame 100
  ├─ hvc_det：body×2, vehicle×1
  ├─ tracker：body→track 7/8, vehicle→track 9
  ├─ skeleton：body 7/8 的关键点
  ├─ skin：4 个局部 ×2 人 → skin.uncovered 分数
  ├─ clean：vehicle 9 → clean.no/yes
  ├─ fire：fire 检测 + 与 body 绑定
  ├─ AlarmV2(skin)：过滤 → 可能报警
  ├─ AlarmV2(car)：过滤 → 可能报警
  ├─ AlarmV2(fire)：过滤 → 可能报警
  └─ merge → encode → output
```

同一帧可能同时触发多个事件；也可能一个都不触发。**每个 AlarmV2 有自己的过滤链和 fps。**

## 9.5 失败时先看哪一段

| 现象 | 先看 |
| --- | --- |
| 服务起不来 | 图构建、模型加载、动态库 |
| 推理不动 | 输入源、解码、流配置 |
| 有帧但无检测 | 预处理、模型输入、阈值 |
| 有检测但无属性 | 裁剪、属性模型、domain 键 |
| 有属性但无报警 | 过滤链、ROI、时长、冷却、事件/目标匹配 |
| 有报警但无图 | `Encode`、输出路径、编码目标 |
| 有图但黑/错色 | dump/编码的格式、stride、颜色 |

## 本章检查清单

- [ ] 能背出八个阶段，并说出每段在本仓的节点。
- [ ] 能列出图片与视频过滤链的差异。
- [ ] 能解释车辆卡为什么单图不能证明“未清洗”。
- [ ] 能区分当前纯火焰 FIRE 与参考仓的人员抑制规则。
- [ ] 能从现象定位到阶段，而不是直接改阈值。

## 练习

1. **概念题**：为什么图片流水线不需要 `window_duration_filter`？
2. **源码追踪题**：在 `building_bw10.graph.py` 中找到 `tracked()`，说明它如何根据 `mode` 决定是否建跟踪器。
3. **实操题**：为三张 BW10 卡各画一张阶段图，标出共享节点。
4. **故障诊断题**：视频有检测但从未报警，列出从跟踪到输出的五层检查。

## 与下一章的关系

阶段图是业务视角；下一章进入 MegFlow 的执行视角：图、节点、消息、通道与并发。
