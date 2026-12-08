# 第 32 章 帧级报警、缺失类算法与无框报警

> **本章解决什么问题**：有些业务不是“框到了就报警”，而是“整个区域没有人”“物品消失了”“人数低于下限”。这时没有目标框可输出，普通 item 过滤链表达不了。本章讲 `output_type: "frame"`、`alarm_flag` 与帧级后处理。

> **前置知识**：第 27、29、30 章。  
> **完成后你能**：设计一个无框/缺失类报警，并让时长、冷却、后处理正确工作。

## 32.1 两种输出

```json
{"output_type": "item"}    // 输出目标框
{"output_type": "frame"}   // 输出帧级报警，可无框
```

- item：适合“检测到某物”的卡。
- frame：适合“区域状态”的卡，如离岗、缺物、人数不足、区域为空。

本仓三张 BW10 卡都是 item；MC40 裸土未苫盖虽然用分割，但输出仍带目标（覆盖率 custom）。

## 32.2 `alarm_flag`

`AlarmIntermediateInfo`：

```rust
pub alarm_flag: HashMap<usize, bool>,
```

键是 `roi_id`，值是“本 ROI 是否应报警”。

过滤器可以：

```rust
internal_info.alarm_flag.insert(roi.id(), true);
```

即使 `item_results` 为空，后处理也能根据 `alarm_flag` 生成帧级报警。

**这是无框报警的核心机制。** 只看 item 数量无法表达“没有人”。

## 32.3 内置 `obj_count_filter`

`pplcore-rs` 的 `obj_count_filter` 示例：

```rust
internal_info.alarm_flag.insert(roi_id, true);
```

用途：区域内目标数低于/高于阈值时报警。它演示了帧级 flag 的写法。

具体参数与语义以消费版本源码为准。

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/filters/without_status/obj_count_filter.rs` 写 `alarm_flag`。

## 32.4 冷却与 `alarm_flag`

帧级报警的 `cooldown_filter` 会读 `alarm_flag`：

```text
alarm_flag[roi] = true  → 需要报警
alarm_flag[roi] = false → 明确不报警
没有设置               → 按 item 数判断
```

源码注释强调：**`alarm_flag` 最好在“确实要报警”时设置**，否则无法区分“没有 item 但要报警”和“没有 item 且不报警”。

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/filters/with_status/cooldown_filter.rs` 的帧级分支与注释。

## 32.5 帧级后处理

`UncoveredSkinPostprocess`/`GeneralPostprocess` 都有：

```rust
match output_type {
    AlarmOutputType::Frame => { ... }
    AlarmOutputType::Item => { ... }
}
```

帧级输出通常包含：

- `areaId`
- `targetType`
- 分数/状态
- `custom` 业务字段

**没有目标框时，`targetScore` 从哪来？** 可以由过滤器写 `item_metas`，后处理读取；也可以固定为 1.0/规则分。必须在后处理里明确。

## 32.6 设计一个“区域无人”报警

需求：ROI 内连续 5 秒没有 `body`，报警。

```text
配置：
  output_type: "frame"
  filters:
    - itemresult_filter: category == 'body'
    - [mywarehouse]absence_filter: {seconds: 5}
    - cooldown_filter: {with_track: false}

absence_filter:
  状态：roi_id -> last_seen_pts / first_empty_pts
  每帧：
    如果有 body：last_seen = pts；alarm_flag[roi] = false
    如果无 body 且 pts - last_seen >= seconds：
        alarm_flag[roi] = true
    否则：alarm_flag[roi] = false
  清理：按 roi/流；reset()
```

要点：

- 不能用 `item_results.retain` 表达“无 item 时报警”。
- 必须直接写 `alarm_flag`。
- 时长状态按 ROI 维护。
- 图片模式没有“连续 5 秒”，应移除或改为单帧判断。

## 32.7 缺失类算法的变体

| 业务 | 判断 | 数据来源 |
| --- | --- | --- |
| 区域无人 | body 数为 0 持续 N 秒 | 检测/跟踪 |
| 物品消失 | 目标从有到无 | 跟踪 + 历史 |
| 未戴安全帽 | 有 body 但无 helmet 绑定 | 绑定/属性 |
| 人数不足 | 计数低于下限 | 检测/跟踪 |
| 区域未覆盖 | 分割覆盖率低于阈值 | 分割 |

“未戴安全帽”不是完全无框：它输出人框，但判断依赖“没有 helmet”。这类可以用 item 输出 + 关系过滤器。

**区分：**

- 无框报警（frame）：输出区域状态。
- 有框但缺失属性（item）：输出人/物框，判断依赖关系。

## 32.8 测试

```text
[ ] 有目标且满足条件 → 报警
[ ] 有目标但不满足 → 不报警
[ ] 无目标但满足缺失条件 → 报警
[ ] 无目标且不满足 → 不报警
[ ] 冷却按 ROI/流隔离
[ ] 图片模式行为明确
[ ] 后处理输出包含 areaId/custom
```

帧级报警最容易漏测“无目标”分支；必须构造空 item 的帧。

## 32.9 常见错误

| 错误 | 后果 |
| --- | --- |
| 用 `retain` 表达缺失 | 无 item 时永远不报警 |
| 不写 `alarm_flag` | 后处理不知道要报 |
| `alarm_flag` 一直 true | 冷却无法区分 |
| 状态不按 ROI | 多区域互相污染 |
| 图片配置保留时序 | 第二张图误报/漏报 |
| 后处理仍按 item 输出 | 无框时崩溃/空结果 |

## 本章检查清单

- [ ] 能区分 item 与 frame 输出。
- [ ] 能说出 `alarm_flag` 的键与语义。
- [ ] 能解释帧级冷却为什么读 `alarm_flag`。
- [ ] 能设计一个“区域无人”过滤器。
- [ ] 知道缺失类测试必须包含空 item 帧。

## 练习

1. **概念题**：为什么 `retain` 无法表达“没有目标才报警”？
2. **源码追踪题**：在 `cooldown_filter.rs` 中找到帧级 `alarm_flag` 分支。
3. **实操题**：写一个 `absence_filter` 的伪代码与测试用例。
4. **故障诊断题**：帧级报警从不触发，列出从 `alarm_flag` 到后处理的五层检查。

## 与下一章的关系

事件名是整条链的契约。下一章讲一次改名的九个面，以及如何用 grep 证明没有遗漏。
