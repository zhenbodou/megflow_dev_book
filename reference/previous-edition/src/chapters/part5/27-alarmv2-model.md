# 第 27 章 AlarmV2 的数据结构与过滤链

> **本章解决什么问题**：`AlarmV2` 不是一个“判断有没有目标”的节点，而是一个按布控规则、ROI、过滤链、后处理逐层收窄的引擎。理解它的数据结构和执行顺序，才能知道一个候选在哪一步消失。

> **前置知识**：第 7、9、10、23 章。  
> **完成后你能**：画出 AlarmV2 的每帧执行流程，并定位候选是在匹配、过滤还是后处理阶段丢失。

![AlarmV2 过滤链](../../assets/diagrams/alarm-chain.svg)

## 27.1 节点与配置

`AlarmV2` 节点：

```rust
pub struct AlarmV2 {
    name: String,
    dynamic_options: DynamicAlarmConfigs,
    inner: Box<dyn AlarmEventBase>,
}
```

它读取 TOML 的 `event_config_path`，加载报警配置 JSON，注入 `customSettings`（平台布控），再按 `alarm_type` 选择实现（本仓是 `general_alarm`）。

> **证据（源码已证实）**：`pplcore-rs / src/nodes/alarm_v2.rs :: AlarmV2`；`node_register!("AlarmV2", ...)`；生成 TOML 的 `ty = "AlarmV2"`。

## 27.2 报警配置 JSON 的结构

```json
{
  "alarms": [{
    "event_type": {"ai-paas": "UNCOVERED_SKIN", "legacy": "uncovered_skin"},
    "target_type": {"ai-paas": "PERSON", "legacy": "person"},
    "filters": [{"process_name": "itemresult_filter", "params": {"expression": "category == 'body'"}}],
    "output_type": "item"
  }],
  "alarm_type": "general_alarm",
  "fps": 2,
  "preprocess": [
    {"process_type": "preprocess", "process_name": "set_frame_id"},
    {"process_type": "preprocess", "process_name": "set_binds"},
    {"process_type": "preprocess", "process_name": "set_event_and_target"},
    {"process_type": "preprocess", "process_name": "set_schema_version"},
    {"process_type": "preprocess", "process_name": "set_atom_fps"},
    {"process_type": "preprocess", "process_name": "set_finished_track_ids"}
  ],
  "filters": [
    {"process_name": "rect_size_filter", "params": {}},
    {"process_name": "mask_filter", "params": {}},
    {"process_name": "multicrop_threshold_filter", "params": {...}},
    {"process_name": "roi_filter", "params": {}},
    {"process_name": "window_duration_filter", "params": {"with_track": true}},
    {"process_name": "cooldown_filter", "params": {"with_track": true}}
  ],
  "postprocess": [{"process_name": "uncovered_skin_postprocess", "params": {...}}]
}
```

四组：

1. `alarms[]`：事件/目标/该事件专属过滤/输出类型。
2. `preprocess[]`：填充 `AlarmIntermediateInfo`。
3. `filters[]`：全局过滤链。
4. `postprocess[]`：把保留的 item 转成输出 target。

## 27.3 `AlarmRule`：平台下发的实例

```rust
pub struct AlarmRule {
    pub alarm_event: String,
    pub target_type: String,
    pub rois: Vec<Roi>,
    pub mask_areas: Vec<Roi>,
    pub threshold: HashMap<String, f32>,
    pub duration: f32,
    pub cooldown_duration: f32,
    pub target_min: usize,
    pub target_max: usize,
    pub labels: ...,
    pub extra_rule: HashMap<String, Value>,
    ...
}
```

来源：平台布控 `customSettings.rulesParams[]`。

**配置 JSON 是模板，`AlarmRule` 是实例。** 同一份配置可以服务多条流，每条流有自己的 ROI、阈值、时长、custom。

> **证据（源码已证实）**：`pplcore-rs / src/core/alarm.rs :: AlarmRule`；`docs/bw10-development.md` 的布控语义。

## 27.4 `AlarmIntermediateInfo`：每帧的中间状态

关键字段：

```text
frame_id / frame_shape / pts
current_event / current_target / current_roi / current_extra_rois
current_output_type
schema_version / atom_fps
binds / finished_track_ids
item_metas / frame_metas
item_filter_status / frame_filter_status
alarm_flag: HashMap<roi_id, bool>
threshold_score_mapping / custom_score_mapping
```

用途：

