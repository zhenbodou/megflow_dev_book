# 第 18 章 算法卡 Schema、defaults 与 algo.yaml

> **本章解决什么问题**：平台看到的不是你的 Rust 代码，而是 `algo.yaml`、Schema 和 `defaults.json`。这三者决定卡片能否被注册、表单能否填写、默认阈值是多少。它们与运行时过滤器必须一致，否则“配置通过、算法不报”。

> **前置知识**：第 14、17 章。  
> **完成后你能**：读懂一张卡的平台契约，并检查 event/target/category/threshold 四层命名是否对齐。

## 18.1 三份文件的分工

| 文件 | 消费者 | 作用 |
| --- | --- | --- |
| `algo.yaml` | AI-PaaS / pplpack | 包名、版本、启动命令、能力列表、事件与 Schema 路径 |
| `assets/{image,video}/inputs/*.schema.json` | 平台表单 | 布控 JSON 的合法结构、默认值、枚举 |
| `assets/{image,video}/outputs/*.schema.json` | 平台结果页 | 报警输出结构 |
| `defaults.json` | Schema 生成器 | 每张卡的默认阈值 |
| `sample/**/*.json` | 测试/演示 | 可直接下发的布控实例 |

> **证据（源码已证实）**：`specs/v3.0.0/bw10/algo.yaml`、`assets/` 下 12 个 Schema、`defaults.json`、`scripts/generate_bw10_assets.py`。

## 18.2 `algo.yaml` 的关键字段

```yaml
spec_version: spec.aipaas.megvii-inc.com/v2beta1
algo_id: PLACEHOLDER
name: PLACEHOLDER
version: PLACEHOLDER
author: PLACEHOLDER
type: cloud
bin:
  type: image
  remote_uri: PLACEHOLDER
algo_runtime:
  cmd: 'bash -c ''service cron start; python3 -u app/server.py --toml ... --glider; ...'''
  env:
    - name: AVRS_BACKEND
      value: mavc
  env_share:
    - name: PPLNAME_VIDEO
      value: building_video_all
    - name: PPLNAME_IMAGE
      value: building_image_all
abilities:
  - pipeline_type: IMAGE
    event_configs:
      - event_type: UNCOVERED_SKIN
        spec:
          input:
            path: spec/assets/image/inputs/uncovered_skin_in.schema.json
```

要点：

- `PLACEHOLDER` 由 `pplpack` 用 `project.toml` 填充；生成物是 `algo.release.yaml`。
- `PPLNAME_VIDEO`/`PPLNAME_IMAGE` 必须与图里的 pipeline 名一致。
- `abilities[].event_configs[].event_type` 必须与报警配置/ Schema/布控一致。
- `bin.remote_uri` 是实际镜像 tag，不是本地路径。
- `env_share` 与 `env` 的区别：前者由平台共享/注入，后者是容器环境。

> **证据（源码已证实 + 生成物）**：`specs/v3.0.0/bw10/algo.yaml` 与 `dist/.../specs/algo.release.yaml`；release 中 `name/version/author/remote_uri` 已被填充。

## 18.3 Schema 的生成

`scripts/generate_bw10_assets.py`：

```python
CARDS = {'uncovered_skin': ('UNCOVERED_SKIN','PERSON'),
         'uncleaned_car': ('UNCLEANED_CAR','CAR'),
         'fire': ('FIRE','FIRE')}
...
schema = json.load(open(TEMPLATES/f'{name}_{mode}_in.json'))
ext['targetTypes']['items']['enum'] = [target]
thresholds = defaults[mode][event]['thresholds']
ext['threshold']['properties'] = {key: {..., 'default': value} ...}
if mode == 'image':
    for field in ('duration','cooldownDuration'): ext.pop(field,None)
if name == 'uncleaned_car' and mode == 'image':
    ext['custom'] = {'type':'object','properties':{}}
    area['properties']['areaType'] = {'type':'string','enum':['POLYGON']}
if name == 'uncleaned_car' and mode == 'video':
    ext['custom']['properties'][event]['properties']['wash_time_thres']['description'] = ...
```

它同时生成：

- `assets/{mode}/inputs/<name>_in.schema.json`
- `assets/{mode}/outputs/<name>_out.schema.json`
- `sample/bw10/{mode}/<name>.json`
- `sample/bw10/{mode}/all.json`

**这是“默认值 → Schema → 样例”的单一来源。** 改阈值应改 `defaults.json`，再生成，而不是逐个手改 Schema。

## 18.4 图片与视频的 Schema 差异

