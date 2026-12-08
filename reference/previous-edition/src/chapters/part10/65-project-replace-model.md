# 项目三 替换模型并验证完整契约

> **项目目标**：把 BW10 骨骼关键点模型从 batch8 替换为 batch32，完成从 S3/repacker 到镜像/测试的完整验证。项目可基于当前仓库副本执行，不改主线工作区。

## 项目需求

- 新模型：`20261130/bw10-bs32`；
- batch 8 → 32；
- 输入仍 NCHW 384×384；
- 输出 30 点映射不变；
- param 默认关键点阈值 0.3 → 0.2；
- 下游 `skeleton_point_thr` 仍 0.5；
- 重新生成/打包/测试。

## 设计依据

`docs/bw10-development.md` 记录了这次替换。四者必须同步：

```text
模型文件
param.json
生成 TOML
镜像
```

只改前三者之一，都会“看起来换了但没换”。

## 改动范围

```text
repacker.toml
  skeleton_skin 的三个 S3 path（param + mxr + mxr_info）

models/bw10/skeleton_skin/
  param.json（batch 32、阈值 0.2）
  convert_res/<new-id>/convert_net.mxr
  convert_res/<new-id>/convert_net_mxr_info.json

生成物：
  ppls/v3.0.0/bw10/building_all.toml
    batch_size 32
    model_path 新路径

镜像：
  重新打包，更新 tests/pplinf.*.yaml
```

**不改**：

- 生成器的 `skeleton_point_thr=0.5`；
- 报警配置；
- 其他模型。

## 实施步骤

### 1. 只读审计

```bash
python3 examples/model_audit/audit_model.py models/bw10/skeleton_skin
```

记录：

```text
param_sha256
binary sha256
input shape/batch/layout
output mapping
anchor（无）
postprocess 阈值
model_type
```

### 2. 更新 repacker

三条 S3 path 指向 `20261130/bw10-bs32/`。

### 3. 安装

```bash
make init-bw10
```

确认文件与哈希。

### 4. 生成图 diff

```bash
cp ppls/v3.0.0/bw10/building_all.toml /tmp/before.toml
make graph-bw10
diff -u /tmp/before.toml ppls/v3.0.0/bw10/building_all.toml
```

核对：

```text
batch_size 8 → 32
model_path 旧 → 新
score_thresh 仍 0.0
outputs/mapping 不变
cloned 不变（当前工作区为 1）
```

### 5. 静态检查

```bash
python3 scripts/check_bw10.py
python3 scripts/check_layout.py
cargo fmt --check
cargo check --locked --features python
cargo test --locked --lib
```

### 6. 打包

```bash
make pack-bw10
```

记录新 tag。

### 7. 测试

```bash
make test-bw10-image IMAGE=<new-image>
make test-bw10-video IMAGE=<new-image>
```

逐卡核对；至少皮肤卡应有正例/未验证说明。

## 证据

```text
[ ] 新模型 param_sha256
[ ] 二进制 sha256
[ ] param.json 的 batch/input/output
[ ] repacker diff
[ ] 生成图 diff
[ ] check_bw10 输出
[ ] 新镜像 tag
[ ] pplinf YAML tag
[ ] 测试日志/结果
[ ] 旧模型/旧镜像对比
```

## 验收标准

- 生成图 `batch_size=32`、`model_path` 新；
- 输出映射 30 点不变；
- 旧模型文件不再被引用；
- 镜像包含新文件；
- 测试跑的是新 tag；
- 皮肤卡行为符合预期（或明确未测）；
- 其他卡未回归。

## 回归检查

```text
[ ] 其他模型 model_path/model_type 未变
[ ] 其他卡阈值/过滤链未变
[ ] 旧 batch8 路径全仓无引用（除历史文档）
[ ] 镜像 tag/测试 tag 一致
[ ] 旧镜像仍可回溯
```

## 复盘问题

1. 为什么只改 `param.json` 不够？
2. 生成图里 `score_thresh=0.0` 与 param 的 0.2 如何解释？
3. 如果新模型输出点顺序变了，下游会怎样？
4. 如果测试仍跑旧 tag，如何证明？
5. 这次替换需要改 `skeleton_point_thr` 吗？为什么？

## 交付物

- 审计记录；
- repacker/param/生成图 diff；
- 静态检查输出；
- 新镜像 tag；
- 测试结果/未验证项；
- 回归表。
