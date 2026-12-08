# 第 12 章 把教学流水线映射回真实算法仓

> **本章解决什么问题**：模拟器能跑，不代表你知道真实仓里谁在做同样的事。本章建立一张“模拟概念 → 真实源码”的对照表，并指出模拟器刻意省略的复杂性。

> **前置知识**：第 11 章。  
> **完成后你能**：拿到模拟器里的任一行为，指出真实仓/共享库中的对应文件与符号，并知道哪些结论不能从模拟推广。

## 12.1 总对照表

| 模拟概念 | 真实位置 | 关键差异 |
| --- | --- | --- |
| `Envelope` | `megflow / flow-message/src/algo_base/*` | 真实 Envelope 还携带 `skipped/weight/partial_id/from_addr/to_addr/extra_data` |
| `Frame` | `flow-message` 的 `FrameResult` | 真实帧有 `images/output_images/binds/failed_tracks/metas`，item 用 `HashMap` |
| `Item` | `flow-message` 的 `ItemResult` | 真实 item 有 `normed_rect/quality/keypoints/segmentation/features/filtered_nodes` |
| `IoUTracker` | `pplcore_std::IoUTracker`（`pplcore-rs-std/src/nodes/trackers/iou_tracker.rs`） | 真实跟踪器按类别、支持 `miss_tolerance/sigma_iou/max_history_len` |
| `AlarmV2Sim` | `pplcore-rs/src/nodes/alarm_v2.rs` + `general_alarm_v2/v2/general_alarm.rs` | 真实 AlarmV2 有动态布控、ROI 循环、before/after mapping、postprocess |
| `FilterBase` | `pplcore-rs/src/general_alarm_v2/v2/filters/mod.rs` | 真实 trait 的 `ItemList` 是 `Vec<&mut Dr<ItemResult>>`，还有 `skip/reset` |
| `multicrop_threshold_filter` | `megflow-building-std/src/filters/multicrop_threshold_filter.rs` | 真实实现读 `internal_info.item_metas`，阈值来自 `rule.threshold[event]` |
| `flame_wo_human_filter` | `megflow-mclz / src/filters/flame_wo_human_filter.rs` | 仅在明厨亮灶参考仓；当前工地纯火焰不使用 |
| `ThresholdFilter` | `pplcore-rs` 的 `threshold_filter.rs` | 真实实现有 `threshold_type`、`legacy_keys`、平滑缓存 |
| `WindowDurationFilter` | `pplcore-rs` 的 `window_duration_filter.rs` | 真实语义按 `duration`/fps/track 状态，细节以源码为准 |
| `CooldownFilter` | `pplcore-rs` 的 `cooldown_filter.rs` | 真实实现有按 track/帧的冷却状态 |
| `ROI/mask` | `pplcore-rs` 的 `roi_filter.rs` / `mask_filter.rs` | 真实实现支持多边形、线段、mask 区域、IOA |
| `describe` | `describe_filter` + `PPLCORE_RS_DESCRIBE` | 真实环境变量在进程启动时读取 |
| `SourceNode` | `GliderServer` / `ImageSource` / `VideoSource` | 真实解码在 AVRS/Glider，不在算法仓 |
| `Pipeline.run` | MegFlow `MainGraph` + actor 调度 | 真实图异步、并行、有界通道、共享节点 |

> **证据（源码已证实）**：上述路径来自当前主线仓 `src/` 与参考仓 `pplcore-rs`、`pplcore-rs-std`、`megflow` 的源码；核查版本见附录 C。

## 12.2 从模拟过滤器到真实过滤器

模拟器的：

```python
class MulticropThresholdFilter(FilterBase):
    def run(self, items, rule, info, frame):
        ...
        info.item_metas.setdefault(item.item_id, {})["multi_crop_reduced_score"] = reduced
```

真实实现：

```rust
impl FilterBase for MulticropThresholdFilter {
    fn run(&mut self, item_results: &mut ItemList<'_>, rule: &AlarmRule,
           internal_info: &mut AlarmIntermediateInfo, _: &mut RelatedItems) {
        let event_in_rule = internal_info.get_event_type();
        let thr = rule.threshold.get(&event_in_rule)...unwrap_or(self.default_thr);
        item_results.retain(|item_result| {
            let reduced_score = ...max...;
            internal_info.item_metas.entry(item_result.item_id)
                .or_default().insert("multi_crop_reduced_score".into(), reduced_score.into());
            reduced_score > thr
        });
    }
}
```

对照要点：

