# 第 59 章 BW10 适配：设备、解码、克隆与模型契约

> **本章解决什么问题**：BW10 不是“另一个 GPU 字符串”。它涉及 Hygon XPU、MAVC 解码、`cma_uncached` 内存、NCHW 模型、clone 数量与运行时库。把 Atlas 的经验直接套过来，会出现黑图、错设备、clone 不符。

> **前置知识**：第 25、45、57 章。  
> **完成后你能**：列出 BW10 适配的五项契约，并区分“解码设备”和“张量内存位置”。

## 59.1 本仓 BW10 事实

```text
package: server / x86_64
device: bw10（package）/ BW10（模型）
framework: mxr
输入: NCHW
runtime: cma_uncached
AVRS_BACKEND=mavc
MPP_EMBEDDED_LITE_STREAM=1
MPP_LIB_PATH=$WORKDIR/libs/libmpp.so
```

`algo.yaml`：

```yaml
gpu:
  - quota: 1
    vendor: HYGON
    accelerator: BW10
    capacities:
      stream_video_quota: 1
      analyze_quota: 1
```

> **证据（源码已证实）**：`specs/v3.0.0/bw10/project.toml`、`algo.yaml`、`Dockerfile`、生成 TOML。

## 59.2 解码设备 vs 张量内存

不要从单个参数推断“解码在 CPU/DCU”：

- `dev_id >= 0` 可能请求 `DeviceType::xpu`；负值请求 CPU。
- XPU 探测可能选 Hygon（`/dev/kfd`），否则回退 CPU。
- `MAVC_INIT_CPU_IMAGE_POOL=1` 只是额外 CPU image pool，不等于强制 CPU 解码。
- `fmt=bgr`/`cma_uncached`/GPU ID 都不能单独证明解码位置。

验证：

```text
容器设备挂载
AVRS/MAVC 日志
实际 frame 内存/设备
/proc/<pid>/maps
```

## 59.3 clone 数量

生成器：

```python
Detector(..., parallelism=4)     # hvc
Attribute(..., parallelism=2)    # clean/skin
KeyPointDetector(..., parallelism=1)  # 当前工作区
FireDetector(..., parallelism=2)
```

生成 TOML：

```toml
cloned = 4 / 2 / 1
```

要点：

- `parallelism` → `cloned`，表示实例数。
- 不是 NPU 核心绑定。
- 不是 batch 容量。
- 当前工作区把骨骼 `parallelism` 从 4 改为 1，未提交；生成 TOML 同步。

**clone 数量应以用户提供的参考/实测为准，不能从“BW10”推断统一值。**

## 59.4 模型契约差异

跨平台迁移时常见：

- 绑定类别 `sface` → `face`。
- 人体 PF 正类 `human_pf.person` → `human_pf.yes`。
- 电动车 `bicycle.electric_bike` → `bike.electric`。
- 分类域 `__domain__` → 运行时别名。

本仓 BW10：

```text
hvc_det: body/cycle/vehicle
clean: clean.no/clean.yes
skin: skin.covered/skin.uncovered
fire: fire
skeleton: 30 点
```

迁移时保留原始 `param.json`，在生成器/配置层适配；不要为了“看起来像 Atlas”改模型类型/类别。

> **证据（文档记录）**：技能参考 `bw10-platform-adaptation.md` 的例子；本仓 `param.json`。

## 59.5 `Unknown device BW10`

```text
sys.executable
pplcore_template.__file__
installed version
preprocess/model/memory mapping
megflow_compile path
```

已安装模板 0.1.12 识别 `BW100` 但不识别 `BW10`；本地 0.1.15 包含 BW10。这是快照事实，不是通用最低版本。

**临时 `PYTHONPATH` 成功 ≠ 普通 `make pack-bw10` 成功。**

## 59.6 骨骼 bs32 替换

```text
20261130/bw10-bs32
batch 8 → 32
输入仍 NCHW 384×384
输出映射不变
param 阈值 0.3 → 0.2
skeleton_point_thr 仍 0.5
已有 20261207170409 镜像仍用旧 batch8
```

教训：

- batch 是模型契约；
- param 与二进制成对；
- 生成图要重新生成；
- 镜像要重新打包。

## 59.7 BW10 检查表

```text
[ ] package.device / param.device / framework
[ ] NCHW 输入与 cma_uncached
[ ] MPP_LIB_PATH / LD_LIBRARY_PATH
[ ] AVRS_BACKEND=mavc / libavc_sdk
[ ] 解码设备日志
[ ] clone 数量与参考一致
[ ] 模型类别/域/阈值
[ ] 生成 TOML 的 model_path/model_type
[ ] 镜像 tag 与实际模型
```

## 本章检查清单

- [ ] 能说出 BW10 的五项契约。
- [ ] 能区分解码设备与张量内存。
- [ ] 知道 clone ≠ NPU 核心 ≠ batch。
- [ ] 能排查 `Unknown device BW10`。
- [ ] 能复述骨骼 bs32 案例。

## 练习

1. **概念题**：为什么 `MAVC_INIT_CPU_IMAGE_POOL=1` 不能证明 CPU 解码？
2. **源码追踪题**：在生成 TOML 中找出所有 `cloned` 与 `device`。
3. **实操题**：列出 BW10 从码流到模型输入的尺寸/布局链。
4. **故障诊断题**：BW10 黑图但结果有变化，列出解码/内存/stride/颜色检查。

## 与下一章的关系

MC 平台的核心是 batch1/4/8 的原子契约。下一章讲模型目录、param、图、软链与 repacker 如何一起变化。
