# 项目四 实现一个通用组件无法满足的过滤器

> **项目目标**：实现 `multicrop_consistency_filter`：皮肤卡不仅要求“最高分超过阈值”，还要求至少 N 个局部裁剪超过阈值。现有 `multicrop_threshold_filter` 只取最大值，无法表达“多数局部一致”。

## 项目需求

- 输入：`ItemResult.metas["multi_crop_part_result"]`；
- 参数：`class_name`、`min_count`（正整数）、`default_thr`（有限数）；
- 逻辑：
  - 统计同类别、分数 > 阈值的局部数量；
  - 数量 >= `min_count` 才保留；
  - 写 `item_metas["multi_crop_pass_count"]` 和 `multi_crop_reduced_score`；
- 阈值优先 `rule.threshold[event]`，否则 `default_thr`；
- 支持 describe；
- 单元测试覆盖 0/1/2/4 个局部通过、严格边界、缺失字段。

## 设计依据

现有过滤器：

```rust
multicrop_threshold_filter
  → max(scores) > thr
```

新需求：

```text
count(scores > thr) >= min_count
```

这是“至少 N 个局部同时达标”语义。必须比较现有组件的输入字段、聚合规则和状态，不能以“无同名过滤器”证明没有可复用能力。`best_attr_filter` 按 category 选属性最高分候选，现有 multicrop 过滤器取局部最大分；两者均不实现本需求的局部计数。使用消费版本再次核对，若已有等价能力应优先复用。

## 改动范围

```text
src/filters/multicrop_consistency_filter.rs   新增
src/filters/mod.rs                            pub mod
configs/v3.0.0/bw10/video/uncovered_skin.json 替换过滤器（项目副本）
tests/                                         新增/更新
```

不改：

- skin 模型；
- 关键点裁剪；
- 其他卡。

## 实施步骤

### 1. 写过滤器

下面是完整的教学接入文件，输入为扁平 `multi_crop_part_result`。
数值规则独立成 `multicrop_consistency_logic.rs`，两个文件都复制到练习副本的 `src/filters/`。
这份接入器经过签名核对，尚未完成消费仓编译/设备验证；纯规则测试单独验证。

```rust
{{#include ../../../examples/custom_filter/multicrop_consistency_filter.rs}}
```

纯规则实现与 10 个可执行边界测试：

```rust
{{#include ../../../examples/custom_filter/multicrop_consistency_logic.rs}}
```

### 2. 接线

```rust
// src/filters/mod.rs
pub mod multicrop_consistency_filter;
```

配置（项目副本）：

```json
{
  "process_name": "[building]multicrop_consistency_filter",
  "params": {
    "class_name": "skin.uncovered",
    "min_count": 2,
    "default_thr": 0.5
  }
}
```

### 3. 测试

```bash
# 本书根目录；只编译纯 Rust 规则，不下载依赖，不访问设备。
tmpdir=$(mktemp -d)
rustc --edition=2021 --test examples/custom_filter/multicrop_consistency_logic.rs -o "$tmpdir/logic-tests"
"$tmpdir/logic-tests"
```

预期为 `10 passed`。还需在仓副本构造 `FrameResult`，验证注册名能解析、
缺失/其他类别 meta 不通过、通过目标写出两个 meta 字段、describe 同时记录 PASS/DROP。
这些接入验证本次未执行，不能由纯函数测试替代。

### 4. 生成/打包/测试

```bash
cargo fmt --check
cargo test --locked --lib
make graph-bw10
python3 scripts/check_bw10.py
make pack-bw10
```

更新 pplinf tag，跑皮肤正例/负例。

## 证据

```text
[ ] 比较共享组件的实际输入/聚合语义，无等价能力
[ ] 注册名与配置一致
[ ] mod.rs 已声明
[ ] 单测输出
[ ] 生成 TOML 的节点参数
[ ] describe 显示 PASS/DROP，item_metas 保存 pass_count
[ ] 正例/负例
[ ] 旧过滤器未被意外替换（其他卡）
```

## 验收标准

- `min_count=2` 时，1 个局部通过不报警，2 个通过报警；
- `score == thr` 不算通过；
- 缺失 metas 的 item 不通过；
- describe 记录每个候选的 PASS/DROP；从 item_metas 核查 pass_count；
- 其他卡仍用原 `multicrop_threshold_filter`；
- 未设备验证则标注。

## 回归检查

```text
[ ] 其他 config 未引用新过滤器
[ ] 旧过滤器仍注册
[ ] 生成图其他节点未变
[ ] 打包/测试 tag 一致
[ ] 业务语义（至少 2 个局部）与产品确认
```

## 复盘问题

1. 为什么“多数局部”比“最高分”更严格？
2. 如果 `min_count > 实际局部数` 会怎样？
3. 阈值应该按事件还是固定？
4. 为什么要在 `retain` 前 describe？
5. 新过滤器是否需要状态？清理什么？

## 交付物

- 过滤器源码；
- mod.rs/配置 diff；
- 单测输出；
- 生成 TOML 片段；
- describe/测试结果；
- 回归表。
