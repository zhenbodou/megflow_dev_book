# 第 29 章 开发仓内自定义过滤器

> **本章解决什么问题**：当通用过滤器无法表达业务逻辑（多局部属性、时间累计、跨目标关系、特殊输出），需要在仓内实现 `FilterBase`。本章给出完整开发流程，并用工地仓实现及一个明厨亮灶参考过滤器做案例。

> **前置知识**：第 27、28 章；第 4 章 Rust 基础。  
> **完成后你能**：写出可注册、可配置、可测试、可 describe 的自定义过滤器。

## 29.1 最小实现

```rust
use pplcore_rs::general_alarm_v2::v2::alarm_info::AlarmIntermediateInfo;
use pplcore_rs::general_alarm_v2::v2::filters::{FilterBase, ItemList, RelatedItems};
use pplcore_rs::prelude::AlarmRule;
use pplcore_rs::register_filter_v2;
use serde_json::Value;

pub struct MyFilter {
    name: String,
    threshold: f32,
}

impl FilterBase for MyFilter {
    fn new(name: String, params: Value) -> Self {
        let threshold = params.get("threshold")
            .and_then(|v| v.as_f64()).unwrap_or(0.5) as f32;
        Self { name, threshold }
    }

    fn run(
        &mut self,
        item_results: &mut ItemList<'_>,
        _rule: &AlarmRule,
        _internal_info: &mut AlarmIntermediateInfo,
        _related_items: &mut RelatedItems,
    ) {
        item_results.retain(|item| item.rect.score.unwrap_or(0.0) >= self.threshold);
    }
}

register_filter_v2!("[mywarehouse]my_filter", MyFilter);
```

配套：

1. `src/filters/mod.rs` 加 `pub mod my_filter;`。
2. 报警配置引用 `"[mywarehouse]my_filter"`。
3. 单元测试构造 `AlarmRule`/`ItemResult`，直接调用 `run`。
4. 需要可观测性时加 `describe_filter`。

## 29.2 注册名规则

- 注册名与配置 `process_name` **字节级一致**。
- 仓内自定义建议加 `[namespace]` 前缀，避免与共享库冲突。
- 仓内与跨仓参考例子（注意来源）：
  - `[megflow-mclz]flame_wo_human_filter`：参考仓独有，当前工地仓已移除
  - `[uncleaned_car]template_relation_filter`
  - `multicrop_threshold_filter`（无前缀，但确实是本仓注册）
- 共享库也有 `template_relation_filter`/`model_relation_filter`（无前缀）；两者不是同一个注册。

**前缀不是装饰，是命名空间。** 去掉前缀可能解析到共享库实现，行为不同。

## 29.3 案例一：`multicrop_threshold_filter`

需求：皮肤模型对四肢裁剪出多个局部结果，取同类最高分，再与业务阈值比较。

```rust
impl FilterBase for MulticropThresholdFilter {
    fn new(name: String, params: Value) -> Self { ... }
    fn run(&mut self, item_results: &mut ItemList<'_>, rule: &AlarmRule,
           internal_info: &mut AlarmIntermediateInfo, _: &mut RelatedItems) {
        let event_in_rule = internal_info.get_event_type();
        let thr = rule.threshold.get(&event_in_rule)
            .map(|v| *v as f64).unwrap_or(self.default_thr);
        item_results.retain(|item| {
            let reduced = item.metas.get("multi_crop_part_result")
                .and_then(|v| v.as_array())
                .map(|arr| arr.iter()
                    .filter(|r| r["classname"] == self.class_name)
                    .filter_map(|r| r["score"].as_f64())
                    .fold(f64::NEG_INFINITY, f64::max))
                .unwrap_or(thr - 1.0);
            internal_info.item_metas.entry(item.item_id).or_default()
                .insert("multi_crop_reduced_score".into(), reduced.into());
            reduced > thr
        });
    }
}
```

要点：

- 阈值优先 `rule.threshold[event]`，否则 `default_thr`。
- 严格 `>`。
- 写 `item_metas`，供 postprocess 输出 `targetScore`。
- 没有局部结果时返回 `thr - 1.0`，确保丢弃。

下游 `uncovered_skin_postprocess` 读取 `multi_crop_reduced_score` 作为 `targetScore`。**过滤器与后处理通过 `item_metas` 耦合。**

> **证据（源码已证实）**：`src/filters/multicrop_threshold_filter.rs`；`src/postprocess/uncovered_skin_postprocess.rs :: item2target()`。

## 29.4 跨仓对照：明厨亮灶的 `flame_wo_human_filter`

此文件位于参考仓 megflow-mclz，当前工地纯火焰不使用。不得把它当工地仓现有模块。

需求：同一帧出现人体时，抑制火焰报警。

```rust
fn run(&mut self, item_results: &mut ItemList<'_>, ...) {
    let has_person = item_results.iter()
        .any(|item| item.category == self.human_category);
    if has_person {
        item_results.clear();
    }
}
```

要点：

- 它看的是**当前帧的 item 列表**，不是历史。
- 清空所有候选，不只是火焰。
- 依赖上游把 `body` 和 `fire` 都送到同一个 AlarmV2。
- 类别名来自配置 `human_category`。

这是业务语义，不是模型能力。

## 29.5 案例三：`[uncleaned_car]template_relation_filter`

