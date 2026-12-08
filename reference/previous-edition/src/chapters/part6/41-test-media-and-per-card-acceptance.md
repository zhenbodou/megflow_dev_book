# 第 41 章 测试素材与逐卡验收

> **本章解决什么问题**：一张静态图循环 60 秒，只能用于有限的计时烟测，不能证明真实运动与完整时序业务；一张拼接图，不能证明所有卡在所有场景都有效。本章讲如何生成联合素材、如何逐卡验收、如何如实报告覆盖缺口。

> **前置知识**：第 40 章。  
> **完成后你能**：设计视频/图片联合素材，建立“卡片→片段/区域→布控→预期→实际”的覆盖表。

## 41.1 视频：60 秒联合素材

要求：

- 60 秒；
- 覆盖所有视频卡片；
- 每张卡的正例在不同时间段；
- 同时启用所有规则；
- 分辨率/FPS/编码/像素格式/片段时间边界可核查；
- runner 需要时提供 MPEG-TS。

本仓：

```text
sample/bw10/media/joint.mp4
  60s, 1280×768, 25fps, 1500 帧
joint.ts
  同一内容的 MPEG-TS
coverage.json
  分段来源/缺口/预期
```

分段：

```text
0–20s   皮肤
20–40s  车辆
40–60s  火焰（黑色占位）
```

生成脚本 `scripts/prepare_bw10_tests.py` 用 ffmpeg：

- 皮肤来源：相邻皮肤仓合成视频；
- 车辆来源：城管 BW10 视频；
- 火焰：无本地正例，黑屏占位；
- 拼接、转 TS、抽帧生成 `joint.jpg`。

> **证据（源码已证实）**：`scripts/prepare_bw10_tests.py`；`sample/bw10/media/coverage.json`；`docs/bw10-development.md` 的测试段落。

## 41.2 覆盖缺口必须写出来

`coverage.json`：

```json
{
  "uncovered_skin": {
    "gap": "Synthetic skin scene; positive detection not yet established",
    "expected": "unverified"
  },
  "uncleaned_car": {
    "gap": "City video contains vehicles; no labelled entry/exit and spray sequence",
    "expected": "unverified"
  },
  "fire": {
    "gap": "No local fire positive media; black placeholder, runtime smoke only",
    "expected": "unverified"
  }
}
```

含义：

- 皮肤：合成场景，已有单卡图片/视频报警记录；无标注数据效果评测。
- 车辆：有车，但没有标注的入口/出口/喷淋序列。
- 火焰：没有正例，只验证运行烟测。

**不能把这张联合素材当成三卡效果验收通过。** 它可以验证：

- 服务能启动；
- 推理能完成；
- 某些卡能触发；
- 流水线不崩溃。

不能验证：

- 每张卡的正例召回；
- 时序动作正确；
- 准确率。

## 41.3 图片：一张联合图

要求：

- 一张图覆盖所有图片卡片场景；
- 保留来源/处理说明；
- 模型看到的目标尺度/颜色/位置合理；
- 拼接后重新核对 ROI 坐标；
- 输出预览与各卡区域。

本仓 `joint.jpg` 是 1920×384 横向拼接：

```text
0–640     皮肤
640–1280  车辆
1280–1920 火焰
```

每段有 24px 标题栏。

**拼接会改变坐标。** 布控 ROI 必须按拼接后的坐标重写；不能直接复用单图坐标。

## 41.4 联合素材的互斥问题

- 若另行复用无人火焰规则，联合图的人可能抑制该规则；当前工地 FIRE 不应因有人而被抑制。
- 车辆的入口/出口序列无法在一张图里表达。
- 皮肤正例与火焰正例可能互相干扰。

处理：

1. 保留联合素材；
2. 补充专项用例；
3. 明确联合素材未覆盖项；
4. 不声称全部通过。

## 41.5 逐卡验收表

| 卡片 | 模式 | 片段/区域 | 布控 | 预期 | 实际 | 判定 |
| --- | --- | --- | --- | --- | --- | --- |
| 皮肤 | video | 0–20s | `uncovered_skin.json` | 正例触发 | 待测 | 未测 |
| 车辆 | video | 20–40s | `uncleaned_car.json` | 入口/出口后触发 | 待测 | 未测 |
| 火焰 | video | 40–60s | `fire.json` | 火焰正例触发（有/无人员分别测） | 待测 | 未测 |
| 皮肤 | image | 0–640 | `all.json` | 单帧触发 | 待测 | 未测 |
| 车辆 | image | 640–1280 | `all.json` | `clean.no` 触发 | 待测 | 未测 |
| 火焰 | image | 1280–1920 | `all.json` | 火焰正例触发（有/无人员分别测） | 待测 | 未测 |

“实际”必须来自本次镜像的运行结果，不是旧结果/推测。

## 41.6 测试命令

```bash
# 更新 YAML 的 image 为本次 tag
make test-bw10-image IMAGE=<new-image>
make test-bw10-video IMAGE=<new-image>
```

初稿 YAML 默认 tag 较旧；当前默认可为 PLACEHOLDER，且已有 verified 固定配置。可更新副本的 `image`，或使用 Makefile 的 `IMAGE` 参数，经 `pplinf -a` 覆盖。两条路径均须保存最终有效配置，不能只记录 YAML 的旧默认值。

## 41.7 判定分层

```text
A1 构建成功（打包 exit 0、实际产物存在）
A2 服务启动成功
A3 推理完成（帧数/输出）
A4 每卡预期行为通过
A5 算法效果评测（需要真值）
```

**A1-A3 不等于 A4；A4 不等于 A5。**

## 41.8 素材元数据检查

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames,pix_fmt \
  -of json sample/bw10/media/joint.mp4
```

检查：

- 时长 60s；
- 分辨率 1280×768；
- 25fps；
- 1500 帧；
- 编码/像素格式；
- TS 可读。

## 41.9 常见错误

| 错误 | 后果 |
| --- | --- |
| 单图循环当视频 | 时序算法未验证 |
| 联合图坐标未重算 | ROI 错位 |
| 把旧人员抑制规则混入当前 FIRE | 有人正例被错误抑制 |
| 车辆无入口/出口 | 清洗计时不触发 |
| 用合成素材宣称准确率 | 证据不成立 |
| 旧镜像跑新素材 | 结论无效 |

## 本章检查清单

- [ ] 能说出联合视频的时长/分辨率/帧数。
- [ ] 能列出三个覆盖缺口。
- [ ] 知道联合图坐标要重算。
- [ ] 能建立逐卡验收表。
- [ ] 能区分 A1-A5。

## 练习

1. **概念题**：为什么“一张图循环 60 秒”不能验证时长/冷却？
2. **源码追踪题**：阅读 `prepare_bw10_tests.py`，列出每段素材来源。
3. **实操题**：用 ffprobe 校验 `joint.mp4` 的元数据。
4. **故障诊断题**：联合视频里皮肤触发、火焰不触发，列出至少五条原因（含素材/布控/过滤）。

## 与下一章的关系

测试结果要变成可交接的证据。下一章讲交付记录：镜像、日志、结果、覆盖缺口与未验证项。
