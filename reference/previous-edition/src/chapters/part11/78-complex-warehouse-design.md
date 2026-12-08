# 第 78 章 复杂算法仓：从一张卡到多卡、多状态、多平台

> **这一章要做出的具体结果**：先在真实工地仓副本中新增一张“复用皮肤 stem”的卡片，证明只加配置不会生成报警节点，必须改 `graph.py` 并重新编图；然后运行一个 12 项状态机实验，理解多流/多 ROI/时长/冷却/清理；最后给出扩展到 8 卡、两种平台的逐步顺序与缺口判断。
>
> **前置**：第 9—19、27—34、73—77 章。
>
> **边界**：本章的“新增卡片”实验是真实图生成；它不新增模型能力。8 卡/双平台是设计与实施顺序，不是本次已交付的真实设备结果。

## 78.1 需求：一个真正复杂的仓

同一现场 8 路视频，另支持单图；业务包括人员危险区域、缺失防护属性、车辆清洗不足、区域无人、物品遗留、多人关联、纯火焰和密度统计。至少 3 类模型；检测共享；部分卡有关键点/属性；视频要跟踪、跨目标关系和时序；支持服务端与一种嵌入式平台；允许动态更新规则并保留既有卡。

**首先写清楚不可行/缺口**：

- 单图不能证明“车辆历史清洗”或“物品遗留过程”；
- 没有匹配模型时，不能靠改事件名实现新识别能力；
- 共享检测不等于只占一份 session 内存；
- 两种平台的 batch/ABI/解码可能完全不同。

## 78.2 最小切片：给真实工地仓加一张共享 stem 的卡

### 本节结果

在 `megflow-building-std` 副本中新增 `UNCOVERED_SKIN_LAB`：

- 图片和视频各一份配置；
- 复用已有 `uncovered_skin` 的 stem（人体→关键点→皮肤）；
- 生成 TOML 中出现 2 个新的 `AlarmV2`（image/video），但 `CropSkeletonAttrInference` 仍只有 2 个顶层声明（没有新增模型）；
- 起始版本只加配置、不加图，验证失败；完成版本加图，验证通过。

### 前置条件

```bash
test -d <building-root>/ppls/v3.0.0 && echo OK
<graph-python> -c 'import pplpack, pplcore_template, megflow_compile; print("OK")'
```

本次使用 `mypython38` 环境；不同机器用 `BOOK_PYTHON` 指定。

### 起始版本：只加配置

```python
{{#include ../../../labs/warehouse-slice/start/apply.py}}
```

它做两件事：

1. 复制 `uncovered_skin.json` 为 `uncovered_skin_lab.json`（image/video 各一份）；
2. 改 `event_type` 为 `UNCOVERED_SKIN_LAB`。

它**没有**改 `graph.py`。运行：

```bash
MEGFLOW_BUILDING_ROOT=<building-root> ./labs/warehouse-slice/run_lab.sh
```

**真实结果**：

```text
== START ==
created .../image/uncovered_skin_lab.json
created .../video/uncovered_skin_lab.json
FAIL: expected one uncovered_skin_lab AlarmV2 per mode (2), got 0; alarms=6
exit=1
```

6 个 AlarmV2 = 原 3 卡 × 2 模式。新配置存在，但图里没有它。

### 完成版本：配置 + 图

```python
{{#include ../../../labs/warehouse-slice/solution/apply.py}}
```

关键新增：

```python
graphs['uncovered_skin_lab'] = AlertGraph(
    node_type='pplcore-rs-v2', name='uncovered_skin_lab',
    stem_graph=stems['uncovered_skin'],
    event_params_path=f'{configs_path}/{mode}/uncovered_skin_lab.json',
    insert_workspace=True)
```

- `stem_graph=stems['uncovered_skin']`：复用同一条人体→关键点→皮肤链；
- `event_params_path`：指向新配置；
- `AlertGraph` 生成 `AlarmV2`，不新建模型节点。

再运行：

```text
== SOLUTION ==
created .../video/uncovered_skin_lab.json and wired AlertGraph
{"alarms": 8, "new_event": {"ai-paas": "UNCOVERED_SKIN_LAB", ...}, "shared_skin_nodes": 2}
LAB OK
```

### 为什么这样改

打开 `ppls/v3.0.0/building_bw10.graph.py`（源码：`megflow-building-std / ppls/v3.0.0/building_bw10.graph.py :: build`）：

```python
stems = {'uncovered_skin': skin, 'uncleaned_car': car, 'fire_without_human': fire}
graphs = {name: AlertGraph(..., stem_graph=stem, ...) for name, stem in stems.items()}
return optimize(make_main_graph(graphs, ...), ...)
```

- `stems` 决定模型链；
- `graphs` 决定报警事件；
- 新增事件是“再加一个 `AlertGraph`”，不是“再加一个 Detector”。
- `make_main_graph` 会把所有事件图合并，共享 stem 由优化器/`related_nodes` 处理。

### 生成物检查

`labs/warehouse-slice/check_card.py` 做三件事：

1. 找到 `event_config_path` 以 `uncovered_skin_lab.json` 结尾的 `AlarmV2`，必须正好 2 个（image/video）；
2. `alert_kind.ai-paas == UNCOVERED_SKIN_LAB`；
3. 顶层 `CropSkeletonAttrInference` 仍为 2 个（image/video 各一），证明没有新增皮肤模型。

