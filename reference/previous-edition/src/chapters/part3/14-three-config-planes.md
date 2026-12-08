# 第 14 章 三个配置平面：构建期、图期、运行期

> **本章解决什么问题**：同一个字段名可能出现在 `project.toml`、`graph.py`、生成 TOML、报警 JSON、`param.json`、布控 JSON 里。它们不是同一层，生效时间也不同。混层修改是“改了没生效”的头号原因。

> **前置知识**：第 5、13 章。  
> **完成后你能**：把任意配置字段归到构建期、图期或运行期，并说出它的消费者与生效时机。

![三个配置平面](../../assets/diagrams/config-planes.svg)

## 14.1 三个平面

```text
构建期（build-time）
  specs/<ver>/<platform>/project.toml
  specs/.../repacker.toml
  specs/.../Dockerfile
  specs/.../requirements.txt
  决定：包名、版本、架构、镜像、资源、依赖、图生成入口

图期（graph-time）
  ppls/<ver>/*.graph.py
  ppls/<ver>/<platform>/*.toml
  models/<platform>/<model>/param.json
  决定：节点、连接、模型路径/类型、预处理、并行度、报警节点

运行期（runtime）
  configs/<ver>/<platform>/{image,video}/<event>.json
  app/server.py 的 dynamic_str（WORKSPACE/PORT/WIDTH/...）
  平台下发的布控 JSON（customSettings）
  决定：过滤链、阈值、ROI、时长、冷却、事件/目标匹配
```

> **证据（源码已证实）**：`project.toml` 的 `[pipelines]` 同时引用 `definition` 与 `path`；`building_bw10.graph.py` 读取 `models_path`/`configs_path`；`configs/**/uncovered_skin.json` 被生成 TOML 的 `event_config_path` 引用；`AlarmRule` 从布控 JSON 构造。

## 14.2 字段的生命周期：以阈值为例

```text
defaults.json
  "UNCLEANED_CAR": {"UNCLEANED_CAR__CLEAN__CLEAN.YES": 0.5}
        │
        ├── scripts/generate_bw10_assets.py
        │     → Schema 的 default/description
        │     → sample/bw10/video/*.json 的 extendParams.threshold
        │
        └── configs/.../video/uncleaned_car.json
              threshold_filter.default_threshold
                    │
                    ▼
            生成 TOML 的 AlarmV2 节点
              event_config_path → 运行时读取 JSON
                    │
                    ▼
            平台布控 rule.threshold（可覆盖默认值）
                    │
                    ▼
            threshold_filter 比较 item 分数
```

**同一阈值有四个位置：默认值、Schema、报警配置、布控规则。** 它们不是自动同步的；生成器只同步其中一部分。

## 14.3 字段可能在哪一层丢失

| 字段 | 可能丢失的位置 | 症状 |
| --- | --- | --- |
| `model_type` | `param.json` → 图生成器 → 生成 TOML | 运行时 `unexpected key in registry` |
| `bind_relations` | 用通用 `Detector` 代替 `BindingDetectorStd` | 生成 TOML 没有绑定字段，关系静默消失 |
| `threshold` | 生成器只传部分参数 | 配置有值，运行时用默认 |
| `custom` | 动态布控解析器不认识 | `AlarmRule.extra_rule` 为空 |
| `event_type` | 只改 JSON 没改 Schema/defaults/alert_kind | 布控键不匹配，零报警 |
| `graph` 的 `params` | `project.toml` 与 `graph.py::main` 签名不一致 | 生成器收到错误参数/默认值 |
| `device` | `project.toml` 的 `package.device` 与 `param.json` 的 `device` 不同 | 生成了错误后端分支 |
| `cap`/`cloned` | 优化器重写 | 性能与预期不符 |

> **证据（文档记录 + 源码）**：`pplcore-template` 的 `PlatformAdapter` 按 `node_type` 分派；`BindingDetectorStd` 专门保留绑定字段；`param_json_to_args` 会把 `param.json` 展开成节点参数。具体版本见附录 C。

## 14.4 生成器如何接收参数

