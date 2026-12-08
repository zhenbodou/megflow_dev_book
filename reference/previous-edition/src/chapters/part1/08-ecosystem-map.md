# 第 8 章 算法仓生态地图与职责边界

> **本章解决什么问题**：算法仓不是孤立仓库。它依赖 MegFlow 运行时、PPLCore 节点库、MPP 硬件抽象、AVRS 解码、Glider 服务、MMCV 嵌入式 SDK，以及 pplpack/pplinf/AIS SDK 等工具。搞不清职责边界，就会在错误的仓库里改代码。

> **前置知识**：第 1—7 章。  
> **完成后你能**：看到一个问题时，先判断它属于哪个项目，再决定读哪个源码。

![MegFlow 算法仓生态分层](../../assets/diagrams/ecosystem.svg)

## 8.1 一张分层图

```text
┌─────────────────────────────────────────────────────────────┐
│ 平台 / 算法卡片 / 布控规则（AIS、AI-PaaS、Pandora）          │
├─────────────────────────────────────────────────────────────┤
│ 算法仓（warehouse）                                          │
│   Rust 插件：节点 / 过滤器 / Filler / 后处理                  │
│   Python 工具：graph.py / 打包 / 测试配置                     │
├─────────────────────────────────────────────────────────────┤
│ pplcore-std / pplcore-rs                                      │
│   标准节点、AlarmV2、模型注册、过滤器、dump                    │
├─────────────────────────────────────────────────────────────┤
│ MegFlow（flow-rs / flow-message / flow-plugins / flow-python）│
│   Actor 图、消息、插件、Python 绑定                            │
├─────────────────────────────────────────────────────────────┤
│ MPP / AVRS / MMCV                                             │
│   推理会话、编解码、嵌入式 C SDK                               │
├─────────────────────────────────────────────────────────────┤
│ Glider / 平台服务 / 设备运行时                                 │
└─────────────────────────────────────────────────────────────┘
```

工具链在图的旁边，不在运行时里：

```text
pplcore-template → 生成图
pplpack          → 打包镜像/包
pplinf           → 启动/推理/评测
aissdk           → 拉模型/算法包/远程构建
repacker         → 安装模型与 libs
```

## 8.2 项目职责表

以下版本来自本地参考快照的 `Cargo.toml`/文档，**不是所有仓的通用版本**：

| 项目 | 职责 | 事实入口 | 备注 |
| --- | --- | --- | --- |
| `megflow-building-std` | 本书主线仓 | `Cargo.toml`、`ppls/`、`configs/`、`specs/` | 工地三卡 + MC40 |
| `megflow-city-std` | 城管仓，通用目录/图模式参考 | `ppls/v4.0.1/*.graph.py`、`specs/v4.0.1/` | 4.0.1 |
| `megflow-alarm-std` | 警界/周界/行为 | `ppls/<platform>/gen_files/`、`specs/` | 图生成方式不同 |
| `megflow-safety-std` | 安监 | `ppls/{2080ti,a2,atlas}/supersafety/` | 嵌套 spec |
| `megflow-goods-std` | 物品 | `ppls/goods_video_all.graph.py` | 6.0.0 |
| `megflow-headcount-std` | 人数/过线 | `ppls/<platform>/gen_head_count_toml.py` | 平台局部生成器 |
| `megflow-mclz` | 明厨亮灶 | `ppls/.../gen_files/` | 人员抑制火焰参考，当前工地纯火焰来自安监 |
| `megflow-minor-std` | 未成年人 | `ppls/v1.0.0/minor_image.graph.py` | 仅图片 |
| `academy_of_railway_sciences` | 铁科院定制 | `ppls/v1.0.0/railway_image_with_video.graph.py` | 定制仓 |
| `safety_production` | 安全生产定制 | `ppls/v1.0.0/068safety_video_all.graph.py` | Atlas ARM 视频 |
| `megflow` | 运行时/消息/图/插件 | `flow-rs/`、`flow-message/`、`flow-plugins/` | Actor 模型 |
| `pplcore-rs` | 通用节点、AlarmV2、过滤器、legacy 推理 | `src/general_alarm_v2/v2/filters/` | 1.7.x |
| `pplcore-rs-std` | 标准视觉节点、SyncInference、Filler、dump | `src/nodes/`、`src/models/` | 0.6.x |
| `pplcore-template` | Python 图构建 DSL、优化器 | `pplcore_template/nodes/`、`graphs/` | 版本敏感 |
| `mpp-dev` | MPP Rust/FFI、旧 C++ | `mpp-rs/`、`mpp-sys/`、`include/` | 不一定是最终库 |
| `megsdk-mpp` | 新 C++ 嵌入式实现 | `include/mpp/mpp.h`、`src/mpp_*.cpp` | 平台适配 |
| `mmcv` | MegFlow C SDK（**不是 OpenMMLab MMCV**） | `mmcv-core/src/{lib,stream,callback}.rs` | 嵌入式 |
| `avrs` | 解复用/解码后端 | `src/backend/`、`src/{demux,frame}.rs` | `AVRS_BACKEND` |
| `glider-service` | gRPC 服务、流生命周期、监控 | `glider-service/`、`glider-monitor/` | 服务端 |
| `aissdk` | AIS 模型/数据/算法包/远程构建 | `ais/download.py`、`ais/modelhub/` | 导入名 `ais` |
| `pplpack` | 编译图、打 whl/镜像/pkg/tar | `pplpack/scripts/compile_graph.py` | CLI |
| `pplinf` | launcher/backend/runner/评测 | `pplinf/inference.py`、`inf/` | CLI |

