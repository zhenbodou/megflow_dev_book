# 第 72 章 把“熟悉全部代码”变成可追踪的源码地图

> 目标：能按职责定位陌生实现，并区分“看过”“能追踪”“能安全修改”。
> 证据来自本地源码目录、manifest 与版本；目录清单不是逐行阅读证明。

## 72.1 先画两个方向的地图

纵向地图表示一次处理穿过哪些层：

```text
Glider RPC / MMCV C API
  → 请求/流适配 → MegFlow 图、Actor、Envelope
  → pplcore-std 预处理/推理/Filler
  → flow-message 结果
  → pplcore-rs AlarmV2/过滤/后处理
  → 输出适配 → 调用方
```

横向地图表示同一职责的不同实现：SyncInference/异步推理、旧 ModelItem/新 Filler、
Glider/MMCV、MPP 两个 C++ 实现、AVRS 两类解码后端。
先证明当前用哪条路径，再读相似名字的实现。把没被消费的实现改对，也不会修复当前故障。

## 72.2 五个项目的模块精读顺序

| 项目 | 第一轮：接缝 | 第二轮：实现 | 第三轮：改动与反例 |
| --- | --- | --- | --- |
| megflow | flow-message、node/graph/config 对外类型 | flow-derive、channel、shared、动态端口、Python/CFFI | 类型错误图、clone/路由、关闭与背压 |
| pplcore-rs | AlarmRule、AlarmV2、FilterBase/PostprocessBase | dynamic_options、general_alarm、with/without_status、旧模型节点 | 参数丢失、状态隔离、帧报警和旧分支 |
| pplcore-rs-std | parse/model、Filler、SyncInference | models/model、BatchInput、cache/shadow、ImageOp、具体 Filler | batch配对、数值域、布局、可选诊断 |
| mmcv | interface.h、common_struct.h、结果结构 | lib/convert、stream、dispatcher、callback、monitor | 空指针/长度、flush、生命周期、C调用方 |
| glider-service | proto、Pipeline/PipelineBuilder | service、stream、插件适配、monitor/register/handler | 流选择、重建/取消、状态共享、协议兼容 |

每轮都读测试、构建配置与 feature，不能只读 src 主函数。
实现能否编译、是否被链接、是否进入镜像、是否触发，是四个不同问题。

## 72.3 自动生成全范围清单

本书 `scripts/source_study.py` 遍历参考集合与主线仓，登记自有源码、构建入口与契约文件。
跳过目录的规则写入报告：例如 .git、target、dist、第三方依赖和模型转换载荷。
MPP 的自有 vendor 适配源码不会因为目录叫 vendor 而被整体排除。
厂商二进制闭源内部不在“可精读自有代码”范围，但 ABI、调用行为和失败边界必须掌握。

```bash
# 本书根目录。只读源码，输出到指定 JSON；移动书后用环境变量指定源码根。
python3 scripts/source_study.py index --output /tmp/my-source-inventory.json
```

已有作者快照为 meta/source-study-inventory.json，汇总见[源码范围统计](../../appendix/source-study-scope.md)。
清单有文件哈希，但所有读者掌握度仍未登记，不能据清单数量声称已经精通。

## 72.4 每个源码单元写什么

为一个文件建立笔记，必须包括：

- 所属模块、入口和上游调用者，最终消费的 crate/feature。
- 关键类型、状态、所有者、锁、数据与时间单位。
- 三个不变量，以及违反它们的最小反例。
- 成功路径、空输入、跳过、超时、取消/关闭、异常路径。
- 一项可独立实现的修改与兼容风险。
- 运行/编译证据，或者具体未运行条件。

例如读 SharedRunner，只写“共享节点节省内存”不合格。
至少要追 load_static 生成几个 Actor、输入/输出如何连、transfer_addr 如何回传、
哪个环节可能保留流引用，以及关闭时谁等待谁。

## 72.5 个人进度账本

在自己的练习目录建立 ledger.json，key 为 `repo::relative/path`：

```json
{
  "megflow::flow-rs/src/node/mod.rs": {
    "state": "traced",
    "sha256": "从当前 inventory 复制此文件哈希",
    "explanation": "节点和子图分别按何种 registry 查找",
    "call_chain": "translate_node -> inputs/outputs；load_static -> constructor",
    "invariants": ["端口类型一致", "registry 键一致", "cloned 实例数由实际配置决定"],
    "note": "notes/load-static.md"
  }
}
```

这是结构示例，不能原样当作完成记录。先写真笔记，再填当前真实哈希。

```bash
python3 scripts/source_study.py check --inventory /tmp/my-source-inventory.json \
  --ledger /tmp/my-study/ledger.json --notes-root /tmp/my-study
```

检查器只核对证据字段和文件是否存在，无法代替技术答辩。
check针对提供的inventory快照检查；每次更新源码后先重新index，再校验账本。源码哈希变化则应重访，不能沿用旧版本的验证等级。

## 72.6 定位训练与参考解法

训练者给一个陌生字段，例如 `cloned`、`model_type`、`targetTypes`、`user_data`，
不提供文件路径。你要交付声明→变换→消费者→输出/失败的双向路线。
参考方法：全范围查标识，区分声明和使用；先追调用者确认有效版本，
再在消费者处构造边界输入验证。找到第一次出现的位置不算完成。

通过条件：能解释一个正常路径及一个失败/关闭路径，并在源码中证明每一跳。
不会的模块进入下一轮精读清单，而不是用“已经看过整个项目”覆盖缺口。
