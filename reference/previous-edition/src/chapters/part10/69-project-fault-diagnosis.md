# 项目七 对一个故障做证据驱动排查

> **项目目标**：修复“修改阈值后测试无变化”的故障，并给出完整证据链。附加任务：解释 MC40 裸土样例的 custom 参数为何可能被忽略。

> 此处旧 tag 是历史排障练习；当前已有 verified 固定配置。先测最终 -a 覆盖，不能预设今天仍跑旧镜像。

## 项目需求

现象：

```text
修改皮肤阈值/骨骼 clone 后，
make test-bw10-video 结果与之前完全一致。
```

要求：

1. 找到首个因果原因；
2. 给出最小修复；
3. 用原命令回归；
4. 区分“运行成功”和“业务通过”；
5. 记录未验证项。

## 设计依据（证据）

### 历史证据 A：初稿测试 YAML 指向旧 tag

```text
tests/pplinf.bw10.video.yaml:
  image: ...:3.0.0-A01.81bc37a0.build20261207170409

dist 当前 tag:
  ...:3.0.0-A01.49e5ac1e.build20261207174512
```

`image_pull_policy: Always` 不能改变 tag。

### 证据 B：工作区有未提交修改

```text
ppls/v3.0.0/building_bw10.graph.py: parallelism 4 → 1
ppls/v3.0.0/bw10/building_all.toml: cloned 4 → 1
```

旧镜像基于 `81bc37a0`，不包含工作区修改。

### 证据 C：配置可能被布控覆盖

即使镜像新，布控 `extendParams.threshold` 也可能覆盖默认值。

## 改动范围

```text
tests/pplinf.bw10.image.yaml   image → 当前 dist tag（或重新打包的新 tag）
tests/pplinf.bw10.video.yaml   image → 同上
（如重新打包）dist/ 新 tag
```

不改业务代码。

## 实施步骤

### 1. 记录精确命令

```bash
pwd
git rev-parse HEAD
git status --short
cat dist/.../image/<tag-file>
rg -n '^image:' tests/pplinf.bw10.*.yaml
```

### 2. 确认镜像身份

```text
测试 YAML tag != dist tag → 证据链断点
```

### 3. 更新 tag

把两个 YAML 的 `image` 改成当前要验证的 tag。

### 4. 重跑

```bash
make test-bw10-video IMAGE=<tag>
echo "exit=$?"
```

### 5. 读日志

```bash
find dist/test -type f -name '*.log' -printf '%T@ %p\n' | sort -nr | head
rg -n -i -C 8 'panicked|missing field|not found|failed' dist/test -g '*.log'
```

### 6. 检查业务层

- 帧数/检测数；
- describe 的阈值；
- event^^target；
- 正例是否出现；
- 零报警是否素材问题。

### 7. 回归

用同一命令、同一 tag、同一素材，确认结果与证据一致。

## 附加任务：MC40 custom 键不一致

`src/filters/opened_mucktruck_filter.rs` 读：

```text
extra_rule["uncoveredGround"]["expectedCoveredRatio"]
```

`sample/mc40/uncovered_ground.json` 发：

```json
"custom": {"UNCOVERED_GROUND": {"tarpaulin_coverage_thres": 0.3}}
```

按过滤器实现，样例的 0.3 不会进入 `expectedCoveredRatio`，回退默认 0.5。

验证：

1. 在过滤器加日志打印 `extra_rule`；
2. 用样例跑；
3. 看实际阈值；
4. 若确认，统一 Schema/sample/过滤器键；
5. 回归。

**这是“配置能提交、运行时静默用默认值”的典型。**

## 证据

```text
[ ] git status/HEAD
[ ] dist tag
[ ] YAML image（修复前/后）
[ ] 重跑 exit code
[ ] server log 首个错误
[ ] 帧/检测/报警数
[ ] describe 阈值
[ ] custom 键日志（附加）
```

## 验收标准

- 测试 YAML 与镜像 tag 一致；
- 重跑结果能反映新修改；
- 若零报警，能分层解释；
- 附加任务能证明 custom 键是否被读取；
- 未验证项明确。

## 回归检查

```text
[ ] 图片/视频两个 YAML 都更新
[ ] 旧 tag 不再被引用
[ ] 新 tag 对应提交/工作区状态已记录
[ ] 业务结果与证据一致
[ ] 没有用旧结果冒充新结果
```

## 复盘问题

1. 为什么“命令 exit 0”不能证明修改生效？
2. `image_pull_policy: Always` 为什么救不了旧 tag？
3. 如何证明 describe 里的阈值来自新配置？
4. custom 键不一致时，为什么没有报错？
5. 如果重跑后仍无变化，下一条证据是什么？

## 交付物

- RCA 文档；
- 修复 diff；
- 重跑日志/结果；
- 分层验收表；
- 未验证项。