1. 真实 `run` 接收的是 `&mut ItemList`，`retain` 就地过滤；模拟器返回新列表。
2. 真实 `rule.threshold` 是 `HashMap<String,f32>`，键是事件短键；模拟器用 `dict`。
3. 真实 `internal_info` 是可变借用；模拟器是 dataclass。
4. 真实注册名必须与配置完全一致；模拟器用 `FILTER_REGISTRY` 近似。

**真实实现的 `>` 是严格的**：分数等于阈值会被丢弃。这个边界在模拟器测试里有断言。

## 12.3 从模拟 AlarmV2 到真实 AlarmV2

真实 `AlarmV2` 比模拟器多这些步骤：

```text
读取 event_config_path JSON
  → 注入 customSettings（动态布控）
  → 按 alarm_type 选择实现（general_alarm）
  → 构造 preprocess / 每个 alarm 的 filters / 全局 filters / postprocess
  → 每帧：
      对每个匹配的 AlarmRule
        对每个 ROI
          执行 before-mapping filters
          执行该 alarm 的 filters
          执行 after-mapping filters
          收集 RelatedItems
          执行 postprocess
```

模拟器只做了一个 alarm、一个 ROI、无 postprocess。**不要因为模拟器通过就认为多 ROI、动态布控、postprocess 都没问题。**

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/general_alarm.rs` 的 `run`；`src/utils/dynamic_options.rs` 的 `DynamicAlarmConfigs`；`src/core/alarm.rs` 的 `AlarmRule`。

## 12.4 从模拟帧到真实 `FrameResult`

真实帧的关键字段：

```text
items: HashMap<usize, Dr<ItemResult>>
images: HashMap<String, Image>
output_images
binds: Vec<(usize, usize)>
failed_tracks
metas
```

模拟器用 `List[Item]`，省略了：

- item 的全局唯一 `item_id` 分配；
- `normed_rect` 与坐标归一化；
- 图像/设备内存；
- 绑定关系；
- 失败轨迹；
- 节点跳过标记 `filtered_nodes`。

这些字段在真实过滤器里会被读取。当前工地纯火焰不使用人员抑制。以下是跨仓对照，例如 `template_relation_filter` 读 `internal_info.binds`、`finished_track_ids`、`roi`；`flame_wo_human_filter` 读 `item.category`。

## 12.5 真实执行顺序与模拟的差异

模拟器是同步顺序执行。真实图是异步 actor：

```text
检测节点可能并行克隆（cloned=4）
  → Reorder 按 partial_id 重排
    → 跟踪器
      → SkipNodeV2 分流
        → 多个 AlarmV2 并行
          → OrderedMergeV2 合并
```

后果：

- 同一帧的不同分支可能在不同时间完成；
- `Reorder` 保证顺序，但会增加延迟；
- 共享模型节点只加载一次；
- 通道容量与批处理影响端到端延迟；
- 过滤器的 `run` 可能在不同流/分支上并发，状态必须按 track/流隔离。

**模拟器不能证明并发安全、锁正确性或性能。**

## 12.6 一张“证据迁移”练习图

```text
模拟器概念                真实证据
─────────────            ─────────────────────────────
candidate item      →    FrameResult.items[item_id]
track_id            →    ItemResult.track_id
score               →    Rect.score / Classify.score / Regression
filter chain        →    config JSON 的 filters[]
process_name        →    register_filter_v2! 的字符串
describe            →    PPLCORE_RS_DESCRIBE + describe_filter
rule.threshold      →    AlarmRule.threshold
event/target        →    event_type^^target_type
```

把这张图贴在排障笔记里：每次看到模拟器行为，都问“真实证据在哪”。

## 本章检查清单

- [ ] 能把模拟器的 6 个核心类映射到真实 crate/文件。
- [ ] 能说出真实 AlarmV2 比模拟器多出的 4 个步骤。
- [ ] 能列出 `FrameResult` 中模拟器省略的字段。
- [ ] 能解释为什么模拟通过不能证明并发/性能/设备。
- [ ] 能用 `register_filter_v2!` 的字符串解释配置解析。

## 练习

1. **概念题**：为什么模拟器可以用列表，而真实 `FrameResult` 用 `HashMap`？
2. **源码追踪题**：阅读 `megflow-mclz / src/filters/flame_wo_human_filter.rs`，指出它与模拟实现的三个差异。
3. **实操题**：把模拟器的 `ThresholdFilter` 与 `pplcore-rs` 的 `threshold_filter.rs` 对照，列出真实实现支持的额外键。
4. **故障诊断题**：模拟器报警、真实仓不报警，列出至少五条“模拟省略项”作为排查方向。

## 与下一章的关系

闭环跑通后，进入真实仓的静态结构：目录、三个配置平面、生成器与生成物。第 13 章从一次目录导览开始。
