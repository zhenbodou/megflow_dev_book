# 第 35 章 算法仓家族与参考价值

> **本章解决什么问题**：MegFlow 算法仓不是一套模板复制出来的。城管、警界、安监、物品、人数、明厨亮灶、未成年人、铁科院、安全生产各有不同的目录、图生成方式和平台契约。选错参考仓，会把别人的布局硬套到当前项目。

> **前置知识**：第 8、13、17 章。  
> **完成后你能**：为一个新需求选择正确的参考仓，并说出它的目录/图生成/打包差异。

## 35.1 家族地图

以下版本与入口来自本地参考快照（`project-map.md`，核查 2026-11-18），**不是所有仓的通用版本**：

| 仓 | 业务 | 入口特征 | 参考价值 | 不能照搬 |
| --- | --- | --- | --- | --- |
| `megflow-city-std` | 城管 | `ppls/v4.0.1/*.graph.py`、`specs/v4.0.1/{t4,a2,atlas,bm1684,mc40}` | 通用目录/图模式、BW10 libs 来源 | 卡片多、命名多 |
| `megflow-alarm-std` | 警界/周界/行为 | `ppls/<platform>/gen_files/gen_periact_toml.py`、平台模板 | 平台局部生成器、分离输出模型 | 不是 `*.graph.py` 单一入口 |
| `megflow-safety-std` | 安监 | `ppls/{2080ti,a2,atlas}/supersafety/v2.6.x/gen_{person,object}_toml.graph.py` | 人/物两条链 | 嵌套 spec |
| `megflow-goods-std` | 物品 | `ppls/goods_video_all.graph.py` | 物品卡片、6.0.0 | 业务类别不同 |
| `megflow-headcount-std` | 人数/过线 | `ppls/<platform>/gen_head_count_toml.py`、`toml_params/` | 计数/过线、平台局部参数 | 生成方式不同 |
| `megflow-mclz` | 明厨亮灶 | `ppls/.../gen_files/` | 火焰卡片、face PF | README 明确旧命令过时 |
| `megflow-minor-std` | 未成年人 | `ppls/v1.0.0/minor_image.graph.py` | 绑定检测→PF/关键点→年龄→帧报警 | 仅图片 |
| `academy_of_railway_sciences` | 铁科院定制 | `ppls/v1.0.0/railway_image_with_video.graph.py` | 定制仓、Atlas/MC50 | 事件名按实际卡 |
| `safety_production` | 安全生产定制 | `ppls/v1.0.0/068safety_video_all.graph.py` | 定制命名、Atlas ARM 视频-only | 名称不代表新模型 |

## 35.2 四种布局差异

### A. 单一 `*.graph.py`（工地/城管/物品/未成年）

```text
ppls/<ver>/<name>.graph.py
ppls/<ver>/<platform>/<name>.toml
```

### B. 平台局部生成器（警界/人数）

```text
ppls/<platform>/gen_files/gen_*.py
ppls/<platform>/templates/
ppls/<platform>/toml_params/
```

**没有 `*.graph.py` 不代表没有生成器。** 要先看 `project.toml` 的 `definition`。

### C. 嵌套 spec（安监）

```text
specs/<platform>/<person-or-object>/<version>/
```

### D. 定制仓（铁科院/安全生产）

命名、cabin、pipeline、事件、目标都可能与标准仓不同，且复用模型不等于新模型。

## 35.3 选择参考仓的顺序

```text
1. 业务链相同（检测/分类/关键点/关系/帧报警）
2. 平台相同（t4/a2/atlas/bw10/mc40/mc50/ax650n）
3. 图片/视频模式相同
4. 打包类型相同（server/embedded）
5. 目录/生成方式相近
```

**先读目标仓的 `project.toml`、README、生成器，再决定复用。** 不要因为“都是工地”就假设目录一样。

## 35.4 各仓的特殊价值

- **城管**：最完整的通用布局；BW10 libs 来源；样例配置结构。
- **警界**：平台局部模板、分离输出检测（标语案例）、复杂行为链。
- **安监**：人/物两条链、嵌套 spec。
- **物品**：物品检测/遗留/携带。
- **人数**：计数、过线、`toml_params`。
- **明厨亮灶**：火焰/人员/face PF；无人火焰规则可作对照；当前工地纯火焰参考安监，不能混用。
- **未成年**：绑定检测、年龄属性、帧级报警、`best_attr_filter`。
- **铁科院**：定制事件/目标/模型、Atlas/MC50。
- **安全生产**：定制仓命名、Atlas ARM 视频-only、Schema 模板脚本。

## 35.5 共同点与差异点

共同：

- `src/` Rust 扩展 + `ppls/` 图 + `configs/` 报警 + `specs/` 打包。
- `param.json` 模型契约。
- `FilterBase`/`Filler` 扩展点。
- `pplinf` 测试入口。

差异：

- 版本目录（`v3.0.0`/`v4.0.1`/平台目录）。
- 生成器入口（`.graph.py` vs `gen_*.py` vs 模板）。
- spec 层级（单层 vs 嵌套）。
- 命名（cabin/pipeline/event/target/category）。
- 平台/打包（server vs embedded）。

## 35.6 一个反例

把城管的 `city_all.graph.py` 直接复制到警界仓，假设：

- 事件名一样；
- 模型类型一样；
- spec 一样；
- 平台一样。

结果通常：

- `project.toml` 的 `definition` 路径不对；
- 生成器参数不匹配；
- 事件/目标不匹配；
- 模型目录缺失；
- 打包失败。

**复用是“复制完整契约”，不是“复制一个文件”。**

## 本章检查清单

- [ ] 能说出至少六个仓的业务与入口差异。
- [ ] 知道“没有 `.graph.py`”不等于没有生成器。
- [ ] 能按业务/平台/模式/打包选择参考仓。
- [ ] 知道定制仓的名称不代表新模型。
- [ ] 不会把城管布局硬套到所有仓。

## 练习

1. **概念题**：为什么警界仓的图生成不能按城管的 `*.graph.py` 方式读？
2. **源码追踪题**：在 `project-map.md` 中找到三个仓的 `project.toml` 入口差异。
3. **实操题**：为一个“MC40 视频-only 物品卡”选择参考仓，列出复用清单。
4. **故障诊断题**：复制城管生成器后 `compile_graph` 失败，列出至少五条差异检查。

## 与下一章的关系

知道各仓差异后，下一章讲如何安全地跨仓复用卡片、模型、过滤器和 libs。
