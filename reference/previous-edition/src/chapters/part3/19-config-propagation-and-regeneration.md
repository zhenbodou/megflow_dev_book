# 第 19 章 配置如何逐层传递与丢失

> **本章解决什么问题**：算法仓最常见的“我改了但没用”，不是代码错，而是配置在某一层丢了、被覆盖了、或生成物没更新。本章给出从源到运行时的完整传递链和一致性检查表。

> **前置知识**：第 14—18 章。  
> **完成后你能**：对任意字段画出传递路径；用检查命令定位断点；避免手改生成物。

![运行产物链](../../assets/diagrams/artifact-chain.svg)

## 19.1 完整传递链

```text
1. defaults.json / 报警配置 / Schema 模板 / sample 模板
        │  generate_bw10_assets.py
        ▼
2. assets/**/*.schema.json + sample/**/*.json
        │  平台读取 Schema；测试读取 sample
        ▼
3. graph.py
        │  读取 models/<model>/param.json
        │  读取 configs/<event>.json 路径（不读内容）
        ▼
4. 生成 TOML
        │  event_config_path / model_params / alert_kind / cloned
        ▼
5. project.toml + Dockerfile + repacker
        │  选择 assets、环境变量、模型/库来源
        ▼
6. 镜像 tag / .pkg
        │  pplinf YAML 指向 tag
        ▼
7. 运行时
        │  启动器渲染 {{...}}
        │  AlarmV2 读取 event_config_path
        │  平台下发布控 JSON
        ▼
8. 过滤器 / 模型 / 输出
```

**每一层都可能改变或丢失字段。** 修改前先确定字段属于哪一层。

## 19.2 五类典型丢失

### A. 生成器没有传递

`param.json` 有 `bind_relations`，但生成器用了通用 `Detector`，生成 TOML 没有该字段。

- 症状：绑定关系静默消失。
- 修复：用 `BindingDetectorStd` 或专用构建器，重新生成，检查 TOML。

### B. 模板版本不识别

`pplcore_template` 旧版本不认识 BW10：

- 症状：`Unknown device BW10`。
- 修复：确认 `sys.executable` 与 `pplcore_template.__file__`，安装兼容版本，用原始命令验证。

### C. 生成 TOML 没重新生成

改了 `param.json`/`graph.py`，但没跑 `make graph-bw10`：

- 症状：镜像里还是旧模型/旧节点。
- 修复：重新编图，检查生成 TOML 的 `model_type/model_path/event_config_path`。

### D. 镜像没重新打包 / YAML 没更新 tag

改了源码/配置，但 `pplinf` 仍指向旧镜像：

- 症状：所有修改“无效”。
- 修复：重新打包，更新 `tests/pplinf.*.yaml` 的 `image`，再跑。
- `image_pull_policy: Always` 不能救旧 tag。

### E. 运行时被覆盖

报警配置有默认阈值，但平台布控的 `extendParams.threshold` 覆盖了它：

- 症状：改配置默认值无效。
- 修复：检查布控 JSON / `AlarmRule.threshold`；确认优先级。

## 19.3 字段级追踪示例：`model_type`

```text
models/bw10/fire/param.json
  "model_type": "IndividualDetectorAnchorBase"
        │
        ▼ graph.py FireDetector.make_inference_params()
  "BuildingBw10FireDetector"
        │
        ▼ 生成 TOML
  model_params.model_type = "BuildingBw10FireDetector"
        │
        ▼ 运行时
  FillerRegistry::get("BuildingBw10FireDetector")
        │
        ▼
  src/models/bw10_fire_detector.rs
  register!(BuildingBw10FireDetector => FillerRegistry)
```

断点检查：

1. `param.json` 原始值是什么？
2. 生成器是否覆盖？
3. 生成 TOML 是否是覆盖后的值？
4. 运行时 crate 是否注册了这个名字？
5. 镜像里的 `pplcore-std` 是否包含该注册？

任何一步不匹配，都会失败或走错 Filler。

> **证据（源码已证实）**：`docs/bw10-development.md` 明确说原始 param.json 不改写、仓内显式注册 `BuildingBw10FireDetector`；`src/models/bw10_fire_detector.rs` 的 `register!`；生成 TOML 的 `model_type`。

## 19.4 字段级追踪示例：阈值

```text
defaults.json
  → generate_bw10_assets.py
    → Schema default
    → sample extendParams.threshold
  → 报警配置 default_threshold
    → AlarmV2 读取
  → 平台布控 rule.threshold
    → ThresholdMerger/过滤器
      → 比较 item 分数
```