### 失败分支

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `FileNotFoundError .../image/uncovered_skin_lab.json` | 只给 video 建了配置 | image/video 都要建 |
| 生成图仍 6 个 AlarmV2 | 只加配置没加 `AlertGraph` | 改 `graph.py` 并重编图 |
| `CropSkeletonAttrInference` 变 4 个 | 又建了一个 Detector/Attribute | 复用 stem，不要复制模型链 |
| `alert_kind` 仍是旧事件 | 配置没改/缓存旧 TOML | 重新生成，检查配置内容 |
| 编译报模板变量错误 | `{{...}}` 未渲染/环境不对 | 用 `app/server.py` 或检查脚本渲染 |
| `check_bw10.py` 因事件数不等于 3 失败 | 新卡还没进 Schema/algo.yaml | 本项目只验证图；完整交付还要补 Schema/defaults/能力 |

## 78.3 从 1 张卡扩展到 8 张卡的顺序

不要一次写 8 个事件。按依赖逐层加，每层保留基线：

### 第 1 层：共享检测

先确认 `hvc_det` 同时服务人/车/火焰；用生成 TOML 的 `related_nodes` 证明共享。新增第一张卡只加 `AlertGraph`。

### 第 2 层：属性/关键点

给已有 stem 加 `Attribute`/`KeyPointDetector`；先证明属性域/类别能被过滤器读到，再加报警。

### 第 3 层：跟踪与时序

视频加 `DetectorTracker`，过滤链加 `window_duration_filter`/`cooldown_filter`；图片配置移除时序过滤器。

### 第 4 层：多 ROI/多流

同一事件多个 ROI、两路流相同 `track_id`；状态键必须含 ROI/stream（若共享实例）。

### 第 5 层：跨目标关系

绑定检测/关系过滤器；验证 `binds`/`related_items`，不要只看框数。

### 第 6 层：动态配置

`extendParams.custom` → `AlarmRule.extra_rule`；更新 revision 时清理/保留状态要有明确契约。

### 第 7 层：第二平台

复制 spec/model/lib；按第 57—60 章核对 batch/布局/ABI/解码；不要假设源平台模型可直接用。

### 第 8 层：打包/逐卡验收

每卡正负例、图片/视频模式、运行/业务/效果/性能分开报告。

## 78.4 状态机实验：12 项真实测试

打开：

```text
labs/expert-state-machine/state_machine.py
labs/expert-state-machine/test_state_machine.py
```

教学规则：某轨迹在 ROI 内、属性合格且关联目标数达标，连续 3 秒后报警，冷却 5 秒；最大采样间隔 1.1 秒；相同/倒退 sequence 忽略；revision 变化重置；轨迹结束/关流清理；不同流媒体时间不互相驱逐。

运行：

```bash
cd labs/expert-state-machine
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_state_machine.py
```

**真实结果**：`12 tests ... OK`。

先手算 0/1/2/3 秒的 `[false,false,false,true]`，再看测试。它只实现业务状态，不实现 ROI 几何/模型/tracker/Actor/FFI。

## 78.5 两平台适配：需要改哪里

以服务端 BW10 + 嵌入式 MC40 为例：

| 层 | BW10 | MC40 | 必查 |
| --- | --- | --- | --- |
| 模型 | mxr/NCHW | neu/NHWC/NV12 | `param.json` |
| batch | 8/32 容量 | 1/4/8 变体 | `files[]`/`model_path[]` |
| 图 | `building_bw10.graph.py` | `building_video_all.graph.py` | 生成器/SPEC |
| 打包 | server/x86_64 | embedded/aarch64 | `project.toml` |
| 运行 | Glider/AVRS | MMCV/设备 SDK | 第 46/76 章 |

步骤：复制 spec → 复制兼容模型 → 改生成器 device/batch → 重编图 → 检查 `model_type/model_path/bind_relations` → 打包 → 设备逐卡。没有设备时保持“未验证”，不要用服务端结果代替。

## 78.6 交付物与评审

- 8 卡需求/模型/图/状态/平台档案；
- 实际代码、生成物、载荷溯源；
- 两个平台各自的包身份与测试；
- 逐卡覆盖、性能与效果结论；
- 未完成卡的阻塞原因。

评审重点：新增一张卡是否牵动无关链路？状态是否泄漏？模型/图/ABI 能否独立定位？是否为了“全绿”注销了困难卡？

## 78.7 练习与完整答案

### 练习 1：再加一张“复用车辆 stem”的卡

按 78.2 复制 `uncleaned_car.json` 为 `uncleaned_car_lab.json`，改 event/target，新增 `AlertGraph(stem_graph=stems['uncleaned_car'])`。答案：生成 TOML 应新增 2 个 `AlarmV2`，`building_clean_attr_sync_inf` 数量不变。检查脚本把 `uncovered_skin_lab` 换成 `uncleaned_car_lab`。

### 练习 2：为什么不能只复制模型目录

答案：`model_type/model_path/batch/anchor/输出映射/绑定`都可能不同；目标仓 registry 可能没有该 Filler；镜像可能消费旧 crate。必须走第 20—26 章的完整审计。

### 练习 3：两流同 track_id

答案：先确认过滤器实例是每流一份还是共享；共享时必须把 stream/session 维度加入状态键；每流独立则不必加，但要证明实例作用域。用两流同 ID、不同 timestamp 的测试击穿。

## 78.8 迁移任务

1. 在真实仓副本中新增一张共享 stem 的卡；
2. 先只加配置，证明失败；
3. 再加 `AlertGraph`，证明新 AlarmV2 出现且模型数不变；
4. 补 Schema/defaults/样例，再跑完整检查；
5. 记录哪些是图生成验证，哪些仍需设备。

下一章进入未知故障训练：在不给根因的情况下选择探针、排除替代解释并完成最小修复。