`project.toml`：

```toml
[pipelines.building_image_with_video_all.params]
graph_type = "server"
configs_path = "configs/v3.0.0/bw10"
models_path = "models/bw10"
device = "bw10"
```

`pplpack.scripts.compile_graph` 读取这些参数，调用：

```python
main(graph_type="server", configs_path="configs/v3.0.0/bw10",
     models_path="models/bw10", device="bw10")
```

`main` 里的默认值只在参数缺失时生效。**如果 `project.toml` 没传某个参数，生成的图会用 `main` 的默认值**，可能与你以为的不同。

> **证据（源码已证实）**：`ppls/v3.0.0/building_bw10.graph.py :: main(graph_type='server', configs_path='configs/v3.0.0/bw10', models_path='models/bw10', device='bw10')`；`project.toml` 的 params 与之对应。

## 14.5 运行时配置如何到达节点

```text
AlarmV2 节点 TOML:
  event_config_path = "{{WORKSPACE}}/configs/.../uncovered_skin.json"
        │
        ▼ 启动时读取
报警配置 JSON
  alarms[].event_type / target_type / filters
  preprocess[] / filters[] / postprocess[]
        │
        ▼ 平台下发
布控 JSON（customSettings.rulesParams[]）
  eventType / areas / extendParams.threshold / duration / custom
        │
        ▼
AlarmRule + AlarmIntermediateInfo
        │
        ▼
过滤器 run()
```

**报警配置是“模板”，布控是“实例”。** 模板决定有哪些过滤器和默认阈值；实例决定这条流用哪个 ROI、哪个阈值、持续多久。

## 14.6 三个平面的验证命令

```bash
# 构建期：解析与资源存在
python3 -c 'import toml; toml.load("specs/v3.0.0/bw10/project.toml"); print("OK")'
python3 scripts/check_layout.py

# 图期：生成并检查关键字段
make graph-bw10
rg -n 'model_type|bind_relations|event_config_path|cloned|model_path' ppls/v3.0.0/bw10/building_all.toml

# 运行期：Schema + 样例
python3 scripts/check_bw10.py
```

`check_bw10.py` 实际会做：渲染生成 TOML、校验 5 个模型 MD5、检查 assets 路径、断言 `BuildingBw10FireDetector` 存在、校验 6 张 Schema 与 sample。**它不运行模型。**

## 14.7 一个“改了没生效”的案例

有人把 `configs/v3.0.0/bw10/video/uncovered_skin.json` 的 `multicrop_threshold_filter.default_thr` 从 0.5 改成 0.4，然后直接跑已有的 `pplinf` 镜像。为什么没生效？

1. 报警配置在镜像内，不是挂载的；改工作区不会改镜像。
2. `pplinf` YAML 仍指向旧镜像 tag。
3. 即使重新打包，平台布控的 `extendParams.threshold` 可能覆盖默认值。

正确顺序：改配置 → 重新编图（若生成器嵌入）→ 重新打包 → 更新 YAML tag → 重跑 → 确认布控阈值。

## 本章检查清单

- [ ] 能把一个字段归到构建期/图期/运行期。
- [ ] 能画出阈值从 defaults 到过滤器的路径。
- [ ] 能说出至少五个“字段可能丢失”的位置。
- [ ] 知道报警配置是模板，布控是实例。
- [ ] 能用三条命令分别验证三个平面。

## 练习

1. **概念题**：为什么 `project.toml` 里 `device="bw10"` 与 `param.json` 里 `device="BW10"` 可能不一致，且哪个更影响图？
2. **源码追踪题**：在 `building_bw10.graph.py` 中找出所有从 `project.toml params` 传入的变量。
3. **实操题**：列出一张卡片的阈值在 defaults、Schema、报警配置、sample 中的四个值，比较是否一致。
4. **故障诊断题**：修改 `param.json` 的 `model_type` 后没有重新编图，运行时会发生什么？给出证据链。

## 与下一章的关系

三个平面中，图期最复杂。下一章逐行读 BW10 图生成器，把每个构建器与生成节点对应起来。
