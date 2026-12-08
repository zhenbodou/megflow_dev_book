# 第 26 章 替换模型后的完整验证

> **本章解决什么问题**：换模型不是“把新文件放进目录”。路径、哈希、batch、输入布局、输出映射、anchor、类别、阈值、绑定关系、生成图、镜像、测试，任何一项不对都会“看起来跑了但结果不对”。本章给出一套可复现的验收流程。

> **前置知识**：第 20—25 章。  
> **完成后你能**：独立完成一次模型替换，并给出证据链。

## 26.1 七个阶段

```text
1. 读旧契约
2. 审计新模型
3. 更新源（param/repacker/生成器）
4. 重新编图并 diff
5. 静态检查
6. 重新打包
7. 真实推理/逐卡验收
```

## 26.2 阶段 1：读旧契约

```text
[ ] 旧 param.json 的 model_type/framework/device
[ ] 输入 shape/dtype/layout/batch
[ ] 输出 tensor 名/格式/映射/类别
[ ] anchor 文件/数量
[ ] score_norm/offset_norm
[ ] postprocess 阈值/NMS
[ ] 下游过滤器读取的 domain/category
[ ] 生成 TOML 的实际参数
```

**不要只读 `param.json`。** 生成 TOML 可能覆盖了 `model_type`（如火焰）或 `score_thresh`（如关键点）。

## 26.3 阶段 2：审计新模型

```bash
# 工作目录：算法仓根
python3 examples/model_audit/audit_model.py models/bw10/skeleton_skin
```

检查：

- `param.json` 声明文件存在且 MD5 匹配；
- anchor 文件存在且 MD5 匹配；
- 输入 batch 与 shape 自洽；
- 输出映射偏移与二进制通道契约一致；检查重复、负值和越界，不能将所有模型一律要求从 0 连续；
- 类别名非空；
- 打印契约摘要供人工核对。

**哈希不一致就停。** 不要“先跑跑看”。

## 26.4 阶段 3：更新源

### 模型文件

- 放到 `models/<platform>/<model>/`。
- 保留原始 `param.json`（除非必须适配）。
- 更新 `repacker.toml` 的 AIS/S3 路径。
- 更新 `repacker.lock`（由 repacker 生成）。

### 生成器

如果 `model_type`/节点类型/输入尺寸需要变化：

```python
# 例：火焰自定义 Filler
params['model_type'] = 'BuildingBw10FireDetector'
```

如果只是换二进制且契约不变，生成器通常不用改。

### 配置/阈值

如果新模型的最佳阈值不同：

- 更新 `defaults.json`；
- 重新生成 Schema/sample；
- 更新报警配置的 `default_threshold`；
- 确认布控阈值。

**阈值变化是行为变化，要在交付记录里写旧值/新值。**

## 26.5 阶段 4：重新编图并 diff

```bash
cp ppls/v3.0.0/bw10/building_all.toml /tmp/before.toml
make graph-bw10
diff -u /tmp/before.toml ppls/v3.0.0/bw10/building_all.toml
```

必须核对：

| 字段 | 期望 |
| --- | --- |
| `model_path` | 指向新文件 |
| `model_type` | 与注册名一致 |
| `batch_size` | 与新模型容量一致 |
| `anchor` 路径 | 存在 |
| `outputs`/`mapping` | 与新输出一致 |
| `score_thresh`/`nms_thresh` | 与新契约一致 |
| `bind_relations` | 绑定模型必须保留 |
| `event_config_path` | 仍存在 |

**只改生成 TOML 不改 `param.json`，下次编图会丢。** 只改 `param.json` 不重新编图，运行时仍是旧值。

## 26.6 阶段 5：静态检查

```bash
python3 scripts/check_bw10.py
python3 scripts/check_layout.py
cargo fmt --check
cargo check --locked --features python
cargo test --locked --lib
```

本次在未替换模型的当前工作区实际执行：

