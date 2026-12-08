# 第 11 章 实验：搭建可运行的教学流水线

> **本章解决什么问题**：只读代码很难看懂“候选对象在过滤链里如何被逐个保留/丢弃”。本章用一个明确标注为**教学模拟**的 Python 流水线，把 Envelope、帧结果、跟踪、阈值、ROI、时长、冷却和 describe 跑起来。

> **前置知识**：第 7—10 章。  
> **完成后你能**：运行 `labs/minimal-pipeline`，解释每一帧为什么报警或不报警，并把模拟语义映射回真实 Rust 实现。

> **版本边界**：本章火焰模拟器演示明厨亮灶的“有人抑制”规则，阈值 0.86 是教学参数。
> 当前工地仓已经改为纯火焰 FIRE、报警默认 0.68145，不使用该抑制过滤器。
> 模拟实验结果不能作为当前卡片行为证明。

## 11.1 实验文件

```text
labs/minimal-pipeline/
  megflow_sim.py        消息/过滤器/AlarmV2/跟踪器/Pipeline
  run_lab.py            命令行入口
  cards/                简化报警配置（teaching_skin/fire/image）
  rules/                简化布控规则
  scenarios/            合成帧序列
  test_sim.py           8 个语义测试
  README.md             边界与运行说明
```

所有 JSON 带 `"_teaching_simulation": true`。这不是 MegFlow，也不是 pplcore-rs 的复刻；它只实现本书要讲解的过滤语义。

## 11.2 运行皮肤视频

```bash
# 工作目录：<book-root>/labs/minimal-pipeline
python3 run_lab.py \
  --config cards/teaching_skin.json \
  --rule rules/teaching_skin_rule.json \
  --scenario scenarios/skin_video.json --describe
```

**真实执行结果**（2026-12-08，Python 3.10.6）：

```text
[describe] event=UNCOVERED_SKIN target=PERSON frame=0
    candidate item=0 category=body score=0.92 track=1
      itemresult_filter                          PASS
      rect_size_filter                           PASS
      mask_filter                                PASS
      multicrop_threshold_filter                 DROP reduced=0.4000 thr=0.5000
[describe] event=UNCOVERED_SKIN target=PERSON frame=1
    candidate item=0 category=body score=0.92 track=1
      itemresult_filter                          PASS
      rect_size_filter                           PASS
      mask_filter                                PASS
      multicrop_threshold_filter                 PASS reduced=0.9100 thr=0.5000
      roi_filter                                 PASS
      window_duration_filter                     DROP age=0.00s duration=1.00s
[describe] event=UNCOVERED_SKIN target=PERSON frame=2
      window_duration_filter                     DROP age=0.50s duration=1.00s
[describe] event=UNCOVERED_SKIN target=PERSON frame=3
      window_duration_filter                     PASS age=1.00s duration=1.00s
      cooldown_filter                            PASS last=None cooldown=2.00s
...
frames=10 processed=10 alarms=2
ALARM frame=3 item=0 category=body track=1 score=0.92
ALARM frame=9 item=0 category=body track=1 score=0.92
```

> **这是教学模拟的真实输出**，不是 MegFlow 运行结果。它证明模拟器按预期工作，不证明真实仓库在设备上的行为。

## 11.3 逐帧解释

| 帧 | 属性最高分 | 阈值 0.5 | 时长 1.0s | 冷却 2.0s | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 0.40 | 丢弃 | — | — | 不报警 |
| 1 | 0.91 | 通过 | 首次记录，age=0 | — | 不报警 |
| 2 | 0.90 | 通过 | age=0.5 | — | 不报警 |
| 3 | 0.90 | 通过 | age=1.0 | 无历史 | **报警** |
| 4 | 0.90 | 通过 | — | 距上次 0.5s | 冷却丢弃 |
| 5 | 0.90 | 通过 | — | 距上次 1.0s | 冷却丢弃 |
| 6 | 0.90 | 通过 | — | 距上次 1.5s | 冷却丢弃 |
| 7 | 0.40 | 丢弃 | — | — | 不报警 |
| 8 | 0.99（vehicle） | — | — | — | `itemresult_filter` 先丢弃 |
| 9 | 0.93 | 通过 | 已满足 | 距上次 3.0s | **报警** |

三个容易误解的点：

1. **时长从“通过前置过滤”的帧开始算，不是从第一次检测到开始算。** 第 0 帧属性不达标，`window_duration_filter` 根本没看到它；第 1 帧才记录 `first_seen`。
2. **冷却按 `(event, track)` 记时。** 同一人换 `track_id` 后会重新计时；不同事件互不影响。
3. **`itemresult_filter` 在属性过滤之前。** 车辆即使有 0.99 的皮肤分，也不会进入皮肤报警链。

> **证据对照（源码已证实）**：真实 `multicrop_threshold_filter` 使用 `reduced_score > thr`（严格大于），并把 `multi_crop_reduced_score` 写入 `internal_info.item_metas`；参考仓 megflow-mclz 的 `flame_wo_human_filter` 在有人时 `item_results.clear()`；真实 `template_relation_filter`/`multicrop_threshold_filter` 都在 `src/filters/`，配置里的 `process_name` 与之字节匹配。