需求：车辆在入口/出口之间累计有效喷淋时间，离开时不足阈值才报警。

关键状态：

```text
track_infos: roi_id -> track_id -> 关系状态
clean_map: roi_id -> track_id -> 最近清洗帧
spray_frames: (roi_id, track_id) -> SprayCounter
obj_in_tracks_list
```

关键逻辑：

- 读 `rule.extra_rule[event].wash_time_thres`（默认 2.0）。
- 读 `rule.threshold["UNCLEANED_CAR__CLEAN__CLEAN.YES"]`（默认 0.5）。
- 只有 `clean.yes` 且分数达标的帧才累计。
- `SprayCounter` 按 `frame` 去重，同一帧多 ROI 访问不重复计时。
- 轨迹结束时清理状态。
- 写 `item_metas["cur_wash_time"]`。
- `has_multi_alarm` 时写 `sub_type`。

这是“状态 + 关系 + 业务阈值”的组合，通用过滤器无法直接表达。

> **证据（源码已证实）**：`src/filters/template_relation_filter.rs`；测试 `spray_tests::duplicate_roi_visits_do_not_add_wash_time`。

## 29.6 案例四：`opened_mucktruck_filter`

需求：裸土未苫盖用分割 mask 计算 ROI 内“未覆盖比例”，超过阈值才报警。

关键逻辑：

- 读 `item.segmentation`，编码 RLE。
- 把 ROI/mask 缩放到 mask 尺寸。
- 与模型 mask 求交。
- `coverage = intersection.area / roi.area`。
- 写 `item_metas["tarparulin_coverage"]`。
- `coverage <= expectedCoveredRatio` 保留。

阈值来自 `rule.extra_rule["uncoveredGround"]["expectedCoveredRatio"]`（默认 0.5）。

**注意：`extra_rule` 的键不是事件名，而是 `uncoveredGround`。** 这说明自定义参数的组织方式由实现决定，不能套模板。

> **证据（源码已证实）**：`src/filters/opened_mucktruck_filter.rs`。

## 29.7 状态设计：最容易出错的地方

### 状态键

- 按 `track_id`：时长、冷却、清洗。
- 按 `roi_id`：每 ROI 独立。
- 按 `(roi_id, track_id)`：关系/累计。
- 按 `event_type`：多事件共享过滤器时。

**不要用单个全局变量表示“当前目标”的状态。** 多路流/多 ROI/多 track 会互相污染。

### 生命周期

```rust
fn skip(&mut self, frame_id: usize, finished_track_ids: &[String]) { ... }
fn reset(&mut self) { ... }
```

- `skip`：清理结束轨迹。
- `reset`：流重置/配置更新。
- 不清理会内存泄漏，并复用旧状态。

本仓 `template_relation_filter` 在 `run` 开头按 `finished_track_ids` 清理；`SprayCounter` 是独立小状态。

### 图片模式

图片没有稳定 `track_id`（通常为 0），不要写依赖轨迹历史的状态。图片配置应移除时序过滤器。

## 29.8 describe

```rust
if *pplcore_rs::PPLCORE_RS_DESCRIBE {
    for item in item_results.iter() {
        describe_filter(self.name.to_owned(), item.item_id,
                        keep_ids.contains(&item.item_id), internal_info);
    }
}
item_results.retain(|item| keep_ids.contains(&item.item_id));
```

**必须在 `retain` 之前记录**，否则被丢弃的候选不在证据里。

## 29.9 测试

最小测试：

```rust
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn threshold_is_strict() {
        // 构造 ItemResult/Rule，调用 run，断言边界
    }
}
```

本仓有 `spray_tests` 这样的内联测试。跑：

```bash
cargo test --locked --lib
```

测试要覆盖：

- 阈值边界（等于/小于/大于）。
- 缺失字段。
- 多 track/多 ROI 隔离。
- 状态清理。
- 图片模式。

## 29.10 开发检查清单

```text
[ ] 先查通用过滤器能否满足
[ ] 注册名与配置一致，带 namespace
[ ] mod.rs 已声明
[ ] 参数从 params/rule 正确读取
[ ] 状态按 track/roi/event 隔离
[ ] 有状态过滤器实现清理；无状态过滤器可使用默认 skip/reset
[ ] describe 在 retain 前
[ ] 单元测试覆盖边界
[ ] 配置/生成图/镜像重新生成
```

## 本章检查清单

- [ ] 能写出最小 `FilterBase`。
- [ ] 能说出注册名/命名空间规则。
- [ ] 能复述 multicrop 的阈值来源与 `item_metas` 耦合。
- [ ] 能解释 flame 的“当前帧清空”语义。
- [ ] 知道状态必须按 track/roi 隔离并清理。

## 练习

1. **概念题**：为什么 `multicrop_threshold_filter` 要把结果写进 `item_metas`？
2. **源码追踪题**：在 `template_relation_filter.rs` 中找到 `SprayCounter` 的去重逻辑。
3. **实操题**：实现一个“只保留每个 category 最高分”的过滤器，并写边界测试。
4. **故障诊断题**：自定义过滤器配置后运行时报 `process_name not found`，列出四条检查。

## 与下一章的关系

过滤器不是无状态函数；下一章专门讲状态、跟踪与图片/视频差异，避免“跨流串状态”。
