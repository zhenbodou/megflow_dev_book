# 第 21 章 模型来源、哈希与替换流程

> **本章解决什么问题**：模型目录看起来都差不多，但“同名”不代表“同文件”，“同大小”不代表“同权重”。本章训练用 AIS revision、S3 路径、SHA256/MD5、`param.json` 差异和 Git 历史回答“这个模型从哪来”。

> **前置知识**：第 20 章。  
> **完成后你能**：为模型建立可复核的 provenance 记录，并在替换时保留完整契约。

## 21.1 三类来源

### AIS 模型/转换

`repacker.toml`：

```toml
[dependencies."models/bw10/hvc_det"]
ais = "http://?rawRevision=<raw-rev>&model=<model-id>&revision=<rev>&project=<project>&tenant=<tenant>"
```

各参数含义（以 AIS SDK 的实际解析为准）：

- `model`：模型 ID。
- `revision`：转换 revision。
- `rawRevision`：原始模型 revision。
- `project`/`tenant`：租户空间。

**下载到的 `param.json` 与二进制必须与图契约匹配。** 只看 URL 不能证明。

### S3 直链

```toml
[dependencies."models/bw10/skeleton_skin/param.json"]
path = "s3://<bucket>/<path>/param.json"

[dependencies."models/bw10/skeleton_skin/convert_res/<id>/convert_net.mxr"]
path = "s3://<bucket>/<path>/convert_net.mxr"
```

S3 路径可以精确到文件；适合“用户提供的二进制 + 配套参数”。

### 相邻仓复制

```toml
[dependencies."libs/bw10"]
path = "../megflow-city-std/libs/bw10"
link = false
```

`link=false` 表示复制；`link=true` 表示软链。**复制会带走一份快照，后续源仓变更不会自动同步。**

## 21.2 哈希：第一证据

```bash
# 工作目录：算法仓根
md5sum models/bw10/hvc_det/convert_res/*/convert_net.mxr
sha256sum models/bw10/hvc_det/convert_res/*/convert_net.mxr
```

`param.json` 声明 MD5：

```json
"files": [{"name": "convert_res/.../convert_net.mxr", "md5": "..."}]
```

`docs/bw10-model-provenance.json` 记录 SHA256：

```json
"models": {
  "hvc_det": {
    "param_sha256": "...",
    "files": {"convert_res/.../convert_net.mxr": "..."},
    "device": "BW10", "framework": "mxr",
    "model_type": "DetectorAnchorBase", "batch_size": 8
  }
}
```

三层证据：

1. `param.json` 的 MD5（仓内自校验）。
2. `provenance.json` 的 SHA256（交付记录）。
3. `repacker.lock` 的锁定来源（安装记录）。

**不要只比较文件名或大小。**

## 21.3 骨骼模型替换的真实案例

`docs/bw10-development.md` 记录：

```text
20261130/bw10-bs32/convert_res/ais_3mwgbtsaayinl1a80d4429zf1q2/convert_net.mxr
输入从 batch8 改为 batch32，仍为 NCHW、384×384
输出关键点映射保持一致
模型参数默认关键点阈值从 0.3 更新为 0.2
局部皮肤裁剪的 skeleton_point_thr 仍为 0.5
已有 20261207170409 镜像仍使用旧 batch8 模型，需重新打包才能应用替换
```

这个案例包含五个教训：

1. **batch 是模型契约**，不是只改目录名。
2. **param.json 与二进制要成对更新**；S3 两个路径都列在 repacker。
3. **阈值可能随模型更新**，但下游裁剪阈值可能保持不变。
4. **生成图要重新生成**，否则 `model_path/batch_size` 仍是旧的。
5. **镜像要重新打包**，否则测试仍跑旧模型。

## 21.4 模型替换的完整审计

在改任何文件前，先做只读审计：

