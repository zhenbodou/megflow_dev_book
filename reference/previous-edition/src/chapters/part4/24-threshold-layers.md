# 第 24 章 三层阈值：模型、后处理与报警

> **本章解决什么问题**：同一个 0.5，可能是模型前置阈值、后处理阈值、报警过滤器阈值或布控阈值。调错层，要么无效，要么把正例提前删掉。本章把四层阈值放到一张图上，并用本仓三张卡逐一对照。

> **前置知识**：第 20—23 章。  
> **完成后你能**：对一个阈值说出它在哪层、消费什么分数、能否被布控覆盖。

## 24.1 四层阈值

```text
第 1 层：模型输出归一化
  score_norm / softmax / sigmoid
  决定分数的数值域

第 2 层：模型后处理阈值
  param.json 的 postprocesses.score_threshold / nms_iou_threshold
  决定候选是否进入 ItemResult

第 3 层：报警过滤器阈值
  configs/**/*.json 的 threshold_filter / multicrop default_thr / 自定义过滤器
  决定候选是否进入报警

第 4 层：平台布控阈值
  rule.threshold（extendParams.threshold）
  按事件/目标/类别覆盖默认值
```

**层与层之间不能互相替代。** 第 2 层删掉的候选，第 3/4 层再低也救不回来。

## 24.2 皮肤卡：四个不同的数

| 数值 | 层 | 位置 | 作用 |
| --- | --- | --- | --- |
| 0.3 | 模型后处理 | `skin/param.json postprocesses[skin.uncovered]` | 皮肤分类候选阈值 |
| 0.5 | 关键点可见性 | 生成器 `skeleton_point_thr` | 关键点是否足够可见以裁剪 |
| 0.5 | 报警过滤 | `multicrop_threshold_filter.default_thr` | 局部最高分是否通过 |
| 0.5 | 布控 | `extendParams.threshold.UNCOVERED_SKIN` | 覆盖默认报警阈值 |
| 0.9 | 裁剪排除 | `attr_exclude_scores` | 已高置信时不再重复裁剪 |

它们看起来都是“0.x”，但含义完全不同：

- 0.3 是分类模型自身的候选门限。
- 0.5（关键点）是几何可见性，不是皮肤概率。
- 0.5（multicrop）是业务报警门限。
- 0.9 是“避免重复计算”的优化门槛。

**调皮肤报警阈值，应该改 multicrop/布控，而不是 `param.json` 的 0.3。**

> **证据（源码已证实）**：`models/bw10/skin/param.json`；`ppls/v3.0.0/building_bw10.graph.py` 的 `skeleton_point_thr=0.5`、`attr_exclude_scores=[0.9]`；`configs/.../uncovered_skin.json` 的 `default_thr=0.5`；`defaults.json` 的 `UNCOVERED_SKIN: 0.5`。

## 24.3 当前火焰卡：前置分数与报警默认 0.68145

当前 `configs/v3.0.0/bw10/{image,video}/fire.json` 使用 detection 阈值
`FIRE__FIRE__fire=0.68145`，布控兼容短键 `FIRE`。模型原始 param 的后处理阈值与
这个报警默认属于不同消费者，应分别读取并核对最终图，不能用一项覆盖另一项。

仓内 `BuildingBw10FireDetector` 修正了分离 score/box 输出的归一化来源。
报警阈值降低不能恢复前置已经删去的候选；centerness 是否融合以该实现为准。
第 11 章模拟器的 0.86 仅为教学参数，不是当前卡默认。

## 24.4 车辆卡：检测键与分类键

视频报警配置：

```json
"threshold_filter": {
  "threshold_type": "model",
  "default_threshold": {"UNCLEANED_CAR__VEHICLE": 0.3},
  "legacy_keys": {"UNCLEANED_CAR__CAR": "UNCLEANED_CAR__VEHICLE"}
}
```

`template_relation_filter` 内部：

```rust
let spray_threshold = rule.threshold
    .get("UNCLEANED_CAR__CLEAN__CLEAN.YES")
    .copied().unwrap_or(0.5);
let spraying = item.classified_results.get("clean")
    .map(|r| r.class_name() == Some("clean.yes")
         && r.score().unwrap_or(0.0) >= spray_threshold)
    .unwrap_or(false);
```

两层：

- 检测分数 0.3（`UNCLEANED_CAR__VEHICLE`）。
- 清洗分类 0.5（`UNCLEANED_CAR__CLEAN__CLEAN.YES`）。

`wash_time_thres` 又是另一层：它不是分数阈值，而是累计喷淋时间（默认 5 秒），从 `rule.extra_rule[event].wash_time_thres` 读取。