```text
BW10 contract OK: 5 model MD5s, image/video graphs, 6 card schemas and rules
Layout OK: 2 graphs, package assets, model/config paths, JSON and Python syntax
```

替换模型后，`check_bw10.py` 会校验新的 MD5；如果失败，先修文件再继续。

## 26.7 阶段 6：重新打包

```bash
make pack-bw10
```

记录：

- 完整镜像 tag；
- 构建时间；
- 构建日志路径；
- 实际消费的 crate 版本（可能与 `Cargo.lock` 不同）。

**本次未执行打包。** 不要把已有 `dist/` 镜像当成新模型镜像。

## 26.8 阶段 7：真实推理与逐卡验收

```bash
# 更新 pplinf YAML 的 image 为本次 tag
make test-bw10-image IMAGE=<new-image>
make test-bw10-video IMAGE=<new-image>
```

验收分层：

1. 命令退出码 0；
2. 推理完成（帧数/检测数）；
3. 每张卡的正例触发；
4. 负例不误报；
5. 输出分数/类别/坐标符合预期；
6. 可视化与日志可追溯。

**零报警不是运行失败，但正例零报警不能判通过。**

## 26.9 骨骼 bs32 案例的完整证据链

```text
源：S3 20261130/bw10-bs32/
  param.json + convert_net.mxr + mxr_info
  ↓ repacker.toml 三条 path
models/bw10/skeleton_skin/
  batch 8 → 32
  输入仍 NCHW 384×384
  输出映射不变
  param 默认关键点阈值 0.3 → 0.2
  ↓ make graph-bw10
生成 TOML
  batch_size = 32
  model_path = 新 convert_res/.../convert_net.mxr
  score_thresh = 0.0（生成器行为）
  ↓
skeleton_point_thr 仍 0.5（下游裁剪）
  ↓
已有镜像 20261207170409 仍用旧 batch8
  → 必须重新打包
```

结论：**模型文件、param.json、生成图、镜像四者要同时更新。** 只更新前三者之一，都会出现“看起来换了但没换”。

## 26.10 绑定模型的额外检查

如果模型是 face↔body 绑定：

```text
[ ] 使用 BindingDetectorStd，不是通用 Detector
[ ] 生成 TOML 有 bind_relations
[ ] main_class/bind_class/required-or-optional 正确
[ ] 类别顺序变化时，下游用类别名而不是数字索引
[ ] PF/关键点/属性链仍按 "face"/"body" 或实际类别读取
```

**通用 Detector 会加载同一份权重，但丢掉绑定参数。** 这是“模型跑了、关系没了”的典型原因。

## 26.11 失败分支

| 现象 | 首查 |
| --- | --- |
| 模型加载失败 | 路径、动态库、param.json 字段 |
| `unexpected key in registry` | model_type 未注册/旧 pplcore-std |
| 检测框全错 | 输入布局、anchor、offset、score_norm |
| 有检测无属性 | 裁剪、domain 键、属性模型 |
| 有属性无报警 | 阈值、ROI、时长、冷却、事件/目标 |
| 结果与旧模型完全一样 | 镜像 tag、生成图、模型路径 |
| 绑定关系消失 | 用了通用 Detector |

## 本章检查清单

- [ ] 能列出模型替换的七个阶段。
- [ ] 能运行只读审计脚本。
- [ ] 能生成并 diff 图，核对 8 个关键字段。
- [ ] 知道“重新编图”与“重新打包”的区别。
- [ ] 能复述骨骼 bs32 案例的四者同步。

## 练习

1. **概念题**：为什么只更新 `models/` 文件不足以完成替换？
2. **源码追踪题**：为骨骼模型列出从 S3 到生成 TOML 的完整路径。
3. **实操题**：用审计脚本检查一个模型目录，记录所有 MD5。
4. **故障诊断题**：替换后结果与旧模型完全一致，按证据链列出至少六个可能断点。

## 与下一章的关系

模型契约完成后，进入业务开发核心：AlarmV2 与过滤器链。第 27 章从数据结构和执行顺序开始。
