# 第 28 章 通用过滤器：优先复用而不是重写

> **本章解决什么问题**：`pplcore-rs` 已经实现了阈值、ROI、mask、大小、时长、冷却、去重、关系、属性选择等大量过滤器。重写不仅浪费，还会引入与平台语义不一致的边界。本章给出一张“需求 → 通用过滤器”的对照表。

> **前置知识**：第 27 章。  
> **完成后你能**：判断一个需求能否用现有过滤器满足；只有在不能时，才写自定义过滤器。

## 28.1 通用过滤器清单

以下注册名来自 `pplcore-rs` 的 AlarmV2 registry（以实际消费版本为准）：

| 需求 | `process_name` | 关键参数/语义 |
| --- | --- | --- |
| 按类别/表达式选候选 | `itemresult_filter` | `expression` |
| 检测/分类阈值 | `threshold_filter` | `threshold_type`、`default_threshold`、`legacy_keys` |
| 框大小 | `rect_size_filter` | 规则 targetMin/Max 或参数 |
| 边缘/宽高比 | `rect_edge_filter`、`rect_hw_ratio_filter` | 边界/比例 |
| ROI | `roi_filter` | 多边形/线段/IOA |
| mask | `mask_filter` | 遮罩区域 |
| 最佳框 | `best_rect_filter` | 同类多框选一 |
| 最佳属性 | `best_attr_filter` | 按 domain/class 选最高分 |
| 组合 | `combination_filter` | 类别组合/IoU/gap |
| 红外 | `ir_filter` | 红外/可见光切换 |
| 目标计数 | `obj_count_filter` | 帧级计数/`alarm_flag` |
| 持续时长 | `window_duration_filter` | `with_track`、窗口 |
| 冷却 | `cooldown_filter` | 按 track/帧 |
| 静态误检（框） | `static_fp_box_filter` | 位移阈值/帧数 |
| 静态误检（帧） | `static_fp_frame_filter` | 帧级 |
| SQL 规则 | `sql_filter` | 需 `sql` feature |
| 模型关系（绊线） | `model_relation_filter` | 线/方向/速度 |
| 模板关系 | `template_relation_filter` | 入口/出口/模板 |
| 自定义 | `[namespace]xxx` | 仓内实现 |

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/filters/{without_status,with_status}/` 的 `register_filter_v2!`；具体注册名以消费版本为准。

## 28.2 注意：`duration_filter`/`window_filter` 不在 AlarmV2

旧版 `Alarm` 节点注册了 `duration_filter`、`window_filter` 等；**AlarmV2 的 registry 没有它们**。

本仓使用：

- `window_duration_filter`
- `cooldown_filter`
- `static_fp_box_filter`
- `roi_filter`/`mask_filter`
- `threshold_filter`
- `itemresult_filter`

**不要把旧文档里的 `duration_filter` 直接写进 V2 配置。** 运行时会找不到。

> **证据（源码已证实）**：`pplcore-rs / src/nodes/alarm.rs` 的 legacy registry 与 `alarm_v2.rs` 的 V2 registry 是两套；V2 filter 目录中没有 `duration_filter`。

## 28.3 过滤器顺序原则

一般顺序：

```text
类别/表达式
  → 大小/宽高/边缘
    → mask/ROI
      → 阈值
        → 关系/组合
          → 时长
            → 冷却
              → 去重/静态误检
