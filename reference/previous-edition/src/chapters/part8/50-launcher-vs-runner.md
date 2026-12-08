# 第 50 章 区分 launcher、runner 与服务错误

> **本章解决什么问题**：同一条 `pplinf` 命令，可能在四个地方失败：本地配置、远端调度、容器启动、算法服务。把远端调度错误当算法错误，会白改代码。

> **前置知识**：第 40、49 章。  
> **完成后你能**：根据日志/退出码/产物判断失败发生在哪一层。

## 50.1 四层

```text
R1 pplinf 本地
   YAML 解析、路径、CLI、凭据、输入缓存

R2 远端调度
   资源配额、镜像拉取、runner 创建、网络

R3 容器/服务启动
   init_command、Python 环境、图构建、动态库

R4 推理/业务
   模型加载、帧处理、过滤、报警
```

## 50.2 每层的证据

### R1

- `pplinf` 命令本身的 stderr；
- YAML 解析错误；
- 本地文件不存在；
- `--only-config` 生成的 spec。

### R2

- runner 创建日志；
- `Pending`/`ImagePullBackOff`/配额；
- 网络/webhook；
- 容器没起来。

### R3

- `0.log`（runner）里的启动命令；
- `0.server_log.log` 的第一行错误；
- `ModuleNotFoundError`、`libmpp.so not found`、`missing field`。

### R4

- 帧数/检测数；
- 模型执行日志；
- 过滤器 describe；
- 报警数。

## 50.3 退出码

```text
0    成功
1    通用失败（看日志）
134  SIGABRT（Rust panic/abort 常见）
137  SIGKILL（OOM/外部杀）
143  SIGTERM（正常终止）
```

退出码只说明“怎么死的”，不说明“为什么”。必须看日志。

## 50.4 日志目录

```text
dist/test/<platform>/<task>/
  pplinf_logs/
    0.log               runner/启动
    0.server_log.log    算法服务
  ...
```

先看 `0.server_log.log` 的首个错误；再看 `0.log` 是否连启动都没到。

## 50.5 常见误判

| 现象 | 误判 | 实际 |
| --- | --- | --- |
| `server run failed` | 算法崩了 | 可能是启动前/依赖/图构建 |
| broken pipe | 网络问题 | 服务已退出 |
| `transport error` | gRPC 版本 | 服务没起来 |
| 容器 Pending | 代码错 | 配额/镜像/调度 |
| 退出 137 | 代码错 | OOM/被杀 |
| 命令 exit 0 | 业务通过 | 可能零报警 |

## 50.6 本地 vs 远端

`sidecar`/`glider_interface` 无镜像时可能本地 subprocess；有镜像时远端。`sdk`/`mcv` 走 korok。**先确认本次走哪条路径**，再找对应日志。

## 50.7 复现策略

1. 用完全相同命令/镜像/tag。
2. 若远端不可用，先用 `--only-config` 检查本地生成物。
3. 若容器起不来，检查镜像架构/入口/环境。
4. 若服务起来后崩，检查懒加载/模型/图。
5. 若推理完成但零报警，进入业务层（第 53 章）。

## 50.8 一个分层记录

```text
R1: YAML OK, 输入存在
R2: runner 创建成功, 镜像拉取成功
R3: server_log 首个错误 = missing field `model_type`
R4: 未到达
结论：R3 配置/模型契约
```

**只写“失败”没有价值；要写“停在哪层、证据是什么”。**

## 本章检查清单

- [ ] 能说出四层及证据。
- [ ] 知道先看服务日志。
- [ ] 能解释退出码。
- [ ] 能识别常见误判。
- [ ] 能写分层记录。

## 练习

1. **概念题**：为什么 broken pipe 通常是后果？
2. **源码追踪题**：在 `pplinf` 中找到 `inference_output` 的日志布局。
3. **实操题**：对一个失败任务写四层记录。
4. **故障诊断题**：容器 Pending，列出三条调度层检查。

## 与下一章的关系

R3 最常见的两类错误是模型加载与动态库。下一章专门处理。
