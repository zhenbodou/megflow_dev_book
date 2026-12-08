# 第 30 章 过滤器状态、跟踪与图片/视频差异

> **本章解决什么问题**：视频过滤器有状态，图片过滤器没有；多路流、多 ROI、多 track 会同时存在。状态键选错，就会出现“别人的报警算到我头上”“冷却永不释放”“内存持续增长”。

> **前置知识**：第 9、27、29 章。  
> **完成后你能**：为过滤器设计正确的状态键与清理策略，并区分图片/视频配置。

## 30.1 状态从哪里来

```text
AlarmV2 每帧创建 AlarmIntermediateInfo
  ├── frame_id / pts
  ├── current_roi / current_event / current_target
  ├── binds
  ├── finished_track_ids
  └── item_metas / alarm_flag

Filter 自身保存跨帧状态
  ├── HashMap<track_id, ...>
  ├── HashMap<roi_id, ...>
  ├── HashMap<(roi_id, track_id), ...>
  └── 计数器/时间戳
```

`AlarmV2` 本身不保存业务状态；状态在过滤器实例里。**过滤器是每个节点/每个流一份还是共享，取决于图的声明。**

## 30.2 三种状态键

### 按 track

适用：时长、冷却、清洗累计、轨迹关系。

```rust
HashMap<String, TrackState>
```

`track_id` 类型在不同层可能是 `usize` 或 `String`；本仓 `get_alarm_track_id()` 返回字符串引用。**不要假设它是整数。**

### 按 ROI

适用：每个区域独立报警、区域级计数。

```rust
HashMap<usize, RoiState>
```

### 按 (ROI, track)

适用：车辆入口/出口、跨线、区域停留。

```rust
HashMap<(usize, String), State>
```

## 30.3 为什么要清理

```text
track 结束 → finished_track_ids
  → 过滤器 skip/clear_finished_track_ids
    → 删除该 track 的状态
```

不清理的后果：

- 内存随流数/时长增长；
- 旧 `track_id` 被复用后继承旧状态；
- 冷却永不释放；
- 累计时间错误。

本仓 `template_relation_filter`：

```rust
let finished_track_ids = &internal_info.finished_track_ids;
self.obj_in_tracks_list.retain(|track_id, _| !finished_track_ids.contains(track_id));
for roi in roi_list.iter() {
    let track_info = self.track_infos.entry(roi.id()).or_default();
    track_info.retain(|track_id, _| !finished_track_ids.contains(track_id));
    self.roi_info_in_tracks_list.entry(roi.id())
        .or_insert(...).clear_finished_tracks(finished_track_ids);
}
```

> **证据（源码已证实）**：`src/filters/template_relation_filter.rs :: run()` 的清理段。

## 30.4 一个值得警惕的旧实现

`src/filters/uncleaned_car_filter.rs`：

```rust
pub struct UncleanedMucktruckFilter {
    name: String,
    cur_wash_time: f64,
}
...
let cur_wash_time = self.cur_wash_time + 1.;
...
if cur_wash_time < wash_time_in_rule { status = true; }
```

它用**单个 `cur_wash_time`**，不按 track/ROI 隔离，也不写回 `self.cur_wash_time`（每次从 0 开始加 1）。这看起来不像完整的清洗计时实现。

它被 `configs/v3.0.0/mc40/image/uncleaned_car.json` 引用；当前 MC40 spec 不注册图片能力，因此这段路径未必被执行。**不要因为文件存在就认为它被验证过。**

教学价值：

1. 状态必须按业务维度隔离。
2. 注册/配置存在 ≠ 运行路径被验证。
3. 修改旧过滤器前，先确认实际调用链。

> **证据（源码已证实）**：`src/filters/uncleaned_car_filter.rs`；`README.md` 明确 MC40 当前 spec 不注册图片能力。

## 30.5 图片与视频的状态差异

| 维度 | 图片 | 视频 |
| --- | --- | --- |
| track_id | 通常 0/无意义 | 稳定分配 |
| 时长 | 无意义 | `window_duration_filter` |
| 冷却 | 通常无 | `cooldown_filter` |
| 累计 | 无 | 清洗/停留/计数 |
| 配置 | 移除时序过滤器 | 保留 |
| 布控 | 无 duration/cooldown | 有 |

**图片配置不要保留 `with_track` 过滤器。** 即使 `track_id=0`，状态也会在多次图片请求之间累积，导致“第二张图被第一张图的冷却挡住”。

## 30.6 多 ROI 分支

`AlarmV2` 对每个 `rule.rois` 跑一遍过滤链。同一帧、同一 item 可能被多个 ROI 访问：

```text
ROI 1: 通过 → 报警
ROI 2: 通过 → 重复计时/重复报警
```

处理方式：

- 用 `(roi_id, track_id)` 键隔离。
- 用 `SprayCounter` 按 `frame` 去重（本仓）。
- 在 postprocess 输出 `areaId` 区分。

本仓 `SprayCounter`：

```rust
fn observe(&mut self, frame: usize) {
    if self.last_frame != Some(frame) {
        self.frames += 1;
        self.last_frame = Some(frame);
    }
}
```

测试断言 `[0,0,6,6,12,18] → 4` 帧。

## 30.7 多路流

共享过滤器实例 vs 每流实例：

- 顶层 `[[nodes]]` 的过滤器可能被多流共享。
- 每流子图里的 AlarmV2/过滤器通常每流一份。
- 若共享，状态必须再按 stream/`from_addr` 隔离。

**不要假设“一个过滤器只服务一路流”。** 从图拓扑确认实例范围。

## 30.8 帧级报警的状态

`alarm_flag` 是每帧/每 ROI 的临时状态：

- 过滤器设置 `internal_info.alarm_flag.insert(roi_id, true)`。
- `cooldown_filter` 对帧级报警读 `alarm_flag`，不是 item 数。
- 没 item 但要报警（离岗/缺失）必须用 `alarm_flag`。

细节见第 32 章。

## 30.9 状态设计检查表

```text
[ ] 状态键是否包含 track/roi/stream 中必要的维度？
[ ] track_id 类型是否正确（String/usize）？
[ ] 是否实现 skip/clear_finished_track_ids？
[ ] 是否实现 reset？
[ ] 图片配置是否移除了时序状态？
[ ] 多 ROI 是否重复计时/报警？
[ ] 多路流是否共享实例？状态是否隔离？
[ ] 状态 map 是否有上限/淘汰？
```

## 本章检查清单

- [ ] 能说出三种状态键及适用场景。
- [ ] 能解释不清理 track 状态的后果。
- [ ] 能指出 `uncleaned_car_filter` 的状态设计风险。
- [ ] 能列出图片/视频的状态差异。
- [ ] 知道多 ROI 要用 `(roi, track)` 或帧去重。

## 练习

1. **概念题**：为什么图片配置保留 `cooldown_filter` 可能影响第二张图？
2. **源码追踪题**：在 `template_relation_filter.rs` 中找到所有按 `finished_track_ids` 清理的位置。
3. **实操题**：为“区域停留超过 5 秒”设计状态键与清理策略。
4. **故障诊断题**：多路流下 A 流的冷却挡住了 B 流，最可能的状态设计错误是什么？

## 与下一章的关系

状态需要参数驱动。下一章讲 `extendParams.custom`、动态布控与 `AlarmRule.extra_rule`，让业务参数可配置而不写死。

## 状态作用域补充

跨图片冷却污染以“请求复用同一个有状态实例且状态键冲突”为前提；若每张图重建独立实例，不应断言第二张必被抑制。检查请求建图和释放生命周期后，再设计图片配置。
