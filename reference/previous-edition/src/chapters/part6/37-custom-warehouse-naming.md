# 第 37 章 新建定制仓与命名契约

> **本章解决什么问题**：新建算法仓不是“复制一个仓改名字”。包名、cabin、pipeline、图路径、事件、目标、模型类别、阈值键、Schema 路径，每一层都可能被外部消费。命名不一致，平台就找不到能力。

> **前置知识**：第 35、36 章。  
> **完成后你能**：从干净的标准仓引导一个定制仓，并维护命名契约。

## 37.1 先定身份

在写文件前固定：

```text
warehouse/package 名
Cargo crate 名
过滤器命名空间 [prefix]
事件类型 EVENT
目标类型 TARGET
阈值键 EVENT__TARGET__PRED
版本 + 平台
图片/视频模式
server/embedded
```

这些会贯穿约 15 个文件。先定，后写。

## 37.2 契约清单

| 层 | 所有者 | 例子 |
| --- | --- | --- |
| 包/cabin 名 | `project.toml`、`algo.yaml` | `068safety_production` |
| pipeline 名 | `[pipelines]`、`PPLNAME_*` | `068safety_video_all` |
| 图源/输出 | `project.toml`、运行命令 | `ppls/.../068safety_video_all.graph.py` |
| 卡片事件 | 报警配置、Schema、`algo.yaml` | `SUNDRYSTACK` |
| 报警目标 | `target_type`、`targetTypes` | `MEDICAL_KIT` |
| 模型类别 | `param.json`、过滤器、跟踪器 | `urban_sundry` |
| 阈值键 | 报警配置、Schema/defaults/sample | `SUNDRYSTACK__URBAN_SUNDRY` |

**不要把这些层合并成一个名字。** 合法仓可以故意不同。

## 37.3 引导步骤

1. **选干净基座**：城管仓结构最通用；但按业务/平台确认。
2. **搭目录**：`{app,configs,ppls,specs,src,models,libs,nodes,tests}` + 版本/平台。
3. **复制平台无关基础设施**：`app/server.py`、`.cargo/config.toml`、`Cross.toml`、`scripts/`、`requirements.dev.txt`、空 `nodes/__init__.py`、`.gitignore`。
4. **Rust crate**：`Cargo.toml`、`src/lib.rs::export`、`filters/models/nodes` 的 `mod.rs`。
5. **模型**：复制兼容目录；未交付的模型用占位 `param.json` + `PLACEHOLDER.md`，标注接口契约。
6. **图/配置/spec**：改 `ppls/*.graph.py`、`configs/**`、`specs/**`、Schema/defaults。
7. **文档**：README + 说明（布局、三平面、模型契约、替换步骤）。
8. **验证**：图生成、静态检查、打包、pplinf。

## 37.4 命名协调

### 包名 vs crate 名

- 包名可以带数字前缀（`068safety_production`）。
- Rust crate 名不能用数字开头；不要盲目全局替换。
- `Cargo.toml` 的 `name`、`lib.rs` 的 crate 名、import 名可能不同。

### pipeline 名

```text
main() 构建 <name>_image_all / <name>_video_all
add_glider_server 可能去掉 glider_ 中缀
运行时 pipeline 名：<name>_image_all / <name>_video_all
```

三处要同步：

- `algo.yaml` 的 `PPLNAME_*`
- `project.toml` 的 `pipelines.*`
- 图生成器的 `main_graph_name`/`single_ppl_name`

### 图文件名

改名后同步：

- `project.toml` 的 `definition`/`path`
- `pplinf` 的 `--toml`
- 文档/脚本

**不要全局替换路径、Rust crate、业务标识符**：它们语法约束不同。

## 37.5 视频-only 定制仓

```text
[ ] 不注册 IMAGE ability
[ ] 不注册 PPLNAME_IMAGE
[ ] 不打包 image schema/config
[ ] 不声明 image pipeline
```

“零 image 配额”不等于 video-only；只要 ability 还注册，平台仍认为有图片能力。

## 37.6 事件/目标/模型语义

```text
eventType:   SUNDRYSTACK
targetTypes: MEDICAL_KIT
model class: urban_sundry
rule key:    SUNDRYSTACK^^MEDICAL_KIT
threshold:   SUNDRYSTACK__URBAN_SUNDRY
```

如果 `targetTypes` 写成 `SUNDRYSTACK`，规则键变成 `SUNDRYSTACK^^SUNDRYSTACK`，与报警配置的 `SUNDRYSTACK^^MEDICAL_KIT` 不匹配，通用报警会跳过。

**改名卡片不等于改模型类别。** 保留模型语义，改外部名称。

## 37.7 生成物顺序

```text
1. 卡片元数据/报警配置/Schema 模板/defaults
2. 生成 Schema 与 sample
3. 从重命名后的 pipeline 与图源生成 TOML
4. 打包 spec / release yaml
```

生成后检查 diff：

- 生成器可能重写测试时长/冷却；
- 集合顺序可能不稳定；
- 不要接受无关语义变化。

## 37.8 验证

```text
[ ] JSON/YAML/TOML 解析
[ ] 模型/库路径与哈希
[ ] 生成图名称/端口/模型/事件/alert_kind
[ ] 每卡 event/target/category/threshold/Schema/defaults/sample 一致
[ ] grep 旧包名/pipeline/事件/路径
[ ] cargo fmt/check/test
[ ] pplinf 任务路径/视频元数据
[ ] 打包与逐卡测试
```

## 37.9 常见错误

| 错误 | 后果 |
| --- | --- |
| 只改包名，不改 pipeline | 平台找不到 pipeline |
| 只改 event，不改 target | `event^^target` 不匹配 |
| 只改 Schema，不改配置 | 表单能填，运行不读 |
| 数字前缀套到 crate | Rust 编译失败 |
| video-only 仍注册 image | 平台下发图片任务失败 |
| 全局替换路径 | 图/命令损坏 |
| 复用模型当新模型 | 能力说明失真 |

## 本章检查清单

- [ ] 能列出七层命名契约。
- [ ] 知道包名与 crate 名可以不同。
- [ ] 能说出 pipeline 名三处同步。
- [ ] 知道 video-only 的四个“不”。
- [ ] 能按顺序生成/验证。

## 练习

1. **概念题**：为什么 `eventType` 与 `targetTypes` 不能合并？
2. **源码追踪题**：在 `safety_production` 中找到包名、pipeline、事件、目标、阈值键。
3. **实操题**：为一个视频-only Atlas 定制仓写命名表与改动文件清单。
4. **故障诊断题**：新仓平台能创建任务但零报警，按命名契约列出排查顺序。

## 与下一章的关系

定制仓最终要打包。下一章进入 `pplpack` 的完整链路：从源码到镜像/包。
