# 第 13 章 算法仓目录导览

> **本章解决什么问题**：打开工地仓，目录很多，但每个目录只回答一个问题。本章按“谁产生、谁消费、谁生成”把目录分成六组，并指出 BW10 与 MC40 的差异。

> **前置知识**：第 8—12 章。  
> **完成后你能**：看到一个文件路径，立刻说出它属于哪一层、由谁生成、改它是否安全。

## 13.1 工地仓的真实目录

```text
megflow-building-std/
├── Cargo.toml / Cargo.lock       Rust crate 与锁定依赖
├── Makefile                      本地检查、编图、打包、测试入口
├── app/server.py                 服务启动器
├── src/                          Rust 扩展实现
│   ├── filters/                  报警过滤器
│   ├── image_ops/                自定义 ImageOp
│   ├── models/                   自定义 Filler
│   ├── nodes/                    自定义 MegFlow 节点
│   ├── postprocess/              报警后处理
│   └── utils/                    跟踪/关系分类等工具
├── ppls/v3.0.0/
│   ├── building_bw10.graph.py    BW10 图生成器
│   ├── building_video_all.graph.py MC40 图生成器
│   ├── bw10/building_all.toml    BW10 生成图
│   └── mc40/*.toml               MC40 生成图
├── configs/v3.0.0/
│   ├── bw10/{image,video}/       报警配置 + demux
│   └── mc40/{image,video}/       MC40 报警配置 + demux
├── models/{bw10,mc40}/           模型目录（repacker 管理）
├── libs/{bw10,mc40,a2}/          平台运行库
├── specs/v3.0.0/{bw10,mc40}/     打包规格、Schema、Dockerfile
├── tests/                        pplinf 配置与任务
├── sample/                       布控样例与测试素材
├── docs/                         迁移说明、模型 provenance、旧材料
└── scripts/                      检查、Schema 生成、测试素材生成
```

> **证据（源码已证实）**：以上目录在当前工作树中实际存在；`README.md` 的“项目结构”节给出同样的分组。

## 13.2 六组目录：谁拥有什么

### A. 源码组：`src/`

你写的业务逻辑在这里：

- `src/filters/*.rs`：`FilterBase` 实现，注册名被报警 JSON 引用。
- `src/models/*.rs`：`Filler` 实现，`model_type` 被 `param.json` 引用。
- `src/nodes/*.rs`：MegFlow 节点，`ty` 被生成 TOML 引用。
- `src/image_ops/*.rs`：`ImageOp`，`op_type` 被预处理配置引用。
- `src/postprocess/*.rs`：报警后处理，`process_name` 被配置引用。

**改这里必须同步 `mod.rs`，否则 `inventory` 不链接，运行时报“找不到”。**

### B. 图源组：`ppls/`

- `*.graph.py`：真正的图作者面。
- `*/<platform>/*.toml`：生成物，由 `project.toml` 的 `definition` 生成。

**改生成 TOML 是短期有效、长期错误**：下次编图会被覆盖。

### C. 运行配置组：`configs/`

- `{image,video}/<event>.json`：报警配置，含 `alarms`、`preprocess`、`filters`、`postprocess`。
- `demux/skip_0/param.json`：SkipNode 分流配置。

**配置决定“哪些候选能走到报警”，不是模型能力。**

### D. 模型/库组：`models/`、`libs/`

- `models/<platform>/<model>/param.json`：模型契约。
- `convert_res/`：转换后的二进制。
- `adsm_output/anchors/`：anchor 文件。
- `libs/<platform>/`：`libmpp.so`、MAVC、MMCV 等。

**这些通常由 repacker 管理，不应手改。** 手改会在下次 `repacker install` 时丢失。

### E. 打包规格组：`specs/`

- `project.toml`：包名、版本、阶段、目标架构、镜像/包类型、assets、pipelines。
- `repacker.toml`：模型/库来源。
- `repacker.lock`：解析后的锁定版本/哈希。
- `Dockerfile`：镜像基础与启动环境。
- `algo.yaml`：AI-PaaS 描述模板。
- `defaults.json`：默认阈值。
- `assets/`：卡片输入/输出 Schema 与性能元数据。

