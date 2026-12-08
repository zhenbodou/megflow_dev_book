# 第 22 章 检测后处理契约：anchor、分离输出与 NMS

> **本章解决什么问题**：检测模型输出的是张量，不是框。把张量变成框需要 anchor、偏移还原、分数归一化、类别选择、NMS、坐标投影。任何一步与模型原始契约不一致，都会得到“有框但全错”或“分数阈值提前删掉正例”。

> **前置知识**：第 6、20、21 章。  
> **完成后你能**：判断一个检测模型是合并输出还是分离输出，追踪它实际使用的 Filler，并解释阈值作用在哪个数值域。

## 22.1 两种输出组织

### 合并输出（score + box 同一张量）

BW10 人体检测 `hvc_det`：

```text
convert_net_out[0..4] 每个特征层：
  offset 0: body_score
  offset 1: cycle_score
  offset 2: vehicle_score
  offset 3..6: x1/y1/x2/y2 offset
```

这是 `DetectorAnchorBase` 的典型契约：每个 anchor 行同时有分类分数和框偏移。

### 分离输出（score/box/centerness 分开）

BW10 火焰 `fire`：

```text
convert_net_out      ~ _4   : fire_logits   (5 层，SIGMOID)
convert_net_out_5    ~ _9   : box offsets   (5 层，score_norm=null)
convert_net_out_10   ~ _14  : centerness    (5 层，SIGMOID)
```

这是 `IndividualDetectorAnchorBase` 的典型契约：分数、框、centerness 是三组张量。

**不能把分离输出当合并输出处理。** 需要不同的 Filler。

## 22.2 本仓的火焰 Filler

原始 `param.json` 的 `model_type` 是 `IndividualDetectorAnchorBase`。本仓在生成图时改成 `BuildingBw10FireDetector`，实现位于 `src/models/bw10_fire_detector.rs`。

它做：

1. 读取 `output_infos`，按第一个映射名分类：
   - `centerness`/`objectness` 跳过；
   - `*_offset` → 框张量；
   - 其他 → 分数张量。
2. 按顺序 zip 分数与框张量，保证特征层对应。
3. 用框张量的 anchor 元数据取 `anchor.offset_*`。
4. 用**分数张量**的 `score_norm` 把阈值/分数转到正确数值域。
5. 解码框、投影回原图、边界限制、NMS。
6. 写入 `FrameResult.items`。

> **证据（源码已证实）**：`src/models/bw10_fire_detector.rs :: fill_frame()`；生成 TOML 中 `model_type = "BuildingBw10FireDetector"`。

### 一个关键修复

`fill_frame` 的过滤阈值：

```rust
let thres = match self.params.score_thresh.get(name) {
    Some(thr) => match score_info.score_norm {
        Some(ScoreNorm::Sigmoid) => rev_sigmoid(*thr),
        ...
    },
    None => ...
};
```

它使用 **`score_info.score_norm`（分数分支）**，不是 `anchor.score_norm`（框分支）。文档说明这是对参考实现的修正：

- 框分支 `score_norm=null` 时，配置 0.3 会被当作 logit 直接比较，等价概率约 0.574。
- 分数分支 `SIGMOID` 时，0.3 会被反 sigmoid 成 logit，才是真正的概率 0.3。

**阈值必须与输出分支的归一化匹配。** 这是“分离输出”最容易错的地方。

> **证据（文档记录）**：`docs/bw10-development.md` 明确说“将前置分数阈值的归一化来源修正为 score 分支”；技能参考 `model-outputs-thresholds-and-video-sizing.md` 记录了同类问题的版本边界。

## 22.3 参考案例：标语检测的阈值域问题（版本边界）

技能参考记录了一个 BW10 标语检测案例：

- 模型 `IndividualDetectorAnchorBase`，三组五层输出。
- 框分支 `score_norm=null`，分数分支 `SIGMOID`。
- 当时消费的 `pplcore-std 0.6.65` 实现从框张量取 `anchor.score_norm`，导致配置 0.3 被当作 logit 比较，等价概率约 0.574。
- 报警阈值 0.96 仍能过滤保留下来的框，但降低报警阈值无法恢复前面已删除的候选。

**这是版本相关的已发现问题**，不应假定后续版本仍未修复。教学价值：