断点检查：

1. `defaults.json` 的值？
2. Schema 的 `default`？
3. sample 的 `extendParams.threshold`？
4. 报警配置的 `default_threshold`？
5. 布控的 `rule.threshold`？
6. 过滤器读取的键是否与上述一致？

**四个位置的值可能都不同。** 第 24、64 章给出完整核对方法。

## 19.5 一致性检查表

| 检查 | 命令/方法 | 通过标准 |
| --- | --- | --- |
| 生成器与 TOML 一致 | `make graph-bw10` 后 `git diff` | 只有预期变化 |
| TOML 可渲染 | `check_bw10.py` | 渲染+解析成功 |
| 模型哈希 | `param.json` 的 MD5 + `provenance.json` | 全部匹配 |
| 事件名一致 | `rg '<EVENT>'` 排除 `dist/target` | 无遗漏 |
| 阈值键一致 | defaults/Schema/sample/config 对照 | 键集合符合预期 |
| process_name 注册 | `rg 'register_filter_v2!'` | 配置名逐字存在 |
| model_type 注册 | `rg 'register!\\('` | 生成 TOML 名逐字存在 |
| 镜像 tag 一致 | `dist/image/*` vs `tests/*.yaml` | 完全一致 |
| 库路径 | generated Dockerfile/`envs` | `MPP_LIB_PATH` 指向实际文件 |
| 资产路径 | `check_layout.py` | 全部存在 |

## 19.6 实际执行的两条检查

```bash
# 工作目录：算法仓根
python3 scripts/check_bw10.py
python3 scripts/check_layout.py
```

**本次真实执行结果**：

```text
BW10 contract OK: 5 model MD5s, image/video graphs, 6 card schemas and rules
Layout OK: 2 graphs, package assets, model/config paths, JSON and Python syntax
```

这两条通过说明：

- 生成 TOML 可渲染、可解析；
- 模型文件与 anchor 的 MD5 匹配；
- 6 张 Schema 与样例合法；
- 2 个图生成器、包资产、模型/配置路径存在；
- JSON 与 Python 语法正确。

**不说明**：

- 真实推理成功；
- 阈值业务正确；
- 设备可用；
- 镜像是最新。

## 19.7 再生成策略

```text
改 defaults/模板 → 重新生成 Schema/sample
改 graph.py      → 重新编图
改 param.json    → 重新编图
改 config JSON   → 若生成器只传路径，通常不必重编图；但若镜像打包了配置，仍需重新打包
改 project.toml  → 重新打包
改 Dockerfile    → 重新打包
改 Rust 源码     → 重新编译 whl/镜像
```

**生成物提交策略**：当前仓把 `ppls/.../*.toml`、Schema、sample 纳入版本控制；生成后要检查 diff。不要只提交源而忘了生成物，也不要只提交生成物而忘了源。

## 19.8 一个真实的未提交状态

初稿记录时，工作区只有以下两处差异；复审时已存在更多纯火焰源码变更，不能当作当前状态：

```text
ppls/v3.0.0/building_bw10.graph.py   parallelism 4 → 1
ppls/v3.0.0/bw10/building_all.toml   cloned 4 → 1
```

这是**正确的成对变化**：源与生成物一致。但它未提交，意味着：

- 基于工作区构建的镜像包含 `cloned=1`；
- 基于 HEAD 构建的镜像包含 `cloned=4`；
- 交付记录必须写清楚用的是哪个状态。

**不要把“工作区通过检查”当成“提交已包含”。**

## 本章检查清单

- [ ] 能画出字段从源到运行时的完整路径。
- [ ] 能说出五类典型丢失及症状。
- [ ] 能用 `check_bw10.py` 与 `check_layout.py` 做静态检查。
- [ ] 知道生成物与源要成对更新。
- [ ] 知道工作区状态与提交状态可能不同。

## 练习

1. **概念题**：为什么“生成 TOML 里有 `model_type`”仍不能保证运行时会用该 Filler？
2. **源码追踪题**：选一个阈值键，追踪它在 4 个文件中的值。
3. **实操题**：运行两条检查脚本，记录输出与退出码。
4. **故障诊断题**：改了 `configs/.../uncovered_skin.json` 的过滤链，直接跑旧镜像测试，结果不变。列出完整证据链说明原因。

## 与下一章的关系

配置链讲完，进入模型契约。第 20 章从 `param.json` 的每个字段开始，解释模型如何被真正消费。
