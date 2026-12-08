# 项目六 完成图片/视频能力的打包与逐卡验收

> **项目目标**：为 BW10 三卡完成一次真实打包与逐卡验收：镜像身份、配置、日志、结果、可视化、覆盖缺口全部可追溯。

## 项目需求

- 打包 `specs/v3.0.0/bw10/project.toml`；
- 图片与视频两套测试；
- 60 秒联合视频 + 联合图片 + 单卡用例；
- 逐卡通过/失败/未测；
- 记录镜像 tag/digest、日志、结果、缺口。

## 设计依据

- `tests/pplinf.bw10.{image,video}.yaml` 已有任务结构；
- `sample/bw10/media/joint.{mp4,ts,jpg}` 已存在；
- `coverage.json` 明确三卡缺口；
- `algo.yaml` 声明 IMAGE/VIDEO 两种 ability；
- 使用 verified 固定配置，或以 IMAGE/-a 覆盖普通模板，并保存最终有效配置。

## 改动范围

```text
tests/pplinf.bw10.image.yaml   image → 本次 tag
tests/pplinf.bw10.video.yaml   image → 本次 tag
（可选）布控副本/专项用例
交付记录
```

不改业务代码/模型。

## 实施步骤

### 1. 构建

```bash
make init-bw10
make schema-bw10
make graph-bw10
python3 scripts/check_bw10.py
cargo fmt --check
cargo check --locked --features python
cargo test --locked --lib
make pack-bw10
```

记录：

```text
命令、时间、exit code、镜像 tag、包路径
```

### 2. 更新测试 tag

从 `dist/.../image/` 读取完整 tag，写入两个 YAML 的 `image`。

### 3. 校验素材

```bash
ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate,nb_frames \
  -of json sample/bw10/media/joint.mp4
```

确认 60s/1280×768/25fps/1500 帧。

### 4. 运行图片测试

```bash
make test-bw10-image IMAGE=<tag>
```

检查：

```text
exit code
server log 首个错误
帧/检测/报警数
joint.jpg 各区域
单卡用例
```

### 5. 运行视频测试

```bash
make test-bw10-video IMAGE=<tag>
```

检查：

```text
流创建/解码
各时间段
报警帧/目标/分数
```

### 6. 逐卡判定

| 卡片 | 模式 | 素材 | 预期 | 实际 | 判定 |
| --- | --- | --- | --- | --- | --- |
| 皮肤 | image/video | 0–20s / 0–640 | 正例触发 | 待填 | 待填 |
| 车辆 | image/video | 20–40s / 640–1280 | 入口/出口/clean.no | 待填 | 待填 |
| 火焰 | image/video | 40–60s / 1280–1920 | 纯火焰 | 待填 | 待填 |

**未测写“未测”，不要写 0 通过。**

### 7. 记录缺口

引用 `coverage.json`：

```text
皮肤：合成场景已有触发，代表性标注数据效果未评估
车辆：无标注入口/出口/喷淋
火焰：无本地正例，黑屏占位
```

## 证据

```text
[ ] 构建命令/exit/时间
[ ] 镜像 tag（完整）
[ ] digest（可获取）
[ ] 测试 YAML 指向新 tag
[ ] 日志路径
[ ] 结果 JSON/可视化
[ ] 逐卡表
[ ] 素材元数据
[ ] 缺口/未验证
```

## 验收标准

- 构建 exit 0，产物存在；
- 服务启动，日志无首个致命错误；
- 推理完成（帧数/输出）；
- 每卡有明确判定；
- 最终有效配置使用本次镜像，不再误用旧默认值；
- 缺口如实记录；
- 未执行项明确。

## 回归检查

```text
[ ] 图片/视频任务都跑
[ ] 联合素材与单卡素材都跑
[ ] 其他卡未被新配置影响
[ ] 镜像 tag 与 algo.release.yaml 一致
[ ] 交付记录可复现
```

## 复盘问题

1. 为什么构建成功不等于逐卡通过？
2. 联合素材能证明什么/不能证明什么？
3. 车辆卡为什么需要入口/出口序列？
4. 火焰联合图里有人会怎样？
5. 旧 tag 会如何污染结论？

## 交付物

- 镜像 tag/digest；
- pplinf 配置；
- 素材/布控；
- 日志/结果/可视化；
- 逐卡表；
- 未验证项与补齐方法。

本项目步骤是读者执行清单。复审核查了已有 8 用例烟测记录，并没有重跑本项目，详见附录 N。
