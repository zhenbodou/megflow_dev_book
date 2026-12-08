# 第 49 章 证据驱动排障法

> **本章解决什么问题**：算法仓的故障往往跨 6—8 层：shell → launcher → runner → 容器 → 服务 → 图 → 模型 → 过滤器。没有统一方法，就会在错误层反复试。本章给出一条可复用的闭环。

> **前置知识**：第 1、38—48 章。  
> **完成后你能**：对一个陌生故障，按证据链定位首个因果错误，而不是从症状猜。

## 49.1 八步闭环

```text
1. 精确命令与环境
2. 首个因果错误
3. 配置与产物链
4. 实际依赖与运行时实现
5. 最小修复
6. 重新生成/构建
7. 原命令回归
8. 业务验收
```

### 1. 精确命令与环境

```bash
pwd
command -v pplinf python3 cargo
python3 -c 'import os,json; print(json.dumps({k:os.getenv(k) for k in ["MPP_LIB_PATH","AVRS_BACKEND","PPLCORE_RS_DESCRIBE","PPLCORE_STD_DESCRIBE"]}, indent=2))'
# Bash；将 <exact-command> 替换为原始命令。不要在此片段中启用 set -e。
<exact-command> 2>&1 | tee /tmp/repro.log
command_exit=${PIPESTATUS[0]}
printf 'original command exit=%s\n' "$command_exit"
```

记录：

- 完整参数；
- 镜像 tag；
- task/pipeline；
- 输入/布控路径；
- runner；
- 环境变量。

### 2. 首个因果错误

```bash
find dist/test -type f -name '*.log' -printf '%T@ %p\n' | sort -nr | head
rg -n -i -C 8 'panicked|caused by|error|failed|not found|missing field|abort' \
  dist/test -g '*.log'
```

**从最早的领域错误读起。** `server run failed`/broken pipe/exit 134 多是后果。

### 3. 产物链

```text
源：param.json / configs / graph.py
  → 生成 TOML
    → 镜像 tag
      → pplinf YAML
        → runner
```

逐项核对是否存在/一致。

### 4. 实际依赖

```text
Cargo.toml → Cargo.lock → 构建日志 → 镜像内 .so
Python checkout → 安装包 → 镜像内包
libs → 动态库加载路径 → /proc/<pid>/maps
```

### 5. 最小修复

只改 owning source：

- 配置错 → 改配置；
- 生成器丢字段 → 改生成器；
- Filler 错 → 改 Filler；
- 镜像旧 → 重新打包；
- 依赖错 → 改 manifest/lock/patch。

**不要用“改生成 TOML”绕过生成器，也不要用“改镜像 tag”掩盖未打包。**

### 6. 重新生成/构建

```bash
make graph-bw10     # 如涉及图
make pack-bw10      # 如涉及镜像
```

记录新 tag。

### 7. 原命令回归

用**完全相同的命令**重跑，确认 exit 0 且推理完成。

### 8. 业务验收

逐卡正例/负例、报警数、分数、可视化。

## 49.2 一个历史案例：测试配置指向旧镜像

现象：修改后测试结果不变。

证据：

```text
dist 当前 tag: ...49e5ac1e.build20261207174512
tests/pplinf.bw10.video.yaml image: ...81bc37a0.build20261207170409
```

结论：测试指向旧 tag。修复：

1. 用本次镜像更新 YAML；
2. 重跑；
3. 确认日志/结果来自新 tag。

**这是“改了没生效”的头号原因。**

## 49.3 症状 → 层

| 症状 | 首层 |
| --- | --- |
| `pplinf: command not found` | 本地环境 |
| `ModuleNotFoundError` | Python 环境 |
| `Unknown device BW10` | 图模板版本 |
| `model_framework of GPU must be mge` | 图生成分支 |
| `libmpp.so not found` | 镜像/加载路径 |
| `missing field ...` | JSON/反序列化 |
| `unexpected key[...] in registry` | model_type/镜像版本 |
| 服务启动后请求即崩 | 懒加载/模型 |
| 推理完成但零报警 | 算法/配置/布控 |
| 有报警但无图 | Encode/输出 |

## 49.4 日志阅读原则

1. 先看最新，不看最大。
2. 先看服务日志，不看 runner 尾巴。
3. 找第一个 `error/panic/missing/not found`，不是最后一个。
4. 看上下文 8 行。
5. 区分 `warn` 与 `error`。
6. 不把 “sleep 120 before restart” 当根因。

## 49.5 证据记录模板

```text
时间：
命令：
CWD：
环境：
镜像/tag：
任务/pipeline：
输入/布控：
退出码：
首个错误（文件:行）：
产物链核对：
实际依赖：
修复：
重新生成/构建：
回归：
业务验收：
未验证：
```

## 49.6 不要做的事

- 不先改代码再看日志。
- 不把 broken pipe 当根因。
- 不同时改多层。
- 不用旧结果证明新镜像。
- 不把模拟/静态检查当设备验收。
- 不删除缓存/产物来“试试看”。

## 本章检查清单

- [ ] 能背出八步闭环。
- [ ] 能找首个因果错误。
- [ ] 能核对产物链。
- [ ] 能证明实际依赖版本。
- [ ] 能用同一命令回归。

## 练习

1. **概念题**：为什么 `server run failed` 不是根因？
2. **源码追踪题**：在你自己的故障里，找到产物链的五个节点。
3. **实操题**：用 `find/rg` 找最新日志与首个错误。
4. **故障诊断题**：修改后结果不变，按产物链列出排查顺序。

## 与下一章的关系

产物链的第一道门是 launcher/runner。下一章专门区分本地启动、远端 runner 与服务错误。
