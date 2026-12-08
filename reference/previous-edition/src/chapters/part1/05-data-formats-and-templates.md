# 第 5 章 JSON、YAML、TOML、Schema 与模板

> **本章解决什么问题**：算法仓的每一层都用不同格式表达契约：模型用 JSON，报警配置用 JSON，打包用 TOML，测试用 YAML，卡片表单用 JSON Schema，生成 TOML 又经过 Jinja 模板渲染。读错格式，就会把“模板未渲染”误判成“语法错误”。

> **前置知识**：第 3、4 章。  
> **完成后你能**：判断一个文件属于哪一层、用什么解析器、是否允许模板表达式，并用 Schema 验证配置。

## 5.1 四种格式的分工

| 格式 | 典型文件 | 角色 | 解析器 |
| --- | --- | --- | --- |
| JSON | `param.json`、`configs/**/*.json`、`defaults.json` | 模型/报警/默认值契约 | `serde_json`、Python `json` |
| YAML | `tests/pplinf.*.yaml`、`algo.yaml` | 测试运行配置、平台描述 | `serde_yaml`、PyYAML |
| TOML | `project.toml`、`ppls/**/*.toml`、`Cargo.toml` | 打包规格、计算图、Rust 清单 | `toml`、`tomllib` |
| JSON Schema | `specs/**/assets/**/schema.json` | 平台表单校验 | `jsonschema` |

### JSON：严格，不能有注释

```json
{
  "model_type": "DetectorAnchorBase",
  "model_framework": "mxr",
  "inputs": [{"tensor_shape": [8, 3, 768, 1280], "batch_size": 8}]
}
```

JSON 不允许尾随逗号、注释、单引号。算法仓的 `param.json` 经常是机器生成的，格式很紧凑；不要手改缩进，改字段即可。

### YAML：缩进敏感

```yaml
type: glider_interface
image: <image-tag>
runner:
  runner_type: rjob2
  environments:
    AVRS_BACKEND: mavc
tasks:
  - name: building_bw10_video_joint
    cfg:
      ppl_type: building_video_all
```

YAML 的 `:` 后必须有空格；缩进用空格，不用 Tab；`-` 表示列表项。`algo.yaml` 里的 `'1'` 与 `1` 类型不同，前者是字符串。

### TOML：表与数组表

```toml
[package]
name = "mf-building-bw10-video-image"
version = "3.0.0"

[[nodes]]
name = "building_hvc_det_sync_inf"
ty = "pplcore_std::SyncInference"

[nodes.params]
batch_size = 8
```

`[table]` 是单表，`[[array]]` 是数组表。TOML 对缩进不敏感，但不能用 Tab 混排；重复键会报错。

## 5.2 模板：`{{ ... }}` 不是 TOML

生成的计算图里常见：

```toml
model_path = "{{WORKSPACE}}/models/bw10/hvc_det/convert_res/.../convert_net.mxr"
port = {{ PORT }}
width = {{ WIDTH }}
```

这些是**模板表达式**，由 `app/server.py` 在启动时用 `dynamic_str` 渲染，或由检查脚本用 Jinja 渲染。未渲染的 TOML 可能无法被通用解析器解析，这不是文件坏了。

> **证据（源码已证实）**：`scripts/check_bw10.py` 先用 `jinja2.Template(graph).render(WORKSPACE=..., PORT=..., WIDTH=..., ...)`，再用 `toml.loads`。`app/server.py` 把 `WORKSPACE/PORT/GPU_ID/WIDTH/HEIGHT/...` 序列化成 `dynamic_str`。

### 渲染变量的来源

| 变量 | 来源 | 注意 |
| --- | --- | --- |
| `WORKSPACE` | `app/server.py` 固定 `"."` | 相对启动目录 |
| `PORT` | `--port` 或 `PORT` 环境变量 | 字符串/整数转换 |
| `GPU_ID` | `GPU_ID` 环境变量 | 取第一个 |
| `WIDTH`/`HEIGHT` | `app/server.py` 固定 1280/720 | 不是流原始分辨率 |
| `KEY_FRAME_ONLY` | `--key-frame-only` | 布尔 |
| `DECODE_INTERVAL` | `--decode-interval` | 整数 |

**模板变量在启动时固化。** 改环境变量后必须重启服务。

