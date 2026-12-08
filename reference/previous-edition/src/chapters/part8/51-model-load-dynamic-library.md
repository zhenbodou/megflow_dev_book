# 第 51 章 模型加载与动态库故障

> **本章解决什么问题**：`libmpp.so not found`、`missing field`、`unexpected key in registry`、模型文件能打开但 Filler 失败——它们看起来都像“模型问题”，实际分属动态库、反序列化、注册表、后处理四层。

> **前置知识**：第 20、22、44、45、49 章。  
> **完成后你能**：根据首个错误把故障分到正确层，并给出最小修复。

## 51.1 四类模型错误

```text
A. 动态库加载失败
   libmpp.so / libavc_sdk.so / libmcvsdk_hal.so

B. 模型文件/参数读取失败
   file not found / invalid JSON / missing field

C. 注册表解析失败
   unexpected key[...] in registry

D. 后处理失败
   panic in Filler / shape mismatch / anchor missing
```

## 51.2 A：动态库

症状：

```text
libmpp.so: cannot open shared object file
dynamic library [mpp] is not found
undefined symbol
wrong ELF class
GLIBC_2.25 not found
```

检查：

```bash
file libs/bw10/libmpp.so
readelf -h libs/bw10/libmpp.so | grep -E 'Class|Machine'
readelf -d libs/bw10/libmpp.so | grep NEEDED
ldd libs/bw10/libmpp.so
grep -E 'libmpp|libavc|libmcvsdk' /proc/<pid>/maps
```

修复顺序：

1. 文件是否进镜像（Dockerfile/assets）。
2. `MPP_LIB_PATH` 是否指向实际文件。
3. `LD_LIBRARY_PATH` 是否包含目录。
4. 架构/ABI/GLIBC 是否匹配。
5. 进程是否重启（环境变量启动时固化）。

**打包库不等于可发现。** 见第 38、45 章。

## 51.3 B：模型文件/参数

症状：

```text
missing field `model_type`
invalid type: ...
No such file or directory
```

检查：

```bash
ls -l models/<platform>/<model>/
python3 -m json.tool models/<platform>/<model>/param.json > /dev/null
python3 examples/model_audit/audit_model.py models/<platform>/<model>
```

修复：

- 补字段/改类型；
- 修路径（`param.json` 的相对路径是相对模型目录还是 CWD？）；
- 确认生成 TOML 的 `model_path`；
- 确认镜像包含文件。

**`missing field` 是反序列化契约错误，不是“模型坏了”。**

## 51.4 C：注册表

症状：

```text
unexpected key[BuildingBw10FireDetector] in registry
```

含义：`param.json`/生成 TOML 的 `model_type` 在当前运行时 registry 中不存在。

检查：

```bash
rg -n 'register!\(' src/models
rg -n 'model_type' ppls/v3.0.0/bw10/building_all.toml
cargo tree -e features -i pplcore-std
```

原因：

- 结构体名与 `model_type` 不一致；
- `mod.rs` 没声明，`inventory` 没链接；
- 镜像里的 `pplcore-std` 版本没有该类型；
- 用了 pplcore-rs 的 registry 而不是 std。

**改 `param.json` 不够，必须重新编译/打包包含注册的库。**

## 51.5 D：后处理

症状：

- 模型文件打开成功，随后 panic；
- `shape mismatch`；
- `anchor not found`；
- 输出全空/全错。

检查：

- `model_type` 对应的 Filler；
- 输出张量名/格式/映射；
- anchor 文件/数量；
- score_norm/offset；
- batch 切片；
- 类别顺序。

修复：改 Filler/param/生成图，加单测。

## 51.6 模型加载流程

```text
Model::new
  → 读 param.json
  → ModelFile 缓存/加载
  → 每个 batch size 建 session
  → FillerRegistry::get(model_type)
```

失败点对应：

```text
读 param       → B
建 session     → A/框架/设备
get Filler     → C
fill           → D
```

## 51.7 一张排查表

| 首个错误 | 层 | 最小修复 |
| --- | --- | --- |
| `libmpp.so not found` | 动态库 | 路径/镜像/环境 |
| `undefined symbol` | ABI | 库/crate 版本 |
| `GLIBC_2.25` | 构建环境 | 清缓存/换构建镜像 |
| `missing field` | JSON | 补字段/改类型 |
| `unexpected key in registry` | 注册 | 注册/版本/重打包 |
| `anchor not found` | 后处理 | 路径/anchor 配置 |
| `shape mismatch` | 后处理 | 输出映射/布局 |
| `model file not found` | 路径 | 生成图/镜像 |

## 51.8 不要做的事

- 不要用 `LD_LIBRARY_PATH` 掩盖错误的架构/ABI。
- 不要把 `param.json` 改成“能解析”但语义错的值。
- 不要只改生成 TOML 的 `model_type`。
- 不要在未确认 registry 的情况下重写 Filler。
- 不要删除缓存来“试试看”。

## 本章检查清单

- [ ] 能区分 A/B/C/D 四类。
- [ ] 能用 `readelf/ldd//proc/maps` 查库。
- [ ] 知道 `missing field` 是反序列化。
- [ ] 知道 `unexpected key` 是注册表。
- [ ] 知道后处理错误要看输出契约。

## 练习

1. **概念题**：为什么 `unexpected key` 改 `param.json` 可能无效？
2. **源码追踪题**：在 `Model::new` 中找到 `FillerRegistry::get`。
3. **实操题**：对一个模型目录跑审计脚本。
4. **故障诊断题**：模型文件能打开但 panic，列出至少五条后处理检查。

## 与下一章的关系

`missing field` 属于配置反序列化。下一章系统讲字段丢失与模板未渲染。
