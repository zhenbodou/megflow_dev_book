# 项目二 修改阈值并证明参数到达消费者

> **项目目标**：把皮肤视频卡的报警阈值从 0.5 调整到 0.45，并证明：配置改了、生成物改了、运行时真的用了 0.45，而不是被布控/默认值覆盖。

## 项目需求

- 只改这一个阈值；
- 不改变模型/过滤链/其他卡；
- 给出改动文件、生成物、镜像、测试与证据；
- 如果无法设备验证，明确说明。

## 设计依据

皮肤卡的报警阈值有两个来源：

```text
multicrop_threshold_filter.default_thr = 0.5
rule.threshold["UNCOVERED_SKIN"]（布控，可覆盖）
```

所以“改阈值”至少要决定：

1. 改默认值（配置/ Schema/sample）；
2. 还是改布控实例；
3. 还是两者都改。

本项目改**默认值**，并在测试布控里设 0.45，确保消费。

## 改动范围

```text
defaults.json
  video.UNCOVERED_SKIN.thresholds.UNCOVERED_SKIN: 0.5 → 0.45

configs/v3.0.0/bw10/video/uncovered_skin.json
  multicrop_threshold_filter.params.default_thr: 0.5 → 0.45

（可选）图片配置？本项目只改视频，图片保持不变。

生成物：
  specs/.../assets/video/inputs/uncovered_skin_in.schema.json（默认值/描述）
  sample/bw10/video/uncovered_skin.json（threshold 0.45）
  sample/bw10/video/all.json（若生成器重写）

测试：
  使用一个把 threshold 设为 0.45 的布控副本。
```

**不改**：

- `param.json` 的 0.3；
- `skeleton_point_thr` 0.5；
- `attr_exclude_scores` 0.9；
- 模型/过滤链顺序。

## 实施步骤

### 1. 改源

编辑 `defaults.json` 与视频报警配置。

### 2. 重新生成

```bash
python3 scripts/generate_bw10_assets.py
```

检查 diff：只应有该卡阈值/描述变化。

### 3. 编图

```bash
make graph-bw10
```

如果生成器只传 `event_config_path`，图内容可能不变；确认 `event_config_path` 仍存在。

### 4. 静态检查

```bash
python3 scripts/check_bw10.py
python3 scripts/check_layout.py
cargo fmt --check
```

### 5. 准备布控副本

复制 `sample/bw10/video/uncovered_skin.json`，把：

```json
"threshold": {"UNCOVERED_SKIN": 0.45}
```

### 6. 打包/测试（若授权）

```bash
make pack-bw10
# 更新 tests/pplinf.bw10.video.yaml 的 image 为新 tag
make test-bw10-video IMAGE=<new-image>
```

## 证据

### 静态

```text
defaults.json diff
alarm config diff
schema default diff
sample threshold diff
check_bw10.py 输出
```

### 运行时

开 describe：

```bash
PPLCORE_RS_DESCRIBE=1 RUST_LOG=debug ...
```

期望：

```text
multicrop_threshold_filter  PASS/DROP reduced=... thr=0.4500
```

如果日志仍是 0.5000，说明：

- 跑的是旧镜像；
- 布控覆盖了；
- 改错了过滤器/键；
- 配置未进镜像。

### 对比

用同一素材、同一布控，只改阈值，记录报警数/分数分布。

## 验收标准

- `defaults`/Schema/sample/config 四处一致（0.45）；
- describe/日志显示 0.45；
- 正例/负例结果符合预期；
- 其他卡阈值未变；
- 镜像 tag 已更新并记录；
- 未设备验证则明确标注。

## 回归检查

```text
[ ] git diff 只涉及预期文件
[ ] 其他卡 threshold 未变
[ ] 生成物与源一致
[ ] check_bw10/check_layout 通过
[ ] cargo fmt 通过
[ ] 旧镜像/新镜像 tag 区分
```

## 复盘问题

1. 为什么只改 `defaults.json` 可能不够？
2. 布控阈值与默认阈值的优先级由谁决定？
3. 如果 describe 里阈值是 0.5，最可能的原因是什么？
4. 图片卡是否也应改？为什么？
5. 这次改动需要重新打包吗？为什么？

## 交付物

- 改动 diff；
- 生成物 diff；
- 静态检查输出；
- 运行时 describe/日志（若执行）；
- 新旧阈值对比表；
- 未验证项。
