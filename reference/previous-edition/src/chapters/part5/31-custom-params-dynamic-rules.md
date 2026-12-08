# 第 31 章 自定义参数、动态报警与 extra_rule

> **本章解决什么问题**：业务需要“清洗 5 秒”“覆盖率 0.3”“冷却 10 分钟”这类参数。它们不能写死在 Rust 里，也不能塞进标准阈值字段。本章讲 `extendParams.custom` → `AlarmRule.extra_rule` 的完整通路，以及键名不匹配时如何静默回退。

> **前置知识**：第 18、24、27、29 章。  
> **完成后你能**：为一个新参数设计 Schema/defaults/配置/过滤器读取，并证明它真正到达消费者。

## 31.1 两条参数通道

```text
标准阈值：
  extendParams.threshold
    → AlarmRule.threshold: HashMap<String, f32>
      → threshold_filter / multicrop / 自定义过滤器

自定义参数：
  extendParams.custom
    → AlarmRule.extra_rule: HashMap<String, Value>
      → 自定义过滤器按自己的键读取
```

**不要把标准阈值挪进 `custom`。** 平台表单、`threshold_filter`、Schema/defaults 都依赖 `threshold` 字段。

**也不要把业务参数塞进 `threshold`。** 它不是分数，语义会混乱。

## 31.2 一个正确工作的例子：清洗时长

Schema：

```json
"custom": {
  "type": "object",
  "properties": {
    "UNCLEANED_CAR": {
      "type": "object",
      "properties": {
        "wash_time_thres": {
          "type": "number",
          "default": 5,
          "description": "入口至出口之间累计的有效喷淋时间下限（秒）"
        }
      }
    }
  }
}
```

布控：

```json
"custom": {"UNCLEANED_CAR": {"wash_time_thres": 5}}
```

过滤器：

```rust
let wash_time_thr = rule.extra_rule
    .get(&event_type)                 // "UNCLEANED_CAR"
    .and_then(|x| x.get("wash_time_thres"))
    .and_then(|x| x.as_f64())
    .unwrap_or(2.0);
```

三层键一致：

```text
custom.UNCLEANED_CAR.wash_time_thres
rule.extra_rule["UNCLEANED_CAR"]["wash_time_thres"]
```

> **证据（源码已证实）**：`scripts/generate_bw10_assets.py` 生成该 custom；`sample/bw10/video/uncleaned_car.json` 的 `custom.UNCLEANED_CAR.wash_time_thres`；`src/filters/template_relation_filter.rs` 的读取逻辑。

## 31.3 一个键名不一致的例子

`src/filters/opened_mucktruck_filter.rs`：

```rust
let tarpaulin_coverage_thres = rule.extra_rule
    .get("uncoveredGround")
    .and_then(|x| x.get("expectedCoveredRatio"))
    .and_then(|x| x.as_f64())
    .unwrap_or(0.5f64) as f32;
```

它读取：

```text
extra_rule["uncoveredGround"]["expectedCoveredRatio"]
```

但 `sample/mc40/uncovered_ground.json` 发送：

```json
"custom": {
  "UNCOVERED_GROUND": {
    "tarpaulin_coverage_thres": 0.3
  }
}
```

键名有两处不同：

- 外层：`uncoveredGround` vs `UNCOVERED_GROUND`。
- 内层：`expectedCoveredRatio` vs `tarpaulin_coverage_thres`。

按过滤器实现，样例里的 0.3 **不会**进入 `expectedCoveredRatio` 分支，实际会回退默认 0.5。除非运行时还有一层未发现的适配；当前源码与样例之间没有证据。

而 Schema 里描述的是：

```text
custom.uncoveredGround.expectedCoveredRatio
```

也就是说：Schema、过滤器、sample 三者中，sample 与另外两者不一致。

**这是“配置能提交、运行时静默用默认值”的典型。** 不要只看 Schema 或 sample 之一；要把三层放在一起核对。

> **证据（源码已证实）**：`src/filters/opened_mucktruck_filter.rs`；`sample/mc40/uncovered_ground.json`；`specs/v3.0.0/mc40/assets/video/inputs/uncovered_ground_in.schema.json`（grep `uncoveredGround/expectedCoveredRatio`）。运行时是否另有适配未验证。