**别把“时间阈值”当“分数阈值”。**

## 24.5 关键点卡：0.2 与 0.0

`models/bw10/skeleton_skin/param.json` 的 `postprocesses` 全部是 0.2；生成 TOML 的关键点节点却出现：

```toml
[nodes.params.model_params]
score_thresh = 0.0
```

为什么？

- `param.json` 的 0.2 是模型声明的关键点阈值。
- 生成器/模板可能传入 `score_thresh=0.0`，让 Filler 保留所有点。
- 下游 `skeleton_point_thr=0.5` 再决定哪些点用于裁剪。

**“模型 param 有 0.2”不等于“运行时用 0.2”。** 必须看生成 TOML 与 Filler 实现。

> **证据（源码已证实）**：`models/bw10/skeleton_skin/param.json`；生成 TOML 的 `score_thresh = 0.0`；`src/nodes/crop_skeleton_attr_inference.rs` 读取 `skeleton_point_thr`。

## 24.6 数值域：logits 与概率

如果模型输出 logits：

```text
logit = 0.3  → sigmoid(0.3) ≈ 0.574
概率 0.3     → logit = log(0.3/0.7) ≈ -0.847
```

把概率阈值直接和 logit 比较，等于把门槛提高/降低了一个非线性量。

规则：

1. 先看 `score_norm`。
2. 若 `SIGMOID`，阈值要反 sigmoid 后再比较 logits。
3. 若 `SOFTMAX`，比较 softmax 后的概率。
4. 若 `null`，确认模型输出是否已经是概率。
5. 分离输出时，用**分数分支**的 `score_norm`，不是框分支。

> **证据（源码已证实）**：`src/models/bw10_fire_detector.rs` 的 `rev_sigmoid(*thr)` 与 `score_info.score_norm`；技能参考记录的标语检测案例。

## 24.7 阈值键的层级

`threshold_filter` 支持三类键：

```text
检测：EVENT__CATEGORY
分类：EVENT__DOMAIN__CLASS
模型：EVENT__DOMAIN__CLASS（threshold_type=model）
```

例子：

```text
FIRE__FIRE__fire
UNCLEANED_CAR__VEHICLE
UNCLEANED_CAR__CLEAN__CLEAN.YES
UNCOVERED_SKIN
```

注意：

- 大小写敏感。
- 点号是类别名的一部分，不能简化。
- 双下划线是分隔符；类别名里可能有下划线，解析时要小心。
- 短键 `UNCOVERED_SKIN` 只在读取它的过滤器里有意义；不能假设它覆盖所有模型键。

## 24.8 阈值优先级

```text
rule.threshold（布控）
  > default_threshold（报警配置）
    > 过滤器内部默认值（如 default_thr/0.68145）
```

但不同过滤器实现可能不同：

- `multicrop_threshold_filter` 只读 `rule.threshold[event]`，否则用 `default_thr`。
- `threshold_filter` 合并 `default_threshold` 与 `rule.threshold`。
- `template_relation_filter` 读 `rule.threshold` 的完整键，否则 0.5。

**不要写一个“通用优先级”就套所有过滤器。** 看具体实现。

## 24.9 调阈值的正确顺序

```text
1. 确认当前层：模型/后处理/报警/布控
2. 确认分数域：logits/概率/回归
3. 确认键名：事件/目标/类别/域
4. 改源（param/config/defaults/布控）
5. 重新生成/打包
6. 用正负例验证
7. 记录旧值/新值/样本/结果
```

**先证明瓶颈在哪层，再改。** 如果前置层已经删掉正例，调报警阈值只会让误报变化，不会恢复召回。

## 本章检查清单

- [ ] 能说出四层阈值及各自位置。
- [ ] 能区分皮肤卡的 0.3/0.5/0.9。
- [ ] 能解释火焰模型前置阈值与报警默认 0.68145。
- [ ] 能说出车辆检测键与分类键。
- [ ] 知道 logits 与概率不能直接比较。

## 练习

1. **概念题**：为什么降低报警阈值不能恢复被模型后处理删掉的候选？
2. **源码追踪题**：在 `template_relation_filter.rs` 中找到 `spray_threshold` 与 `wash_time_thr` 的来源。
3. **实操题**：为三张 BW10 卡各列一张“四层阈值表”。
4. **故障诊断题**：正例分数 0.4，报警阈值 0.5，但日志显示候选根本没进过滤器。最可能在哪层被删？

## 与下一章的关系

阈值之外，尺寸也常被混淆。下一章拆解输入流、解码输出、模型输入三种分辨率。