1. 前置阈值与报警阈值是两层。
2. 阈值比较的数值域必须来自分数分支。
3. 只改生成 TOML 不能修复 Filler 逻辑。
4. 修复要确认实际消费的 crate 版本。

## 22.4 anchor：数量、顺序、坐标

`param.json`：

```json
"anchor_file_infos": [{
  "name": "anchors",
  "files": [
    {"filepath": "adsm_output/anchors/anchor_P3.txt", "width": 160, "height": 96, "kind": 1},
    ...
  ]
}]
```

- 每个特征层一个 anchor 文件。
- `width/height` 是该层特征图尺寸。
- `kind` 区分 anchor 类型。
- `anchor_numbers` 给出总 anchor 数（BW10 hvc 为 20460）。

**anchor 数量 = 各层 H×W×每格 anchor 数。** 数量不对，框会错位或越界。

## 22.5 分数归一化与框偏移

- `score_norm`：`SIGMOID`/`SOFTMAX`/`CLIP`/`null`。
- `offset_norm`：`RELU`/`SMART_RELU`/`null`。
- `offset_reverse`：是否取负。
- `offset_multiplier`：缩放。

`fill_frame` 的框还原：

```text
offset_values = row[rect_offset..] * multiplier
if RELU: relu(...)
if SMART_RELU: minus_relu(x1,y1), relu(x2,y2)
if offset_reverse: x1,y1 = -x1,-y1
rect = offset + anchor
```

任何一项错，框会整体偏移/翻转/缩放。

## 22.6 NMS 与类别

```json
"postprocesses": [
  {"class_name": "body", "nms_iou_threshold": 0.3, "score_threshold": 0.3},
  {"class_name": "vehicle", "nms_iou_threshold": 0.3, "score_threshold": 0.3}
]
```

NMS 通常按类别分别做。`cpu_nms(rects, class_names, nms_thresh)` 保留每类高分框，抑制 IoU 过高的同类框。

**跨类别 NMS** 可能把人和车互相抑制；是否跨类取决于实现与 `nms_thresh` 结构。

## 22.7 批处理与切片

`fill()` 处理 `OutputList` 与 `datas`：

```text
for (datas, frame) in datas:
  for data in datas:
    for (k, v, _size) in output_list:
      results_view[k] = v.slice_axis(Axis(0), offset+datas_size .. +1)
    fill_frame(...)
```

要点：

- 输出张量按 batch 切片，每个 item 一个切片。
- `offset`/`datas_size` 必须与真实 batch 对齐。
- padding 槽不能当真实样本。
- NCHW 输出可能被转成 NHWC 再处理；这个转换是 `O(N*C*H*W)` 拷贝（第 62 章）。

## 22.8 检测后处理检查清单

```text
[ ] model_type 对应正确的 Filler
[ ] 合并/分离输出分类正确
[ ] 分数与框张量按特征层顺序配对
[ ] 阈值使用分数分支的 score_norm
[ ] anchor 文件、层数、数量匹配
[ ] offset_norm/reverse/multiplier 匹配
[ ] NMS 阈值与类别策略匹配
[ ] 坐标投影回原图
[ ] batch 切片与真实样本对齐
[ ] 生成 TOML 保留 model_type/outputs/anchors
```

## 本章检查清单

- [ ] 能区分合并输出与分离输出。
- [ ] 能解释 `BuildingBw10FireDetector` 为什么存在。
- [ ] 能说出阈值应使用哪个分支的 `score_norm`。
- [ ] 能解释 anchor 数量与特征层关系。
- [ ] 能列出 NMS 与坐标还原的检查项。

## 练习

1. **概念题**：为什么框分支没有 `score_norm` 时，不能直接拿它比较概率阈值？
2. **源码追踪题**：在 `bw10_fire_detector.rs` 中找到 `score_info.score_norm` 与 `anchor.offset_norm` 的使用位置。
3. **实操题**：统计 `fire/param.json` 的 15 个输出分别属于 score/box/centerness。
4. **故障诊断题**：检测框整体偏移 100 像素，优先检查哪四个字段？

## 与下一章的关系

检测之后是分类、关键点、PF 与属性。下一章讲这些输出如何挂到 `ItemResult` 上，以及域键如何成为模型与过滤器的接缝。
