# 第 20 章 param.json：推理节点的完整契约

> **本章解决什么问题**：`param.json` 不只是“模型路径旁边的配置文件”。它同时声明模型类型、框架、设备、预处理、输入布局、输出映射、anchor、归一化、类别、阈值和后处理。读错一个字段，就会“模型能加载但结果不对”。

> **前置知识**：第 6、7、15、19 章。  
> **完成后你能**：逐字段解释 `param.json`，并判断生成 TOML 是否忠实传递了契约。

## 20.1 顶层字段

以 BW10 人体检测为例：

```json
{
  "model_type": "DetectorAnchorBase",
  "model_framework": "mxr",
  "device": "BW10",
  "preprocess": {...},
  "inputs": [...],
  "anchor_file_infos": [...],
  "anchor_numbers": [...],
  "outputs": [...],
  "postprocesses": [...]
}
```

| 字段 | 含义 | 谁消费 |
| --- | --- | --- |
| `model_type` | Filler/后处理类型 | `FillerRegistry::get` |
| `model_framework` | 推理框架（`mxr`/`mge`/`neu`/`om`...） | MPP/ModelSession |
| `device` | 目标设备 | 图生成器/MPP |
| `preprocess` | 颜色、分辨率、归一化 | 图生成器生成 `image_process` |
| `inputs` | Tensor 形状、dtype、batch、布局 | ModelSession |
| `anchor_file_infos` | anchor 文件与特征层 | Filler |
| `anchor_numbers` | anchor 总数 | 校验/推理 |
| `outputs` | 输出张量、映射、类别、归一化 | Filler |
| `postprocesses` | 类别阈值、NMS | Filler/图生成器 |

## 20.2 输入契约

```json
"inputs": [{
  "tensor_name": "data",
  "tensor_shape": [8, 3, 768, 1280],
  "batch_size": 8,
  "image_format": "NCHW"
}]
```

- `tensor_shape`：NCHW 的实际形状。
- `batch_size`：模型容量。
- `image_format`：输入布局。
- `tensor_dtype`：可能为 `null`，需要结合模型/框架判断。

对比 MC40：

```json
"inputs": [{
  "tensor_shape": [1, 1152, 1280, 1],
  "batch_size": 1,
  "image_format": "NHWC",
  "tensor_dtype": "UINT8"
}]
```

`1152 = 768 × 1.5`，这是 NV12 打包后的高度，不是“1152 个可见像素行”。**看到这种形状，先想到 NV12，而不是普通 RGB 图像。**

> **证据（源码已证实）**：`models/bw10/hvc_det/param.json`、`models/mc40/hvc_det/param.json`；`docs/bw10-development.md` 记录 BW10 皮肤/骨骼为 NCHW，MC40 为 NV12/NHWC。

## 20.3 预处理契约

```json
"preprocess": {
  "color_space": "BGR",
  "resolution": {"recommend": {"width": 1280, "height": 768}},
  "norm": {"mean": [0, 0, 0], "std": [1, 1, 1]},
  "op_type": null,
  "op_params": null
}
```

- `color_space`：模型期望的颜色顺序。
- `resolution.recommend`：推荐输入尺寸。
- `norm`：归一化；`mean/std` 的长度可能为 1（按通道复用）或 3。
- `op_type`：可选，覆盖默认裁剪方式。

生成器会把这些展开成节点参数：

```toml
[nodes.params.image_process]
width = 1280
height = 768
pixel_format = "BGR"
op_type = "CropResize"
```

**`param.json` 的 `preprocess` 与生成 TOML 的 `image_process` 要对照看。** 前者是模型声明，后者是运行时实际参数。

## 20.4 输出与映射

```json
"outputs": [{
  "tensor_name": "convert_net_out",
  "output_format": "NCHW",
  "output_mapping_table": [
    {"name": "body_score", "offset": 0},
    {"name": "cycle_score", "offset": 1},
    {"name": "vehicle_score", "offset": 2},
    {"name": "object_x1_offset", "offset": 3},
    {"name": "object_y1_offset", "offset": 4},
    {"name": "object_x2_offset", "offset": 5},
    {"name": "object_y2_offset", "offset": 6}
  ],
  "class_names_enum": ["body", "cycle", "vehicle"],
  "anchor_config": {"anchor_filename": "...", "anchor_kind_index": 0},
  "score_norm": "SIGMOID",
  "offset_reverse": true,
  "offset_norm": "RELU",
  "offset_multiplier": 1.0
}]
```

逐项：

- `tensor_name`：模型输出名，必须与二进制一致。
- `output_format`：`NCHW`/`NHWC`/`NCM`/`NC`。
- `output_mapping_table`：每个通道的名字与偏移。
- `class_names_enum`：类别顺序。
- `anchor_config`：该输出对应哪个 anchor 文件。
- `score_norm`：分数归一化方式。
- `offset_reverse`/`offset_norm`/`offset_multiplier`：框偏移还原。
- `filter_mode`：是否在 Filler 内部过滤。