### F. 交付组：`tests/`、`sample/`、`dist/`

- `tests/pplinf.*.yaml`：runner、镜像、启动命令、任务。
- `tests/tasks.yaml`：旧 MC40 冒烟任务。
- `sample/`：布控 JSON 与测试素材。
- `dist/`：构建产物、镜像 tag、日志、交付记录。

**`dist/` 是证据，不是源码。** 不要把它当配置来源。

## 13.3 BW10 与 MC40 的目录差异

| 维度 | BW10 | MC40 |
| --- | --- | --- |
| 包类型 | `type="server"` | `type="embedded"` |
| 目标架构 | `x86_64-unknown-linux-gnu` | `aarch64-unknown-linux-gnu` |
| 发布物 | 镜像 + whl + aipaas tar | `.pkg`/mmcv + aipaas tar |
| 入口 | `GliderServer` | MMCV `frame`/`algo` 端口 |
| 图生成器 | `building_bw10.graph.py` | `building_video_all.graph.py` |
| 运行库 | `libs/bw10`（MAVC + libmpp） | `libs/mc40`（libmpp） |
| 图像能力 | 有 image/video 两套 | 当前 spec 只注册视频 |
| 依赖 | MC40 spec `depend="sdk141"` | BW10 无 |

> **证据（源码已证实）**：`specs/v3.0.0/bw10/project.toml` 与 `specs/v3.0.0/mc40/project.toml` 的 `[package]`/`[publish]`；`README.md` 明确说 MC40 当前 spec 不注册图片能力。

## 13.4 一个文件可能属于多层

`configs/v3.0.0/bw10/video/uncovered_skin.json` 是运行配置，但：

- 它的路径被生成 TOML 的 `event_config_path` 引用；
- 它的 `event_type` 被 `alert_kind` 复制；
- 它的阈值被 `defaults.json` 与 Schema 反映；
- 它的 `process_name` 必须与 Rust 注册名一致。

**一个文件同时是“配置”“契约”“生成输入”“证据”。** 改它之前，先问：谁会读它？谁生成它？谁验证它？

## 13.5 旧材料与当前实现

`docs/legacy-sflc/` 保存旧 SFLC 问卷、模板、服务器生成脚本和旧测试配置。它们：

- 不是当前构建入口；
- 不代表当前行为；
- 只能作为历史参考。

读仓库时先看 `README.md` 与 `docs/bw10-development.md` 的“当前入口”，再看 `legacy`。**不要把旧配置当现行契约。**

## 13.6 目录级检查命令

```bash
# 工作目录：算法仓根
find src -name '*.rs' | sort
find ppls -name '*.graph.py' -o -name '*.toml' | sort
find configs -name '*.json' | sort
find specs -maxdepth 4 -type f | sort
find models -name 'param.json' | sort
find libs -maxdepth 2 -type f | sort
```

对于大仓库，用 `rg --files` 更快；但**先确认目录真实存在，再谈结构**。参考仓的布局不能直接套到当前仓。

## 本章检查清单

- [ ] 能把任意路径分到“源码/图源/运行配置/模型库/规格/交付”六组。
- [ ] 知道 `models/`、`libs/` 通常不应手改。
- [ ] 能说出 BW10 与 MC40 在包类型、架构、入口上的差异。
- [ ] 知道 `docs/legacy-sflc/` 不是当前入口。
- [ ] 改文件前会问“谁生成、谁消费、谁验证”。

## 练习

1. **概念题**：为什么 `ppls/**/*.toml` 与 `configs/**/*.json` 都属于“配置”，但修改方式不同？
2. **源码追踪题**：列出 `src/filters/mod.rs` 中所有模块，并找出每个模块注册的过滤器名。
3. **实操题**：用 `rg --files` 生成一份当前仓的文件清单，按六组分类。
4. **故障诊断题**：有人直接改了 `ppls/v3.0.0/bw10/building_all.toml` 修复问题，下次打包后问题复现。解释原因与正确做法。

## 与下一章的关系

目录告诉你“东西在哪”，下一章告诉你“配置分几层、每层何时生效”。