- `preprocess` 填充 frame/binds/event/target/schema/atom_fps/finished_tracks。
- 过滤器写 `item_metas`（如 multicrop 分数、清洗时间、覆盖率）。
- `describe` 写 `item_filter_status`。
- 帧级报警写 `alarm_flag`。
- 后处理读 `item_metas` 生成 target。

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/alarm_info.rs :: AlarmIntermediateInfo`。

## 27.5 `ItemList` 与 `RelatedItems`

```rust
pub type ItemList<'a> = Vec<&'a mut Dr<ItemResult>>;
pub type RelatedItems = HashMap<usize, Vec<ItemResult>>;
```

- `ItemList`：当前帧通过前置过滤的候选，过滤器就地 `retain`。
- `RelatedItems`：按 item_id 关联的其他结果（绑定、关系）。

过滤器的 `run`：

```rust
fn run(
    &mut self,
    item_results: &mut ItemList<'_>,
    rule: &AlarmRule,
    internal_info: &mut AlarmIntermediateInfo,
    related_items: &mut RelatedItems,
);
```

**`retain` 是主要语义**：保留的进入下一步，丢弃的不会自动出现在输出里，除非 `describe` 记录。

## 27.6 每帧执行顺序

```text
new AlarmIntermediateInfo
  → 执行 preprocess（set_frame_id/set_binds/set_event_and_target/...）
  → 对每个配置的 alarm：
      对 rule.rois 的每个 ROI：
        1. before-mapping filters（preprocess 中 process_type=filter 的项）
        2. 该 alarm 的 filters
        3. after-mapping filters（顶层 filters）
        4. 收集 RelatedItems
        5. postprocess（每个 ROI）
  → 输出
```

注意：

- **每个 ROI 独立跑一遍过滤链**，状态可能按 ROI/track 维护。
- `alarms[]` 里的事件/目标要与 `AlarmRule` 匹配才会执行。
- `filters` 的顺序就是 `retain` 的顺序，前一个丢弃的不会进入后一个。
- `postprocess` 在过滤之后，读 `item_metas` 生成 target。

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/general_alarm.rs :: run()`；`AlarmParamsConfigV2` 的解析与 filter 分组。

## 27.7 匹配：`event^^target`

```text
alarm_event^^target_type
```

例如：

```text
UNCOVERED_SKIN^^PERSON
UNCLEANED_CAR^^CAR
FIRE^^FIRE
```

`DynamicAlarmConfigs` 用这个键索引规则。**如果布控的 `targetTypes` 与配置的 `target_type` 不一致，规则不会被执行**，即使检测器找到了目标。

> **证据（源码已证实）**：`pplcore-rs / src/utils/dynamic_options.rs :: DynamicAlarmConfigs`；`AlarmV2::run` 的匹配逻辑。

## 27.8 输出类型

- `output_type: "item"`：输出目标框。
- `output_type: "frame"`：输出帧级报警，可无框；过滤器写 `alarm_flag`。

本仓三张卡都是 item 输出；MC40 裸土未苫盖使用分割结果，但配置仍是 item（postprocess 输出覆盖率 custom）。帧级报警见第 32 章。

## 27.9 一个候选的完整路径

```text
FrameResult.items
  → itemresult_filter（category）
    → rect_size_filter（大小）
      → mask_filter（遮罩）
        → multicrop_threshold_filter（属性分）
          → roi_filter（ROI）
            → window_duration_filter（时长）
              → cooldown_filter（冷却）
                → postprocess（target）
                  → 输出
```

每步都可能丢弃。排障时逐段打印/describe，而不是只看最终报警数。

## 本章检查清单

- [ ] 能说出报警配置的四组结构。
- [ ] 能区分 `AlarmRule` 与配置模板。
- [ ] 能列出 `AlarmIntermediateInfo` 的关键字段。
- [ ] 能背出每帧执行顺序。
- [ ] 知道 `event^^target` 匹配失败会零报警。

## 练习

1. **概念题**：为什么同一份报警配置可以服务多条流？
2. **源码追踪题**：在 `general_alarm.rs` 中找到 before-mapping/after-mapping 的执行位置。
3. **实操题**：为皮肤卡画出一帧的完整候选路径，标出每步读取的字段。
4. **故障诊断题**：检测到 body、属性也通过，但零报警。列出从 `event^^target` 到 postprocess 的五层检查。

## 与下一章的关系

AlarmV2 的过滤链由通用过滤器组成。下一章系统盘点可复用过滤器，避免重复造轮子。