## 5.3 JSON Schema：卡片表单的契约

`specs/v3.0.0/bw10/assets/video/inputs/uncovered_skin_in.schema.json` 描述平台下发布控 JSON 的结构。核心字段：

```json
{
  "eventType": "UNCOVERED_SKIN",
  "areas": [{"areaId": 1, "areaType": "POLYGON", "points": [...]}],
  "extendParams": {
    "targetTypes": ["PERSON"],
    "threshold": {"UNCOVERED_SKIN": 0.5},
    "duration": 0,
    "cooldownDuration": 0
  }
}
```

Schema 管的是**输入合法性**，不是运行时行为。`threshold` 的键必须与过滤器读取的键一致；`targetTypes` 必须与报警配置的 `target_type` 匹配。否则 Schema 通过、运行时不报警。

> **证据（源码已证实）**：`scripts/generate_bw10_assets.py` 从 `defaults.json` 与 `scripts/schema_templates/bw10/*.json` 生成 12 个 Schema 与单卡/联合布控样例；`check_bw10.py` 用 `jsonschema.Draft7Validator` 校验。

## 5.4 配置的“四层键”

同一个业务概念，在不同层有不同名字：

```text
事件类型 event_type：UNCOVERED_SKIN
目标类型 target_type：PERSON
模型类别 category：body
属性域/类别：skin / skin.uncovered
阈值键：UNCOVERED_SKIN（短键）或 UNCOVERED_SKIN__BODY
```

**不要把它们互相替换。** 第 18、24、31、33 章会逐层追踪。

## 5.5 解析与验证命令

```bash
# JSON
python3 -m json.tool configs/v3.0.0/bw10/video/uncovered_skin.json > /dev/null && echo JSON_OK

# YAML
python3 -c 'import yaml,sys; yaml.safe_load(open(sys.argv[1])); print("YAML_OK")' tests/pplinf.bw10.video.yaml

# TOML（未渲染的生成图可能失败）
python3 -c 'import toml,sys; toml.load(sys.argv[1]); print("TOML_OK")' specs/v3.0.0/bw10/project.toml

# Schema
python3 - <<'PY'
import json, jsonschema
schema = json.load(open('specs/v3.0.0/bw10/assets/video/inputs/uncovered_skin_in.schema.json'))
sample = json.load(open('sample/bw10/video/uncovered_skin.json'))['customSettings']
jsonschema.validate(sample, schema)
print('SCHEMA_OK')
PY
```

**解析成功不等于语义正确。** 一个阈值键拼错，JSON 仍然合法。

## 5.6 常见格式故障

| 现象 | 可能原因 |
| --- | --- |
| `TOMLDecodeError: Invalid statement` | 生成 TOML 未渲染 `{{ ... }}`，或手改坏 |
| `yaml.scanner.ScannerError` | 缩进/Tab/冒号后缺空格 |
| `json.decoder.JSONDecodeError` | 尾随逗号、注释、单引号 |
| Schema 校验通过但运行不报警 | 键名/目标类型/类别与过滤器不匹配 |
| `missing field` | Rust 反序列化结构体要求字段，但 JSON 没有 |

## 本章检查清单

- [ ] 能判断一个文件是 JSON/YAML/TOML/Schema/模板，并选对解析器。
- [ ] 知道生成 TOML 可能包含 `{{ ... }}`，通用解析器失败不一定是文件坏。
- [ ] 能说出 `event_type`、`target_type`、`category`、阈值键的区别。
- [ ] 能用 Schema 校验一份布控样例。
- [ ] 知道“解析成功”与“语义正确”是两回事。

## 练习

1. **概念题**：为什么不能把生成的 `building_all.toml` 直接当普通 TOML 解析？
2. **源码追踪题**：找出 `app/server.py` 中所有写入 `dynamic_str` 的键，并说明它们的来源。
3. **实操题**：用 Python 校验 `sample/bw10/video/uncovered_skin.json` 是否符合对应 Schema。
4. **故障诊断题**：一份报警 JSON 的 `event_type` 拼成 `UNCOVERED_SKINN`，会在哪一层暴露？如何用 grep 找到所有相关位置？

## 与下一章的关系

格式解决“怎么表达”，图像与 Tensor 解决“表达什么”。下一章进入视觉数据：像素、帧、stride、布局与量化。