## 31.4 动态布控如何更新

平台可以按流更新 `customSettings`：

```text
AlarmV2::on_alarm_update
  → DynamicAlarmConfigs::update
    → 替换规则
      → 调用过滤器的 reset()（若实现）
```

含义：

- 更新后，旧的 track/ROI 状态可能被清空或保留，取决于实现。
- 新规则立即生效，不需要重启服务。
- 但镜像/配置文件本身没有变，只是运行时实例变了。

**排障时要区分：**

- 代码/镜像里的默认配置；
- 平台当前下发的布控实例。

日志/接口看到的是哪一个，必须确认。

> **证据（源码已证实）**：`pplcore-rs / src/utils/dynamic_options.rs :: DynamicAlarmConfigs` 的 `update/reset` 路径；`AlarmV2` 的热更新入口。

## 31.5 自定义参数的设计流程

```text
1. 明确参数语义：分数/时间/比例/枚举
2. 选择通道：
   分数阈值 → extendParams.threshold
   业务参数 → extendParams.custom
3. 设计键路径：event → param（或固定 group → param）
4. Schema/defaults/sample 同步
5. 过滤器读取 extra_rule，提供默认值
6. 生成器/打包包含 Schema
7. 正负例验证，记录旧值/新值
```

### 键路径的两种风格

- **按事件**：`custom.UNCLEANED_CAR.wash_time_thres`，过滤器 `extra_rule.get(event)`。
- **固定组**：`custom.uncoveredGround.expectedCoveredRatio`，过滤器 `extra_rule.get("uncoveredGround")`。

两种都能用，但**必须与过滤器实现一致**。不要一半按事件、一半固定组。

## 31.6 默认值策略

```rust
.unwrap_or(2.0)
```

默认值应该：

- 与 Schema `default` 一致；
- 与 `defaults.json` 一致；
- 在文档中说明；
- 不依赖“用户一定会填”。

**默认值不一致会导致“样例能跑、线上不跑”。**

## 31.7 验证参数是否到达消费者

最直接的方法：在过滤器里打日志/describe：

```rust
log::debug!("extra_rule={:?}", rule.extra_rule);
log::debug!("event={}, wash_time_thr={}", event_type, wash_time_thr);
```

或用 describe 把关键值写进 `item_filter_status`/`item_metas`。

然后：

```bash
RUST_LOG=debug ...
```

检查日志中的实际值，而不是配置文件里的值。

## 31.8 常见错误

| 错误 | 后果 |
| --- | --- |
| 把业务参数放进 `threshold` | `threshold_filter` 当分数比较，行为错 |
| key 大小写/下划线不一致 | 静默回退默认值 |
| 外层用事件名，过滤器用固定组 | 读不到 |
| Schema 有、sample 没有 | 测试不覆盖 |
| sample 有、过滤器没有 | 测试通过但实际不生效 |
| 动态更新后状态未 reset | 旧状态污染新规则 |
| 默认值与 Schema/defaults 不一致 | 线上线下行为不同 |

## 31.9 检查清单

```text
[ ] 参数在正确通道（threshold/custom）
[ ] Schema/defaults/sample/过滤器键路径一致
[ ] 默认值一致
[ ] 过滤器读 extra_rule 的实际键
[ ] 动态更新会 reset 状态
[ ] 日志/describe 能看到实际值
[ ] 正负例验证
```

## 本章检查清单

- [ ] 能区分 `threshold` 与 `custom` 两条通道。
- [ ] 能复述清洗时长的三层键。
- [ ] 能指出 `uncoveredGround` 样例/过滤器的不一致。
- [ ] 知道动态布控会替换规则。
- [ ] 能用日志证明参数到达消费者。

## 练习

1. **概念题**：为什么业务时间参数不能放进 `extendParams.threshold`？
2. **源码追踪题**：在 `opened_mucktruck_filter.rs` 与 sample 中逐字比较 custom 键。
3. **实操题**：为一个“停留 10 秒”参数设计 Schema/defaults/sample/过滤器读取。
4. **故障诊断题**：平台填了 0.3，日志显示过滤器用 0.5。列出至少四条原因。

## 与下一章的关系

有些事件没有目标框，甚至“没有目标”才是报警。下一章讲帧级报警与缺失类算法。
