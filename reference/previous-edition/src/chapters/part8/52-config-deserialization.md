# 第 52 章 配置反序列化与字段丢失

> **本章解决什么问题**：JSON 合法、TOML 合法，不代表 Rust 能反序列化。`missing field`、`invalid type`、`unknown variant`、模板未渲染，都会在服务启动/模型加载时爆出。本章教你把错误映射回配置源。

> **前置知识**：第 5、19、20、51 章。  
> **完成后你能**：根据 serde 错误定位到具体 JSON/TOML 字段，并修复源头。

## 52.1 三类反序列化

```text
1. 报警配置 → AlarmParamsConfigV2
2. 模型参数 → param.json 的结构体
3. 图 TOML → MegFlow Config
```

每类都有自己的结构体与默认值。

## 52.2 `missing field`

```text
missing field `model_type` at line 1 column 123
```

含义：目标结构体要求 `model_type`，JSON 没有。

排查：

1. 错误里的字段名。
2. 对应 `param.json`/配置是否有该字段。
3. 是否在错误的嵌套层（如 `params.model_params`）。
4. 是否是生成器丢了字段。
5. 是否用了旧版结构体（镜像版本不同）。

**不要只加一个空值让错误消失。** 字段语义要正确。

## 52.3 `invalid type`

```text
invalid type: string "0.5", expected f32
```

含义：JSON 用了字符串，结构体要数字。

修复：改配置类型，不要改结构体迁就错误数据。

## 52.4 `unknown variant`

```text
unknown variant `frame`, expected `item`
```

含义：枚举不接受该值。

修复：确认版本支持的枚举；可能需要升级/改用正确值。

## 52.5 模板未渲染

生成 TOML：

```toml
port = {{ PORT }}
```

直接解析会失败。正确验证：

```bash
python3 - <<'PY'
import toml
from jinja2 import Template
s = Template(open('ppls/v3.0.0/bw10/building_all.toml').read()).render(
    WORKSPACE='.', PORT=8424, GPU_ID=0, WIDTH=1280, HEIGHT=720,
    KEY_FRAME_ONLY='false', DECODE_INTERVAL=0, MAX_QUOTA=1)
toml.loads(s)
print('rendered OK')
PY
```

或让 `app/server.py` 用 `dynamic_str` 渲染后启动。

**通用 TOML 解析器报错不一定是文件坏。**

## 52.6 字段在哪一层丢

```text
param.json
  → param_json_to_args（展开/补全/绝对路径）
    → 生成 TOML model_params
      → Rust 结构体反序列化
```

可能丢在：

- 生成器没传；
- 模板不识别；
- `param_json_to_args` 不复制；
- 结构体不接收；
- 版本不同。

**逐层打印/检查，而不是只看源 JSON。**

## 52.7 一个真实案例：`score_thresh`

`models/bw10/skeleton_skin/param.json` 的 postprocesses 是 0.2，但生成 TOML：

```toml
[nodes.params.model_params]
score_thresh = 0.0
```

这说明生成器/模板传入了不同的值。若你只看 `param.json`，会以为运行时用 0.2。

**生成 TOML 才是运行时参数。**

## 52.8 反序列化错误排查表

| 错误 | 首查 |
| --- | --- |
| `missing field X` | X 是否在正确嵌套层 |
| `invalid type` | 类型（字符串/数字/布尔） |
| `unknown variant` | 枚举版本/拼写 |
| `expected struct` | 传了数组/标量 |
| `duplicate field` | JSON/TOML 重复键 |
| `invalid TOML` | 模板未渲染/语法 |
| `unexpected key` | 注册表/版本，不是 serde |

## 52.9 验证顺序

```text
1. JSON/TOML 语法
2. 模板渲染
3. Schema（若有）
4. 结构体字段/类型
5. 注册表（model_type/process_name）
6. 运行时日志
```

## 52.10 不要做的事

- 不要为通过解析而删字段。
- 不要把模板 TOML 当坏文件。
- 不要只改生成物不改源。
- 不要在旧镜像上验证新字段。
- 不要把 `unexpected key` 当 serde 错误。

## 本章检查清单

- [ ] 能根据错误定位字段/层。
- [ ] 知道三类反序列化。
- [ ] 会渲染模板再解析。
- [ ] 知道生成 TOML 可能覆盖 param 值。
- [ ] 能区分 serde 与 registry 错误。

## 练习

1. **概念题**：为什么 JSON 合法仍会 `missing field`？
2. **源码追踪题**：找到 `AlarmParamsConfigV2` 的字段定义。
3. **实操题**：渲染生成 TOML 并解析。
4. **故障诊断题**：`missing field model_type`，列出五层检查。

## 与下一章的关系

配置能解析、模型能加载，仍可能零报警。下一章专门区分“无报警”与“运行失败”。