```text
[ ] 新模型目录有 param.json + 二进制 + anchors
[ ] param.json 的 files[].md5 与实际文件一致
[ ] anchor 文件存在、MD5 一致
[ ] device/framework 与目标平台一致
[ ] model_type 在本仓有注册
[ ] inputs 的 shape/dtype/layout/batch 与模型一致
[ ] outputs 的 tensor_name/format/mapping/class_names 一致
[ ] score_norm/offset_norm/offset_reverse 一致
[ ] anchors 数量与特征层一致
[ ] postprocesses 的 NMS/score 阈值合理
[ ] 生成器会保留所有关键字段
[ ] 下游过滤器读取的 domain/category 不变
[ ] 镜像/包会包含新文件
```

审计脚本见 `examples/model_audit/audit_model.py`。它只读，不修改仓库。

## 21.5 生成图 diff

```bash
# 在副本或临时输出上生成，不污染工作区
cp ppls/v3.0.0/bw10/building_all.toml /tmp/before.toml
make graph-bw10
diff -u /tmp/before.toml ppls/v3.0.0/bw10/building_all.toml
```

重点 diff：

- `model_path`
- `model_type`
- `batch_size`
- `anchor` 路径
- `outputs`/`mapping`
- `bind_relations`
- `score_thresh`/`nms_thresh`
- `event_config_path`

**分析-only 请求**：把生成图输出到临时路径，不覆盖已提交 TOML。实现时再改源、再生成。

## 21.6 直接来源与更早祖先

```bash
git log --follow --oneline -- models/bw10/hvc_det/param.json
git log --follow --oneline -- models/bw10/hvc_det/convert_res/.../convert_net.mxr
```

- 二进制可能没有 Git 历史（LFS/忽略）。
- `--follow` 只能追文本文件的重命名。
- 复制检测 `git log -C --find-copies-harder` 可能找到跨文件复制。

**区分：**

- **直接来源**：本仓从哪个路径复制。
- **更深祖先**：那个路径又从哪来。

没有 Git 信息时如实说“无法从当前仓库证明”，不要编造作者/提交。

## 21.7 provenance 记录模板

```json
{
  "model": "<name>",
  "source": {
    "type": "ais|s3|local",
    "url_or_path": "<redacted>",
    "raw_revision": "...",
    "conversion_revision": "..."
  },
  "files": {
    "<relative_path>": {"sha256": "...", "size": 123}
  },
  "param_sha256": "...",
  "device": "BW10",
  "framework": "mxr",
  "model_type": "...",
  "batch_size": 32,
  "verified_at": "2026-12-08",
  "verified_by": "<role>",
  "notes": "..."
}
```

不要把 token、access key、签名 URL 写进记录。URL 中的模型 ID/revision 可以保留；凭据必须删除。

## 21.8 何时需要重新打包

| 变化 | 重新编图 | 重新打包 |
| --- | --- | --- |
| 换模型二进制 | 是（路径/批次可能变） | 是 |
| 改 `param.json` 阈值 | 是（若生成器嵌入） | 是 |
| 只改报警 JSON | 通常否 | 是（镜像内含配置） |
| 改 Rust Filler | 是（确保类型） | 是 |
| 只改测试 YAML | 否 | 否（但 tag 要对） |

**“重新编图”只更新 TOML，不更新镜像；“重新打包”才更新镜像。** 两者不能互相替代。

## 本章检查清单

- [ ] 能说出 AIS/S3/相邻仓三类来源的区别。
- [ ] 能用 MD5/SHA256 证明文件一致。
- [ ] 能复述骨骼 bs32 替换的五个教训。
- [ ] 能执行只读模型审计。
- [ ] 知道换模型后必须重新编图与打包。

## 练习

1. **概念题**：为什么 `param.json` 的 MD5 与 `provenance.json` 的 SHA256 都要保留？
2. **源码追踪题**：在 `repacker.toml` 中找出骨骼模型的三个 S3 依赖。
3. **实操题**：运行 `audit_model.py` 审计 `models/bw10/hvc_det`，记录结果。
4. **故障诊断题**：替换模型后检测结果完全没变，列出至少五条证据链断点。

## 与下一章的关系

来源与文件只是第一层；下一章进入后处理契约：同样的模型输出，如何被解释成框、分数和类别。
