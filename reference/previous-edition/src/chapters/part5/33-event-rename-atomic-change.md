# 第 33 章 事件改名与阈值的全链路一致性

> **本章解决什么问题**：把 `UNCOVERED_SKIN` 改成 `BARE_SKIN`，看起来只是字符串替换，实际会牵动报警配置、生成图、阈值键、defaults、Schema、algo.yaml、样例、测试和文档。漏一处，平台就零报警。

> **前置知识**：第 18、19、24、27 章。  
> **完成后你能**：执行一次原子改名，并用 grep/生成/校验证明没有遗漏。

## 33.1 九个面

```text
1. 报警 JSON 的 event_type（所有 API flavor：ai-paas/legacy/limbo）
2. 生成图 alert_kind（由配置重新生成）
3. Rust 动态阈值查找键（EVENT__TARGET__PRED）
4. defaults.json 的事件键与阈值条目
5. 输入/输出 Schema 的事件枚举、默认值、阈值属性
6. Schema 文件名（按生成器约定）与 algo.yaml 路径
7. algo.yaml 的 event_type 与 PPLNAME_*
8. perform.json/cardName.csv 等卡片元数据
9. sample/tests/README/说明文档
```

**这不是“全局替换”**：有些内部文件名/图名可以保留描述性旧词，只要外部契约不消费。

## 33.2 先分清四个名字

以火焰卡为例：

```text
event_type:   FIRE    业务事件
target_type:  FIRE                   平台目标
category:     fire                   模型类别
阈值键:       FIRE__FIRE__fire
```

它们**故意不同**：

- 报警配置 `event_type.ai-paas = FIRE`。
- `target_type.ai-paas = FIRE`。
- 过滤器 `expression: category == 'body' || category == 'fire'`。
- `threshold_filter.default_threshold` 用 `FIRE__FIRE__fire`。

改名时只改 event_type，不要顺手把 target/category 也改成一样。

## 33.3 原子改名步骤

### 1. 记录旧标识符

```bash
OLD=FIRE
NEW=FLAME_UNATTENDED
rg -n "$OLD" --glob '!dist/**' --glob '!target/**' > /tmp/old-hits.txt
wc -l /tmp/old-hits.txt
```

### 2. 改源

- 报警 JSON 的 event_type（所有 flavor）。
- defaults.json 的事件键与阈值键。
- Schema 模板/生成器的事件枚举与阈值。
- algo.yaml 的 event_configs/event_type。
- sample/tests 的 eventType。
- 文档/README。

### 3. 重新生成

```bash
python3 scripts/generate_bw10_assets.py
make graph-bw10
```

生成器会：

- 生成新 Schema 文件名/内容（若模板按事件命名）；
- 生成新 sample；
- 生成图的 `alert_kind`。

### 4. 改 Rust 阈值键

如果过滤器用：

```rust
rule.threshold.get("OLD__CATEGORY")
```

必须改成新键；否则布控阈值读不到，回退默认。

### 5. grep 旧 token

```bash
rg -n "$OLD" --glob '!dist/**' --glob '!target/**'
```

逐个判断：

- 外部契约 → 必须改。
- 历史日志/旧文档 → 可保留，但要标注。
- 内部图名/文件名 → 若无外部消费，可保留。

### 6. 校验

```bash
python3 scripts/check_bw10.py
python3 scripts/check_layout.py
cargo fmt --check
cargo test --locked --lib
```

### 7. 打包与测试

重新打包，更新 pplinf tag，跑正负例。

## 33.4 阈值键一致性

改名时最容易漏的是阈值：

```text
defaults.json:            NEW__TARGET__PRED
Schema:                   NEW__TARGET__PRED
报警配置 default_threshold: NEW__TARGET__PRED
sample extendParams:      NEW__TARGET__PRED
Rust 查找:                NEW__TARGET__PRED
```

任何一处仍是 `OLD__...`，都会：

- Schema 允许提交，但过滤器读不到；
- 回退默认阈值；
- 结果与预期不符。

**用脚本比较键集合，而不是肉眼。**

## 33.5 Schema 文件名

生成器可能按事件名生成：