| 差异 | 图片 | 视频 |
| --- | --- | --- |
| `duration` | 移除 | 保留 |
| `cooldownDuration` | 移除 | 保留 |
| 车辆区域类型 | `POLYGON` | `MULTI_LINE`（入口/出口） |
| 车辆自定义参数 | 空对象 | `wash_time_thres` |
| 车辆阈值键 | `CLEAN.NO` | `CLEAN.YES` |

这些差异不是“表单少两个字段”，而是语义不同：

- 图片没有时序，不能要求“持续 3 秒”。
- 图片不能证明“历史未清洗”，只能判断当前帧 `clean.no`。
- 视频车辆需要入口/出口两段线，累计喷淋时间。

> **证据（源码已证实）**：`scripts/generate_bw10_assets.py` 的分支；`sample/bw10/video/all.json` 的 `MULTI_LINE` 与 `wash_time_thres`。

## 18.5 阈值的短键与全键

`defaults.json` 视频：

```json
"UNCLEANED_CAR": {
  "thresholds": {
    "UNCLEANED_CAR__VEHICLE": 0.3,
    "UNCLEANED_CAR__CLEAN__CLEAN.YES": 0.5
  }
}
```

`configs/.../video/uncleaned_car.json`：

```json
"threshold_filter": {
  "threshold_type": "model",
  "default_threshold": {"UNCLEANED_CAR__VEHICLE": 0.3},
  "legacy_keys": {"UNCLEANED_CAR__CAR": "UNCLEANED_CAR__VEHICLE"}
}
```

- `UNCLEANED_CAR__VEHICLE`：检测分数键。
- `UNCLEANED_CAR__CLEAN__CLEAN.YES`：分类概率键。
- 短键 `UNCLEANED_CAR` 可能只在某些过滤器/映射中有效；不要假设它能覆盖所有模型阈值。

**键的大小写、点号、双下划线都有意义。** `CLEAN.YES` 不能写成 `clean_yes`。

## 18.6 `eventType`、`targetTypes`、`category` 的区别

```text
eventType:    UNCLEANED_CAR      业务事件
targetTypes:  CAR                平台报警目标
category:     vehicle            模型输出类别
threshold:    UNCLEANED_CAR__VEHICLE
```

四者可以不同，而且经常故意不同。平台用 `eventType^^targetType` 匹配布控；过滤器用 `category` 选候选；阈值键用业务事件与类别组合。

> **证据（源码已证实）**：`AlarmRule` 的 `alarm_event`/`target_type`；`configs/.../uncleaned_car.json` 的 `itemresult_filter` 使用 `category == 'vehicle'`；`sample/.../all.json` 的 `eventType/targetTypes`。

## 18.7 检查清单

```bash
# 生成
python3 scripts/generate_bw10_assets.py

# 校验
python3 scripts/check_bw10.py
```

**真实执行结果**：

```text
BW10 contract OK: 5 model MD5s, image/video graphs, 6 card schemas and rules
```

它检查：

- 生成 TOML 可渲染、可解析；
- 5 个模型目录的 `param.json` 与文件 MD5；
- assets 路径存在；
- 图里包含自定义 Filler；
- 6 张 Schema 合法；
- 6 个 sample 符合 Schema。

它不检查：

- 阈值是否在运行时真正命中；
- 事件/目标是否与平台布控一致；
- 模型精度；
- 设备行为。

## 本章检查清单

- [ ] 能说出 `algo.yaml`、Schema、defaults、sample 的分工。
- [ ] 能解释 `PPLNAME_VIDEO`/`PPLNAME_IMAGE` 与图名的关系。
- [ ] 能列出图片/视频 Schema 的三处差异。
- [ ] 能区分 eventType、targetTypes、category、阈值键。
- [ ] 知道 `check_bw10.py` 通过不等于设备验收。

## 练习

1. **概念题**：为什么图片卡移除了 `cooldownDuration`，而不是默认设为 0？
2. **源码追踪题**：阅读 `generate_bw10_assets.py`，列出新卡需要改的所有常量与模板。
3. **实操题**：比较 `defaults.json` 与 `sample/bw10/video/all.json` 中 `UNCLEANED_CAR` 的阈值是否一致。
4. **故障诊断题**：平台表单能提交，但运行时零报警；已知 `eventType` 正确，列出至少四条其他排查方向。

## 与下一章的关系

Schema/defaults 是配置源；下一章把所有源与生成物串成一条一致性检查链，并讨论字段在哪一层丢失。