> **证据（文档记录）**：`project-map.md`（核查 2026-11-18）列出 21 个顶层项目及入口；具体版本以各仓 `Cargo.toml` 为准。

## 8.3 一个仓库的“混合体”结构

算法仓不是单一语言项目：

```text
Rust crate（src/）  → 编译成 megflow.so 插件
Python 脚本（app/） → 启动图、打包、测试
配置（configs/）    → 报警规则
模型（models/）     → param.json + 二进制 + anchors
规格（specs/）      → project.toml + Dockerfile + Schema
生成图（ppls/）     → graph.py + TOML
```

它没有 `main.rs`。Rust 侧通过 `src/lib.rs::export()` 注册节点、过滤器和 Filler；Python 侧通过 `app/server.py` 构造 `megflow.Graph`。

```rust
pub fn export(workspace_dir: impl AsRef<Path>) -> flow_rs::error::Result<()> {
    pplcore_rs::export(&workspace_dir)?;
    pplcore_std::export(workspace_dir)
}
```

> **证据（源码已证实）**：`megflow-building-std / src/lib.rs`。

## 8.4 调用链：从一路视频到一条报警

```text
摄像头/文件
  → GliderServer（gRPC、解码、流生命周期）
    → FrameConverterV2（包成 FrameResult，挂布控）
      → MainGraphPreprocess（设备内存、颜色转换、整帧 item）
        → SyncInference（检测/分类/关键点）
          → Reorder（并行分支重排）
            → IoUTracker（视频）
              → SkipNodeV2（按事件分流）
                → AlarmV2（过滤链、写报警）
                  → OrderedMergeV2
                    → ToAlgoResultV2
                      → Encode
                        → GliderServer 返回
```

每一步的“谁负责”：

- 解码/网络/流：Glider + AVRS。
- 设备内存/推理：MPP。
- 帧/消息：MegFlow `flow-message`。
- 标准节点：pplcore-std。
- 报警/过滤器：pplcore-rs。
- 业务组装：算法仓的 `graph.py` 与配置。

> **证据（源码与文档交叉）**：生成 TOML 中可见 `GliderServer`、`FrameConverterV2`、`MainGraphPreprocess`、`SyncInference`、`Reorder`、`IoUTracker`、`SkipNodeV2`、`AlarmV2`、`OrderedMergeV2`、`ToAlgoResultV2`、`Encode` 节点；参考技能 `architecture.md` 给出端到端顺序。

## 8.5 边界：同名不同物

| 名字 | 是什么 | 不是什么 |
| --- | --- | --- |
| MMCV（本生态） | MegFlow C SDK，流/回调/结果结构 | OpenMMLab MMCV |
| `pplcore-rs-std` | crate `pplcore-std` | 仓库名与包名不同 |
| `mpp-dev` | Rust/FFI 与旧 C++ 参考 | 最终镜像一定使用的库 |
| `megsdk-mpp` | 新 C++ 实现 | 与旧 Rust crate 自动 ABI 兼容 |
| `flow-rs` | MegFlow 运行时 crate | Python 的 `flow` 包 |
| `glider-monitor` | HTTP 监控/画廊 | gRPC 业务服务 |
| `param.json` | 模型推理契约 | 报警配置 |
| `project.toml` | 打包规格 | 计算图运行时配置 |

## 8.6 依赖解析：源码在旁边 ≠ 会被使用

```text
Cargo.toml 声明版本
  → Cargo.lock 解析实际版本
    → 镜像构建时可能重新解析
      → 最终 .so/镜像里的版本
```

旁边的 `pplcore-rs/` checkout 不会自动覆盖 registry 依赖。`[patch]` 也只对当前 workspace 根生效，不会穿透到上层应用。第 48 章会给出完整检查方法。

## 本章检查清单

- [ ] 能把一个问题分到“算法仓 / pplcore / megflow / mpp / avrs / glider / 打包工具”。
- [ ] 知道算法仓是 Rust 插件 + Python harness，不是单一可执行文件。
- [ ] 能画出视频端到端节点顺序。
- [ ] 能说出 MMCV 在本生态中的真实含义。
- [ ] 知道源码 checkout、锁文件、镜像实际依赖可能不同。

## 练习

1. **概念题**：为什么 `pplcore-template` 的源码改动可能不影响 `pplinf` 跑的镜像？
2. **源码追踪题**：在 `Cargo.toml` 与 `Cargo.lock` 中找出 `pplcore-rs`、`pplcore-std` 的声明与锁定版本。
3. **实操题**：为 `megflow-building-std` 画一张“仓内文件 → 运行时角色”的映射表。
4. **故障诊断题**：`libmpp.so not found` 应该先查哪个项目/哪一层？给出三条证据。

## 与下一章的关系

生态地图是静态的；下一章把地图变成动态流水线，逐段解释图片与视频从输入到输出的差异。