**类别顺序、映射偏移、anchor 顺序必须与训练/转换一致。** 仅看类别名不够。

## 20.5 分类与关键点的输出

分类模型：

```json
{
  "tensor_name": "convert_net_out",
  "output_format": "NC",
  "domain_name": "skin",
  "domain_type": "classes",
  "score_norm": "SOFTMAX",
  "output_mapping_table": [
    {"name": "skin.covered", "offset": 0},
    {"name": "skin.uncovered", "offset": 1}
  ]
}
```

- `domain_name`：写入 `ItemResult.classified_results["skin"]` 的键。
- `domain_type`：`classes`。
- `score_norm`：softmax 已在 Filler 内完成。

关键点模型：

```json
{
  "tensor_name": "preds_out",
  "output_format": "NCHW",
  "score_norm": "CLIP",
  "output_mapping_table": [
    {"name": "chin", "offset": 0},
    {"name": "head_top", "offset": 1},
    ...
  ]
}
```

30 个点的名字与偏移必须与模型输出顺序一致。**关键点不是框，不能直接当检测结果。**

## 20.6 后处理阈值

```json
"postprocesses": [
  {"class_name": "body", "nms_iou_threshold": {"number": 0.3}, "score_threshold": {"number": 0.3}},
  {"class_name": "vehicle", "nms_iou_threshold": {"number": 0.3}, "score_threshold": {"number": 0.3}}
]
```

这是**模型后处理**的阈值，不是报警阈值。它控制候选是否进入 `ItemResult`。报警阈值在 `configs/**/*.json` 与布控规则里。

## 20.7 两个 registry：`model_type` 到底查哪个

```text
node_type = "pplcore-std" / Attribute / BindingDetectorStd
  → pplcore_std::SyncInference
  → FillerRegistry::get(model_type)

node_type = "pplcore-rs-old" / PostFilter
  → InferenceV2
  → pplcore-rs ModelItem registry
```

同一个 `model_type` 字符串，在两个 registry 里可能解析到不同实现，或只存在于其中一个。

- `Filler` 只在 pplcore-std 中。
- pplcore-rs 的是 `ModelProcessTrait`/`register_model_v2!`。
- 本仓火焰模型走 `SyncInference` + `FillerRegistry`。

**不要只凭 `model_type` 猜实现。** 看生成 TOML 的节点 `ty`。

> **证据（源码已证实）**：`pplcore-rs-std / src/models/mod.rs :: Filler` 与 `register!`；`pplcore-rs / src/models_v2/mod.rs :: ModelProcessTrait` 与 `register_model_v2!`；生成 TOML 中火焰节点 `ty="pplcore_std::SyncInference"`、`model_type="BuildingBw10FireDetector"`。

## 20.8 参数展开：`param_json_to_args`

`pplcore-std` 的 `param_json_to_args` 会：

- 读取 `model_path/param.json`；
- 自动生成 `image_process`；
- 把文件/anchor 路径变成绝对路径；
- 计算 `batch_size = max(inputs[].batch_size, files[].batch_size)`；
- 设置 `timeout` 默认 1000ms；
- 根据 `sync=true/false` 包装成 `params.model_params` 或顶层 `params`。

因此，**生成 TOML 里的参数不一定与 `param.json` 逐字相同**：它经过了展开、补全、绝对路径化。

## 20.9 读 `param.json` 的检查清单

```text
[ ] model_type 与注册名一致
[ ] model_framework/device 与平台一致
[ ] inputs 的 shape/dtype/layout/batch 与模型一致
[ ] preprocess 的颜色/尺寸/归一化与训练一致
[ ] anchors 文件存在、哈希匹配、层数与输出对应
[ ] outputs 的 tensor_name/format/mapping 与二进制一致
[ ] class_names_enum 顺序与训练一致
[ ] score_norm/offset_norm/offset_reverse 正确
[ ] postprocesses 的阈值/NMS 合理
[ ] 生成 TOML 保留了上述关键字段
```

## 本章检查清单

- [ ] 能解释 `param.json` 每个顶层字段。
- [ ] 能对比 BW10 NCHW 与 MC40 NV12/NHWC 的输入契约。
- [ ] 能说出 `domain_name`/`domain_type` 的作用。
- [ ] 能区分两个 `model_type` registry。
- [ ] 知道生成 TOML 是展开后的实际参数。

## 练习

1. **概念题**：为什么 `tensor_shape=[1,1152,1280,1]` 不是“1152 行可见像素”？
2. **源码追踪题**：为 `models/bw10/fire/param.json` 列出 15 个输出的三类分支（score/box/centerness）。
3. **实操题**：写一个脚本校验 `param.json` 中声明的文件 MD5（本书 `examples/model_audit` 提供参考实现）。
4. **故障诊断题**：模型加载成功但检测框全错，列出 `param.json` 中至少六个可疑字段。

## 与下一章的关系

模型契约读完，下一章回答“这个模型从哪来、能不能换、换了要验证什么”。