## 11.4 运行火焰视频

```bash
python3 run_lab.py \
  --config cards/teaching_fire.json \
  --rule rules/teaching_fire_rule.json \
  --scenario scenarios/fire_video.json
```

**真实执行摘要**：

```text
frames=8 processed=8 alarms=5
报警帧：[0, 1, 3, 6, 7]
```

- 帧 2 分数 0.50 < 0.86，被 `threshold_filter` 丢弃。
- 帧 4、5 同时有 `body` 与 `fire`，`[megflow-mclz]flame_wo_human_filter` 清空候选。
- 帧 0、1、3、6、7 只有火焰，通过。

这说明本教学配置加入了“有人抑制”条件。当前工地 FIRE 没有该条件；是否报警仍受分数、ROI 和视频时序过滤约束。

## 11.5 图片与视频的差异

```bash
python3 run_lab.py \
  --config cards/teaching_skin_image.json \
  --rule rules/teaching_skin_rule.json \
  --scenario scenarios/skin_image.json
```

**真实执行摘要**：

```text
frames=1 processed=1 alarms=1
pipeline.tracking=False
filters 不含 window_duration_filter / cooldown_filter
```

图片配置没有跟踪器，也没有时序过滤器；同一张图只有“当前帧是否存在裸露皮肤”的语义。**不要把视频配置直接用于图片，也不要把单图结果当作时序能力已验证。**

## 11.6 describe：每个候选的证据

`--describe` 会为每个候选打印：

```text
[describe] event=... target=... frame=...
    candidate item=... category=... score=... track=...
      filter_name      PASS/DROP    detail
```

真实实现里，`PPLCORE_RS_DESCRIBE` 控制 `describe_filter`，`PPLCORE_STD_DESCRIBE` 控制标准节点/模型 describe。**必须在 `retain` 之前记录状态**，否则被丢弃的候选不会出现在证据里。

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/filters/mod.rs :: describe_filter` 写入 `item_filter_status`；`PPLCORE_RS_DESCRIBE` 在 `src/lib.rs` 用环境变量初始化。真实过滤器示例见 `src/filters/template_relation_filter.rs` 的 describe 分支。

## 11.7 测试：把语义变成断言

```bash
python3 -m unittest -v test_sim.py
```

**真实执行结果**：

```text
Ran 8 tests in 0.005s
OK
```

八个测试分别覆盖：

1. 皮肤视频的时长与冷却（报警帧 `[3, 9]`）。
2. multicrop 取最大分且严格大于阈值（0.91 通过，0.91 等于阈值丢弃）。
3. 车辆被 `itemresult_filter` 丢弃。
4. 图片卡无时序过滤器。
5. 火焰在有人时被抑制（报警帧 `[0,1,3,6,7]`）。
6. 事件/目标不匹配时零报警。
7. 未注册过滤器快速失败。
8. 多线段布控解析。

**测试通过只证明模拟器语义符合本书定义。** 真实过滤器的边界（NaN、无穷、track 结束清理、多 ROI 分支）仍以 Rust 源码与单测为准。

## 11.8 失败时先检查哪一层

| 现象 | 检查 |
| --- | --- |
| `KeyError: teaching registry has no filter` | 配置里的 `process_name` 是否在 `FILTER_REGISTRY` |
| 零报警 | 事件/目标是否匹配、阈值键、ROI、时长、冷却、类别 |
| 报警过多 | 冷却是否开启、track_id 是否稳定、阈值是否过低 |
| 图片时序仍生效 | 是否用了视频配置；图片配置应移除时序过滤器 |
| describe 没有输出 | 是否传了 `--describe`；真实环境是否设置了 describe 环境变量 |

## 本章检查清单

- [ ] 能运行皮肤、火焰、图片三个场景，并解释报警帧。
- [ ] 能说出时长从哪一帧开始计算。
- [ ] 能解释冷却的键是 `(event, track)`。
- [ ] 能用 describe 找到候选被哪个过滤器丢弃。
- [ ] 明确知道模拟通过 ≠ 真实设备通过。

## 练习

1. **概念题**：为什么第 0 帧属性 0.40 不会启动时长计时？
2. **源码追踪题**：把 `multicrop_threshold_filter` 的模拟实现与 `src/filters/multicrop_threshold_filter.rs` 逐行对照，列出差异。
3. **实操题**：修改 `teaching_skin_rule.json` 的 `duration` 为 2.0、`cooldownDuration` 为 4.0，预测并验证报警帧。
4. **故障诊断题**：把 `teaching_fire.json` 的 `human_category` 改成 `person`，火焰卡会怎样？为什么？

## 与下一章的关系

模拟器里的每个类都能在真实仓里找到对应实现。下一章做映射：从 `megflow_sim.py` 的 `Frame/Item/AlarmV2Sim` 走到 `flow-message`、`pplcore-rs`、`pplcore-std` 与 `src/`。
