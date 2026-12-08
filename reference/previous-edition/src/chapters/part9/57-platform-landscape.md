# 第 57 章 平台版图：T4、Atlas、BW10、MC 与 AX650N

> **本章解决什么问题**：同一个算法仓要跑在不同加速器上。设备字符串、推理框架、输入布局、打包类型、动态库都不同。把某个平台的经验当通用事实，是适配事故的常见起点。

> **前置知识**：第 17、25、45、46 章。  
> **完成后你能**：为一个平台列出“设备/框架/布局/打包/库”五项事实，并标注证据等级。

## 57.1 平台矩阵

| 平台 | 典型设备字符串 | 推理框架（示例） | 输入布局（示例） | 打包 | 本地证据 |
| --- | --- | --- | --- | --- | --- |
| NVIDIA T4/A2 | `T4`/`A2` | `mge`/`trt` | NCHW | server | 参考仓/文档 |
| Atlas | `ATLAS300VPRO`/`ATLAS800I` | `om` | NCHW/NV12 | server | 参考仓/文档 |
| BW10 | `BW10` | `mxr` | NCHW | server | 本仓模型/配置 |
| MC40 | `AX630A` | `neu` | NHWC/NV12 | embedded | 本仓模型/配置 |
| MC50 | 以实际 spec 为准 | 以实际模型为准 | 以实际模型为准 | embedded | 参考仓/文档 |
| AX650N | `AX650N` | `axmodel` | NCHW/NCM | embedded | 技能参考/文档 |
| BM1684 | `BM1684` | 以实际模型为准 | 以实际模型为准 | 视 spec | 参考仓/文档 |

**这张表是“示例”，不是每个仓的保证。** 以 `param.json`、`project.toml`、实际库/日志为准。

## 57.2 设备字符串到后端

参考 `pplcore-template/utils.py`：

```text
TRT_DEVICES 2080TI,T4,A2,A100,P4
  预处理 cuda / 模型 lite_cuda / 内存 cuda / 后处理 host

MC_DEVICES AX630A,AX620U,AX620A
  预处理 ax_npu / 模型 lite_ax（neu/joint 例外）/ 内存 ax_cma_* / 后处理 host

MC_MPP_DEVICES AX620Q,AX650N,BM1684,BW100,AX615,BW10
  预处理 cma_uncached / 内存 cma_uncached / 模型设备保持 / 后处理 host

ATLAS_DEVICES ATLAS300VPRO,ATLAS800I
  预处理 dvpp 或 atlas / 模型 atlas / 内存 atlas / 后处理 host

CPU
  opencv / lite_cpu / host
```

**未知设备会抛 `ValueError`/`NotImplementedError`。** `Unknown device BW10` 通常不是模型错，而是导入的模板版本不识别。

## 57.3 本仓的两个真实平台

### BW10（server）

```text
package.type=server
target=x86_64-unknown-linux-gnu
device=bw10（package）/ BW10（模型）
framework=mxr
输入 NCHW
libs: libmpp.so + libmcvsdk_hal.so + mavc
AVRS_BACKEND=mavc
```

### MC40（embedded）

```text
package.type=embedded
target=aarch64-unknown-linux-gnu
depend=sdk141
device=mc40（package）/ AX630A（模型）
framework=neu
输入 NHWC/NV12（height×1.5）
libs: libmpp.so
```

> **证据（源码已证实）**：`specs/v3.0.0/{bw10,mc40}/project.toml`；`models/{bw10,mc40}/*/param.json`；生成 TOML 的 `device/axes_order/pixel_format`。

## 57.4 宿主机、目标架构、容器、设备

```text
宿主机：x86_64 开发机
目标：x86_64（BW10）或 aarch64（MC40/Atlas ARM）
容器：镜像架构必须匹配目标
设备：容器需要挂载/驱动/运行时
```

四者不能混：

- x86 容器不能执行 ARM 二进制（除非 QEMU）。
- 有 `/dev/kfd` 不代表模型一定在 DCU 上跑。
- 有 GPU ID 不代表解码在 GPU 上。
- 有 `libmpp.so` 不代表版本/ABI 匹配。

## 57.5 证据等级

| 结论 | 等级 |
| --- | --- |
| BW10 模型是 mxr/NCHW | 源码已证实 |
| MC40 模型是 neu/NHWC | 源码已证实 |
| BW10 解码在 Hygon XPU | 需运行日志验证 |
| MC40 NPU 核心绑定 | 需运行监控验证 |
| AX650N `npu-core0` 活动 | 需运行监控验证 |
| T4 的具体吞吐 | 需实测，不能用其他平台数据 |

**不要把其他硬件的测试数据写成本平台事实。**

## 57.6 平台适配检查表

```text
[ ] package.device 与 param.json.device
[ ] model_framework
[ ] 输入 shape/layout/dtype/batch
[ ] 预处理颜色/stride/NV12
[ ] 推理/内存/后处理设备
[ ] 打包类型/target/depend
[ ] libs 平台/ABI
[ ] 解码后端/库
[ ] 运行设备挂载
[ ] 监控/日志验证
```

## 本章检查清单

- [ ] 能说出至少五个平台的关键差异。
- [ ] 知道设备字符串→后端的映射是模板版本相关。
- [ ] 能区分宿主机/目标/容器/设备。
- [ ] 能给结论标证据等级。
- [ ] 不把其他平台数据当本平台事实。

## 练习

1. **概念题**：为什么 `package.device="bw10"` 与 `param.json.device="BW10"` 可以同时存在？
2. **源码追踪题**：在 `pplcore_template/utils.py` 中找到 BW10/MC40 的映射。
3. **实操题**：为本仓 BW10/MC40 各写五项平台事实。
4. **故障诊断题**：`Unknown device BW10`，列出环境/模板/版本三条检查。

## 与下一章的关系

平台适配常涉及交叉编译。下一章讲 Atlas ARM、GLIBC 与构建环境。
