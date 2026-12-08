# 第 34 章 describe：为每个候选对象留下证据

> **本章解决什么问题**：零报警时，你需要知道候选被哪个过滤器、以什么理由丢弃。`describe` 把每个候选的 PASS/DROP 写入中间状态，最终变成 `FilterInfo`。没有它，只能靠猜。

> **前置知识**：第 27、29、30 章。  
> **完成后你能**：开启 describe，读懂每个候选的过滤证据，并在自定义过滤器中正确实现。

## 34.1 两个 describe 环境变量

```text
PPLCORE_RS_DESCRIBE     pplcore-rs 的报警过滤器 describe
PPLCORE_STD_DESCRIBE    pplcore-std 的标准节点/模型/图像操作 describe
```

它们独立：

- 只开 `PPLCORE_RS_DESCRIBE`，标准模型节点不会输出 describe。
- 只开 `PPLCORE_STD_DESCRIBE`，报警过滤链不会输出 describe。
- 需要全链路时两个都开。

> **证据（源码已证实）**：`pplcore-rs / src/lib.rs :: PPLCORE_RS_DESCRIBE`；`pplcore-rs-std` 的 `PPLCORE_STD_DESCRIBE`；`describe_filter` 在 filters/mod.rs。

## 34.2 工作原理

过滤器：

```rust
if *pplcore_rs::PPLCORE_RS_DESCRIBE {
    for item in item_results.iter() {
        describe_filter(
            self.name.to_owned(),
            item.item_id,
            keep_ids.contains(&item.item_id),
            internal_info,
        );
    }
}
item_results.retain(|item| keep_ids.contains(&item.item_id));
```

`describe_filter`：

```rust
pub fn describe_filter(
    name: String,
    item_id: usize,
    result: bool,
    info: &mut AlarmIntermediateInfo,
) {
    info.item_filter_status
        .entry(item_id)
        .or_default()
        .push((name, result));
}
```

最终 `GeneralAlarm` 把 `item_filter_status` 转成 `FilterInfo`，随报警结果输出。

> **证据（源码已证实）**：`pplcore-rs / src/general_alarm_v2/v2/filters/mod.rs :: describe_filter`；`AlarmIntermediateInfo.item_filter_status`。

## 34.3 必须在 `retain` 之前

错误写法：

```rust
item_results.retain(|item| keep_ids.contains(&item.item_id));
if describe {
    for item in item_results.iter() { ... }  // 只剩通过的
}
```

问题：被丢弃的候选已经不在列表里，describe 看不到它们。

正确写法：

```rust
if describe {
    for item in item_results.iter() {
        describe_filter(..., keep_ids.contains(&item.item_id), internal_info);
    }
}
item_results.retain(|item| keep_ids.contains(&item.item_id));
```

**证据要覆盖“被丢弃的候选”，否则无法解释零报警。**

## 34.4 输出长什么样

理想情况下，每个候选有一条：

```text
candidate item=17 category=body score=0.92 track=42
  itemresult_filter        PASS
  rect_size_filter         PASS
  multicrop_threshold_filter DROP reduced=0.42 thr=0.50
```

真实输出格式取决于 `FilterInfo` 的序列化与平台展示。核心是：

- 候选身份（item/track/category/score）。
- 过滤器名。
- PASS/DROP。
- 可选细节（分数、阈值、ROI）。

## 34.5 开启方式

### pplinf runner 环境

```yaml
runner:
  environments:
    PPLCORE_RS_DESCRIBE: "1"
    PPLCORE_STD_DESCRIBE: "1"
    RUST_LOG: debug
```

### 直接启动

```bash
PPLCORE_RS_DESCRIBE=1 PPLCORE_STD_DESCRIBE=1 RUST_LOG=debug \
python3 app/server.py --toml ... --glider
```

**环境变量在进程启动时读取。** 中途 export 不会生效；`lazy_static`/`OnceLock` 缓存后更不会。

> **证据（文档记录）**：技能参考 `algorithm-warehouse-maintenance.md` 的 Custom Filter Describe 小节；`PPLCORE_RS_DESCRIBE` 是 `lazy_static`。

## 34.6 自定义过滤器的 describe

如果你实现了 `run`，但没有 describe：

- 该过滤器不会出现在 `item_filter_status`；
- 候选在它这里消失时，没有证据。

补法：

```rust
fn run(&mut self, item_results: &mut ItemList<'_>, rule: &AlarmRule,
       internal_info: &mut AlarmIntermediateInfo, _: &mut RelatedItems) {
    let mut keep = Vec::new();
    for item in item_results.iter() {
        let ok = ...;
        if ok { keep.push(item.item_id); }
    }
    if *pplcore_rs::PPLCORE_RS_DESCRIBE {
        for item in item_results.iter() {
            describe_filter(self.name.clone(), item.item_id,
                            keep.contains(&item.item_id), internal_info);
        }
    }
    let keep_set: std::collections::HashSet<_> = keep.into_iter().collect();
    item_results.retain(|item| keep_set.contains(&item.item_id));
}
```

如果过滤逻辑本身是 `retain`，先收集 `keep_ids` 再 describe。

## 34.7 describe 与性能

describe 是调试功能：

- 每个候选、每个过滤器都记录；
- 高密度场景会产生大量数据；
- 可能影响延迟/内存。

**生产默认关闭。** 只在复现/验收时开启，完成後关闭并重启。

## 34.8 describe 能回答/不能回答的问题

能：

- 候选被哪个过滤器丢弃。
- 过滤器顺序。
- 阈值/分数（如果过滤器写了 detail）。

不能：

- 模型为什么没检出（需要 `PPLCORE_STD_DESCRIBE`/dump）。
- 解码/预处理是否正确（需要 dump）。
- 平台为什么没下发规则（需要布控日志）。
- 性能瓶颈（需要计时/监控）。

**describe 是过滤链证据，不是全链路证据。**

## 34.9 一个排障流程

```text
零报警
  → 开 describe + RUST_LOG=debug
    → 找目标帧/目标 item
      → 看它停在哪一步
        → 该步的输入字段是否存在
          → 回到模型/配置/布控
```

如果 describe 里根本没有该 item：

- 上游没产出（检测/跟踪/绑定）；
- 或 `itemresult_filter` 之前就丢了；
- 或事件没被调度（fps/skip）。

## 本章检查清单

- [ ] 能说出两个 describe 环境变量的分工。
- [ ] 知道必须在 `retain` 前记录。
- [ ] 能给自定义过滤器补 describe。
- [ ] 知道 describe 是调试功能，生产默认关闭。
- [ ] 能说出 describe 不能回答的问题。

## 练习

1. **概念题**：为什么 describe 必须在 `retain` 之前？
2. **源码追踪题**：在 `template_relation_filter.rs` 中找到 describe 分支，说明它记录了什么。
3. **实操题**：给第 29 章的 `MyFilter` 补上 describe。
4. **故障诊断题**：开了 `PPLCORE_RS_DESCRIBE` 但没有输出，列出至少四条原因。

## 与下一章的关系

单个仓的报警链讲完，进入跨仓复用与完整交付。第 35 章先建立算法仓家族地图。
