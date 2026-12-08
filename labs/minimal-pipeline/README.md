# 最小教学流水线（TEACHING SIMULATION）

这个 Lab 用一个纯 Python 模拟器演示 MegFlow/AlarmV2 的关键语义：

- `Envelope` 的路由元数据；
- 共享 `Frame`/`Item` 结果；
- IoU 跟踪分配 `track_id`；
- 报警过滤链的顺序与 `retain` 语义；
- ROI、mask、时长、冷却、静态误检、属性阈值；
- `describe` 输出每个候选的 PASS/DROP 证据。

## 边界

**这不是 MegFlow，也不是 pplcore-rs 的复刻。** 它不实现 Actor 调度、有界通道、Rust 锁、MPP、AVRS、Glider、模型推理。它只实现本书要讲解的过滤语义，用于在没有设备/模型时做离线练习。

模拟器的行为与真实实现的差异会在正文中标注。真实行为以以下源码为准：

- `pplcore-rs/src/general_alarm_v2/v2/filters/`
- `megflow-building-std/src/filters/`
- `megflow-building-std/configs/v3.0.0/bw10/`

## 运行

```bash
cd labs/minimal-pipeline
python3 run_lab.py --config cards/teaching_skin.json \
  --rule rules/teaching_skin_rule.json \
  --scenario scenarios/skin_video.json --describe
```

其他场景：

```bash
python3 run_lab.py --config cards/teaching_fire.json \
  --rule rules/teaching_fire_rule.json \
  --scenario scenarios/fire_video.json --describe

python3 run_lab.py --config cards/teaching_skin_image.json \
  --rule rules/teaching_skin_rule.json \
  --scenario scenarios/skin_image.json
```

测试：

```bash
python3 -m unittest -v test_sim.py
```

## 文件

```text
megflow_sim.py     消息、过滤器、AlarmV2、跟踪器、Pipeline
run_lab.py         命令行入口
cards/             简化后的报警配置（不是运行配置）
rules/             简化后的布控规则
scenarios/         合成帧序列（不是真实素材）
test_sim.py        语义测试
```

所有 JSON 都带 `"_teaching_simulation": true`，防止被误当成真实配置。