```

但实际顺序取决于业务：

- 皮肤卡：`rect_size → mask → multicrop_threshold → roi → duration → cooldown`
- 当前火焰视频卡：`rect_size → static_fp_box → threshold → roi → mask → duration → cooldown`；事件级另有 category=fire 的 itemresult_filter，不含人员抑制。
- 车辆视频卡：`rect_size → threshold → mask → template_relation → cooldown`

原则：

1. 便宜的过滤先做（类别、大小）。
2. 会改状态的过滤器（时长/冷却）放在稳定候选之后。
3. 关系过滤器需要 `binds`/ROI，放在对应预处理之后。
4. 去重/静态误检放在最后，避免误删正例。

**顺序改变会改变结果。** 例如先时长后阈值，会让不达标的候选也启动计时。

## 28.4 `threshold_filter` 的细节

```json
{
  "process_name": "threshold_filter",
  "params": {
    "threshold_type": "model",
    "default_threshold": {
      "UNCLEANED_CAR__VEHICLE": 0.3,
      "UNCLEANED_CAR__CLEAN__CLEAN.NO": 0.5
    },
    "legacy_keys": {"UNCLEANED_CAR__CAR": "UNCLEANED_CAR__VEHICLE"}
  }
}
```

- `threshold_type`：`detection`/`classification`/`model`。
- `default_threshold`：默认值。
- `legacy_keys`：旧键映射到新键。
- 运行时会合并 `rule.threshold`。

**键必须与模型输出/域/类别一致。** 拼错不会报错，只会不匹配。

## 28.5 `roi_filter`/`mask_filter`

- ROI：规则里的 `areas`，支持多边形；部分实现支持线段。
- mask：规则里的 `mask_areas`，用于排除区域。
- 判定点：通常是框中心/底边中心，具体看实现。
- 坐标：归一化 [0,1] 或像素坐标，取决于规则。

**布控坐标与帧尺寸必须匹配。** 16:9 的 ROI 套到 4:3 解码画面上会偏。

## 28.6 `window_duration_filter` 与 `cooldown_filter`

- `with_track=true`：按 `track_id` 维护状态。
- `with_track=false`：按帧/ROI 维护状态。
- 图片配置通常不含这两个过滤器。
- 帧级报警的 cooldown 会读 `alarm_flag`。

**时长/冷却需要稳定 track。** 跟踪抖动、ID 切换会让计时重置。

## 28.7 `static_fp_box_filter`

火焰卡：

```json
{
  "process_name": "static_fp_box_filter",
  "params": {"category": "fire", "ignore_binded": true, "var_th": 12,
             "duration_frame": 24, "min_len": 8}
}
```

语义：如果一个框在连续帧中几乎不动，可能是静态误检（如红色物体），抑制它。

参数：

- `var_th`：位移阈值。
- `duration_frame`：观察窗口。
- `min_len`：最少历史帧。
- `ignore_binded`：是否忽略有绑定的目标。

**静态过滤会误伤真正静止的火焰/目标。** 需要正负例验证。

## 28.8 `best_attr_filter`

用途：同类多个候选时，保留属性分最高的。

参数：

- `domain_name`（必填）
- `class_name`（可选）

语义：

- 分类优先于回归。
- 按 `category` 分组。
- 保留最高有限分；平分取最小 `item_id`。
- 缺失/NaN/Inf 拒绝。

**它只做选择，不做业务阈值/帧报警。** 业务门限仍要另配过滤器。

> **证据（文档记录）**：技能参考 `algorithm-warehouse-maintenance.md` 的 best_attr_filter 小节；实际可用性以消费版本源码为准。

## 28.9 复用判断流程

```text
需求：过滤/选择/计时/关系
  → 在 pplcore-rs filters 中找同名/同义实现
    → 读实现与参数，确认语义匹配
      → 能配置满足？直接复用
        → 不能？写仓内自定义过滤器
          → 注册名加 [namespace] 前缀
```

**不要因为名字陌生就重写。** 也不要因为名字相同就假设行为一致：`template_relation_filter` 在共享库与仓内可能有不同版本/参数。

## 28.10 一个“配置引用了不存在的过滤器”的例子

`configs/v3.0.0/mc40/image/uncovered_skin.json` 引用了：

```json
{"process_name": "uncovered_skin_filter"}
```

在当前 `src/` 与参考 `pplcore-rs`/`pplcore-rs-std` 中没有找到同名注册；当前 MC40 spec 也未注册图片能力。README 明确说“不将已有图片报警 JSON 视作已注册或已验证的图片能力”。

教训：

1. 配置文件存在 ≠ 能力已注册。
2. 当前 spec 的能力列表才是注册范围。
3. 运行前用 `rg 'register_filter_v2!'` 核对 `process_name`。
4. 不要把旧图片配置当模板直接复用。

## 本章检查清单

- [ ] 能说出至少 10 个通用过滤器及其用途。
- [ ] 知道 `duration_filter`/`window_filter` 不属于 AlarmV2。
- [ ] 能解释过滤器顺序对结果的影响。
- [ ] 能判断一个需求能否复用。
- [ ] 会用注册名核对配置。

## 练习

1. **概念题**：为什么“先时长后阈值”可能让不达标候选也启动计时？
2. **源码追踪题**：在 `pplcore-rs` 中找到 `roi_filter` 和 `mask_filter` 的注册名与参数结构。
3. **实操题**：为三张 BW10 卡列出过滤链，并标注每个过滤器是否通用。
4. **故障诊断题**：配置引用 `uncovered_skin_filter`，运行时提示找不到，如何证明它未注册？

## 与下一章的关系

通用组件不够时，才写自定义过滤器。下一章从零实现一个 `FilterBase`，并对照本仓真实案例。