```text
assets/video/inputs/<event>_in.schema.json
assets/video/outputs/<event>_out.schema.json
```

改事件名后，旧文件名可能残留。`algo.yaml` 仍指向旧路径，平台就加载错 Schema。

检查：

```bash
find specs -name '*_in.schema.json' -o -name '*_out.schema.json' | sort
rg -n 'schema.json' specs/v3.0.0/bw10/algo.yaml
```

## 33.6 `alert_kind`

生成图的 `alert_kind` 来自报警配置：

```toml
[graphs.nodes.params.alert_kind]
ai-paas = "FIRE"
legacy = "flame_without_human"
```

**不要手改生成 TOML 的 alert_kind**；改 JSON 后重新生成。

## 33.7 卡片元数据

MC40 的 `specs/v3.0.0/mc40/assets/perform.json` 有事件名数组：

```json
"assemble": [["UNCLEANED_CAR"], ["UNCOVERED_GROUND"], ["UNCOVERED_SKIN"]]
```

改名后要同步，否则性能/卡片元数据仍显示旧名。

## 33.8 一个“只改一处”的事故链

```text
只改 configs/.../uncovered_skin.json 的 event_type
  → 生成图 alert_kind 仍旧（未重编图）
    → 平台按新事件布控
      → AlarmRule.event 新
        → 配置 alarm.event 旧
          → event^^target 不匹配
            → 零报警
```

或者：

```text
只改 defaults.json
  → Schema 仍旧
    → 平台提交旧事件
      → 配置/图新
        → 不匹配
```

**改名必须原子。**

## 33.9 改名检查清单

```text
[ ] 列出所有旧 token 命中
[ ] 报警配置所有 flavor
[ ] defaults 事件键/阈值键
[ ] Schema 模板/生成物/文件名
[ ] algo.yaml event_type/路径
[ ] 生成图 alert_kind（重新生成）
[ ] Rust 阈值查找键
[ ] perform.json/cardName.csv/元数据
[ ] sample/tests/README
[ ] 重新生成 + 静态检查
[ ] 重新打包 + 正负例
```

## 本章检查清单

- [ ] 能说出改名的九个面。
- [ ] 能区分 event/target/category/阈值键。
- [ ] 知道要重新生成而不是手改 TOML。
- [ ] 能用 grep 与脚本找遗漏。
- [ ] 知道内部文件名可以保留旧词的条件。

## 练习

1. **概念题**：为什么不能把 event_type、target_type、category 统一成一个名字？
2. **源码追踪题**：找出火焰卡事件名在配置、defaults、Schema、algo.yaml、sample 中的出现位置。
3. **实操题**：在副本上把 `UNCOVERED_SKIN` 改成 `BARE_SKIN`，列出所有需要改的文件与生成命令。
4. **故障诊断题**：改名后平台能提交、服务正常、零报警。按 `event^^target` 链列出排查顺序。

## 与下一章的关系

一致性靠证据。下一章讲 describe：让每个候选的过滤结果可解释、可复查。

## 33.补充 只调整默认/推荐阈值时如何控制范围

事件改名与数值维护是不同范围。只改现有卡默认值时，先列当前实际消费的阈值键集，
建议表多出正常类/其他模型类，并不意味着要新增控制项、targetTypes 或过滤器。
修改前后键集应一致；标准分数保留在 extendParams.threshold，自定义时间/比例按现有契约传递。

逐键核对 lowFp/highRecall 的真实含义。仓库若把 lowFp 定义为高分阈值，
就不能把“高阈值”写成“高灵敏度”。用户指定高阈值作默认时，
更新所属 defaults 源、schema default/说明和实际 filter 默认；保留测试 sample 的明确场景覆盖。

如果生成图只通过 event_config_path 引用报警 JSON，数值未内嵌时不必为了数值变化改图；
外部事件与输出契约未变时，也不应机械修改输出 schema 或能力注册。
配置维护先做语法、值/键集和 diff 检查，完整仓交付再做打包/真实推理。
依据：megflow-dev 的 algorithm-warehouse-maintenance.md，Existing Card Default And Recommended Thresholds。
