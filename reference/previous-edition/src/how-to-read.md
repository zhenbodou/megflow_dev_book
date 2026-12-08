# 如何使用本书

## 最终学习目标

本书培养核心框架开发维护、跨项目排障和复杂算法仓设计能力。
第1—70章是基础；要按自己的目标继续完成[第十一篇](chapters/part11/71-expert-contract.md)。
重点精读 MegFlow、pplcore-rs、pplcore-rs-std、MMCV、Glider 五项目，
每项必须亲自完成调用链解释、核心修改和反例回归，再迁移到陌生需求。
作者构建与测试通过不表示读者已经完成这些能力训练。

## 三条阅读路线

### 路线 A：零基础系统学习（推荐）

按第一篇到第十篇顺序阅读。每章先读“本章解决什么问题”，再动手做 Lab，最后用自己的话回答检查清单。按每篇的实验与验收证据推进；完全零基础通常还需要额外的编程练习和代码阅读。学习时长因基础与设备条件而异，不用固定小时数代表达到专家水平。

### 路线 B：有经验工程师的定向补课

| 你已有的背景 | 可以跳过 | 必须重点读 |
| --- | --- | --- |
| 熟悉 Linux/Python，不熟 Rust | 第 1、3 章 | 第 4、10、43、44、48 章 |
| 熟悉视觉算法，不熟工程 | 第 6、7 章 | 第 13—19、27—34、38—42 章 |
| 熟悉打包部署，不熟 MegFlow | 第 1—3 章 | 第 8—12、43—47 章 |
| 只维护单卡阈值 | 第 4、45—47 章 | 第 18、24、31、33、64 章 |
| 要做嵌入式适配 | 第 3、5 章 | 第 57—62 章，以及第 44、45 章 |

### 路线 C：按任务查书

遇到具体任务时，先看[附录 E 故障检索表](appendix/troubleshooting-index.md)与[附录 B 命令速查](appendix/cheatsheet.md)，再回到对应章节补原理。不要只复制命令；每条命令都要能说出工作目录、前置条件、输入、输出和副作用。

## 每章的固定结构

实践章节通常包含：

1. **本章解决什么问题**：用一句工程问题开篇。
2. **前置知识**：读不下去时回看哪一章。
3. **完成后你能做什么**：可验收的能力，不是“了解”。
4. **核心概念与设计原因**：先直觉，再代码，再边界。
5. **真实入口与源码位置**：仓库、相对路径、符号、核查版本。
6. **动手步骤**：命令标注工作目录与前置条件。
7. **应观察到什么**：区分真实输出与示意输出。
8. **失败时先检查哪一层**：按证据链定位。
9. **练习与迁移**：概念题、源码追踪题、实操题、故障诊断题。
10. **与前后章节的衔接**。

概念章节不强行套满十项，避免出现空小节。

## 源码引用格式

正文使用如下格式引用源码：

```text
〔源码：megflow-building-std / ppls/v3.0.0/building_bw10.graph.py :: build()〕
〔源码：megflow / flow-message/src/algo_base/frame.rs :: FrameResult〕
〔源码：pplcore-rs / src/general_alarm_v2/v2/filters/mod.rs :: describe_filter〕
```

规则：

- **记录仓库、相对路径、符号**；行号只作辅助，因为源码会漂移。
- 仓库名是逻辑名，不是作者机器上的绝对路径。实际根目录见[附录 C 源码索引](appendix/source-index.md)。
- 参考仓 `megflow_stand` 只提供通用实现与模式；当前仓 `megflow-building-std` 才是本项目行为的事实来源。
- 文档记录与源码证实分开标注。README 说的版本不一定等于镜像实际消费版本。

## 实验分层

| 层级 | 是否本次执行 | 代表 |
| --- | --- | --- |
| E0 文档构建 | 已执行 | `mdbook build` |
| E1 静态契约检查 | 已执行 | `check_book.py`、`check_sources.py`、仓库自带 `check_bw10.py` |
| E2 教学模拟 | 已执行 | `labs/minimal-pipeline` 的过滤器链模拟 |
| E3 真实图生成 | 有条件可执行，本次未重新运行 | `make graph-bw10` |
| E4 真实打包 | 未执行 | `make pack-bw10` |
| E5 真实设备推理 | 未执行 | `pplinf` + 设备 runner |
| E6 性能测量 | 未执行 | NPU/DCU 吞吐、延迟、利用率 |

**E2 通过不等于 E5 通过。** 离线模拟只能证明你对状态和过滤语义的理解，不能证明模型、解码器、动态库或设备工作正常。

验收结果使用另一组编号：A1 构建、A2 服务启动、A3 推理完成、A4 逐卡业务通过、A5 真值效果评测。
E5 表示执行过设备推理，不保证 A4 或 A5 通过。第 50 章 R1—R4 只表示排障位置，
第 53 章 D0—D6 只表示零报警诊断步骤，不能当作验收等级。

## 零基础先修与可运行示例

完全没有编程经验时，先完成[附录 K 基础实操与最小程序](appendix/foundations-workshop.md)。
其中按变量、条件、循环、函数、文件和错误处理的顺序讲 Python，再编译一个不依赖私有 crate 的 Rust 程序。
每一节都有具体输入、命令和预期输出。通过后再进入第 8—12 章。

正文含 `...`、省略字段或仅展示方法签名的代码块是**阅读片段**，不是可直接编译的文件。
完整实验以 `labs/`、`examples/` 和明确标注的运行命令为准；章节中的配置片段也不能直接替代完整生产配置。

## 约定

- “算法仓”指一个可打包、可部署的 MegFlow 算法工程；“算法卡片”指平台上的一个业务能力条目；“布控”指平台按视频流下发的运行规则 JSON。
- `pplcore-rs` 与 `pplcore-std` 是两个 Rust crate；`pplcore-template` 是 Python 图构建库；`pplpack`、`pplinf` 是 Python 工具。
- **本项目的 MMCV 是 MegFlow C SDK，不是 OpenMMLab MMCV。**
- `param.json` 是模型目录里的推理契约；报警配置是 `configs/**/{image,video}/<event>.json`；`project.toml` 是打包规格。三者不在同一层。
- 统一用“事件类型（event_type）”“目标类型（target_type）”“模型类别（category）”“阈值键（threshold key）”四个词，避免把它们都叫“事件名”。

## 构建与验证命令

```bash
# 本书根目录
mdbook build
python3 scripts/check_book.py
python3 scripts/run_labs.py
python3 scripts/check_sources.py

# 主线仓（只读检查，不修改业务代码）
cd <megflow-building-std>
python3 scripts/check_bw10.py
python3 scripts/check_layout.py
cargo fmt --check
```

`check_sources.py` 与 `run_labs.py` 的详细输出会写入 `meta/validation-record.md` 的对应小节；重新执行后请更新记录。

## 遇到不清楚的术语

先查[附录 A 术语表](appendix/glossary.md)。如果术语在正文第一次出现时没有解释，那是本书的缺陷；请把它记到你的阅读笔记里，并在维护时补上。
