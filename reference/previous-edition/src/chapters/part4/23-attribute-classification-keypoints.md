# 第 23 章 分类、PF、关键点与属性链路

> **本章解决什么问题**：检测给出“在哪里”，属性给出“是什么状态”。属性模型的输出挂在哪个字段、用哪个域键、如何被下游过滤器读取，是算法仓里最容易“静默失败”的地方。

> **前置知识**：第 7、20、22 章。  
> **完成后你能**：追踪一条属性链从模型输出到过滤器读取，判断域键/类别是否对齐。

## 23.1 属性的三种输出

### 分类（classification）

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

写入：

```rust
item.classified_results["skin"] = Classify {
    scores: [...],
    class_names: ["skin.covered", "skin.uncovered"],
    pred_index: ...,
}
```

读取：

```rust
item.classified_results.get("skin")
```

### 回归/PF（regression）

```json
{
  "tensor_name": "...",
  "domain_name": "pf",
  "domain_type": "regression"
}
```

写入：

```rust
item.regressed_results["pf"] = Regression { scores: [...] }
```

读取：

```rust
item.regressed_results.get("pf")
```

PF 常用于人脸质量、清晰度、可见度。它不是分类概率，可能是任意实数。

### 关键点（keypoints）

```json
{
  "tensor_name": "preds_out",
  "output_format": "NCHW",
  "score_norm": "CLIP",
  "output_mapping_table": [{"name": "chin", "offset": 0}, ...]
}
```

写入：

```rust
item.keypoints = Some(Keypoints { ... });
```

关键点是坐标与置信度，不是类别。

## 23.2 域键是模型与过滤器的接缝

```text
param.json: domain_name = "skin"
        │
        ▼
ItemResult.classified_results["skin"]
        │
        ▼
过滤器: attr_domain_name = "skin" / class_name = "skin.uncovered"
```

**两边的字符串必须一致。** 不一致的后果：

- 过滤器读不到属性；
- 默认走“无结果”分支；
- 候选被静默丢弃，日志可能只有 debug。

> **证据（源码已证实）**：`models/bw10/skin/param.json` 的 `domain_name="skin"`；`configs/.../uncovered_skin.json` 的 `multicrop_threshold_filter.params.attr_domain_name="skin"`、`class_name="skin.uncovered"`。

## 23.3 皮肤链：从人体到局部属性

```text
1. hvc_det 检测 body
2. IoUTracker 分配 track_id
3. skeleton_skin 输出 30 个关键点
4. CropSkeletonPartByKps 按四肢裁剪 4 个局部
5. skin 分类每个局部 → skin.covered/skin.uncovered
6. CropSkeletonAttrInference 汇总为 metas["multi_crop_part_result"]
7. multicrop_threshold_filter 取最高分比较阈值
8. ROI/时长/冷却
9. 输出 PERSON 报警
```

第 6 步的 `multi_crop_part_result` 结构：

```json
[
  {"classname": "skin.uncovered", "score": 0.91, "coords": [x0,y0,x1,y1]},
  {"classname": "skin.uncovered", "score": 0.72, "coords": [...]},
  ...
]
```

过滤器取同类别的最大分，写入 `item_metas` 的 `multi_crop_reduced_score`。

> **证据（源码已证实）**：`src/nodes/crop_skeleton_attr_inference.rs` 汇总 `global_result` 并写入 `item.metas["multi_crop_part_result"]`；`src/filters/multicrop_threshold_filter.rs` 读取并 reduce max。

## 23.4 `attr_exclude_names` 与 `attr_exclude_scores`

生成器：

```python
inference_entrypoint_params=dict(
    attr_domain_name='skin',
    attr_exclude_names=['skin.uncovered'],
    attr_exclude_scores=[0.9],
    skeleton_point_thr=0.5)
```

`CropSkeletonAttrInference` 的逻辑：

```text
for item:
  if classified_results[domain] exists:
      if class_name in exclude_names and score >= exclude_score: 不再裁剪
      else: 继续裁剪
  else: 继续裁剪
```

作用：如果上游已经有一个极高的 `skin.uncovered` 分，就不重复做局部裁剪/推理。

**这不是业务报警阈值。** 它是“是否继续裁剪”的门槛。`skeleton_point_thr=0.5` 才是关键点可见性门槛。

## 23.5 车辆清洗链

```text
hvc_det 检测 vehicle
  → IoUTracker
    → clean 分类 → clean.no / clean.yes
      → threshold_filter（UNCLEANED_CAR__VEHICLE / CLEAN__CLEAN.NO|YES）
        → template_relation_filter（入口/出口、累计喷淋时间）
          → cooldown
            → 输出 CAR
```

视频与图片的差异：

- 视频用 `clean.yes` 累计有效喷淋时间；不足 `wash_time_thres` 才报警。
- 图片用 `clean.no` 直接判断当前帧。
- 视频 `MULTI_LINE` 两段线；图片 `POLYGON`。

> **证据（源码已证实）**：`configs/.../{image,video}/uncleaned_car.json`；`sample/.../all.json` 的区域类型；`template_relation_filter.rs` 的 `use_clean_classifier` 与 `SprayCounter`。

## 23.6 关键点模型的输出映射

BW10 骨骼模型：

```text
preds_out, NCHW, CLIP
  offset 0: chin
  offset 1: head_top
  ...
  offset 29: r_wrist
```

30 个点的顺序必须与训练一致。`CropSkeletonPartByKps` 取四对点：

```text
(l_elbow, l_wrist), (r_elbow, r_wrist),
(l_knee, l_ankle), (r_knee, r_ankle)
```

每对点决定一个局部区域。点顺序错，裁剪区域就错，皮肤分类结果自然错。

## 23.7 分类模型的阈值层级

`param.json` 的 `postprocesses`：

```json
{"class_name": "skin.uncovered", "score_threshold": 0.3}
```

这可能是 Filler 内部的候选阈值，不等于报警阈值。报警阈值在：

- `multicrop_threshold_filter.default_thr`（0.5）；
- 布控 `extendParams.threshold.UNCOVERED_SKIN`（0.5）。

**三个 0.3/0.5 不是同一个东西。** 第 24 章展开。

## 23.8 属性链的排查顺序

```text
1. 模型是否执行？看节点日志/结果
2. domain_name 是否与过滤器读取键一致？
3. class_name 是否在 output_mapping_table 中？
4. 分类是否 softmax？分数是否在 [0,1]？
5. 属性是否挂到正确的 item（绑定/裁剪）？
6. 下游过滤器是否读到 classified_results/regressed_results？
7. 是否被 exclude/阈值/ROI 提前丢弃？
```

## 本章检查清单

- [ ] 能说出分类、回归/PF、关键点各自的字段。
- [ ] 能解释域键是模型与过滤器的接缝。
- [ ] 能画出皮肤链的 9 个步骤。
- [ ] 能区分 `attr_exclude_scores` 与业务阈值。
- [ ] 能解释车辆图片/视频的语义差异。

## 练习

1. **概念题**：为什么 `classified_results["skin"]` 读不到时，过滤器可能“静默不报”？
2. **源码追踪题**：在 `crop_skeleton_attr_inference.rs` 中找到 `attr_exclude_names` 的判断逻辑。
3. **实操题**：为 `clean` 模型写一份“模型输出→ItemResult→过滤器”的映射表。
4. **故障诊断题**：皮肤模型有输出但报警为零，列出至少五条属性链断点。

## 与下一章的关系

属性输出有多个阈值层级。下一章把模型、后处理、报警、布控四层阈值放在一张图里。
