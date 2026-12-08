# 第 74 章 在 pplcore-rs 中开发并验证一个可复用过滤器

> **这一节要做出的具体结果**：在真实 pplcore-rs 源码副本中新增 `[lab]category_quota_filter`：按 `category` 分组，按属性分数保留每组前 N 个；同分保留较小 `item_id`；支持 `min_score`、可选 `class_name`、缺失/NaN 拒绝；注册名可被 `make_filter` 找到。起始版本“忽略配额”，测试失败；完成版本通过。
>
> **前置**：第 27—34、44 章；Rust 的 `HashMap/HashSet/sort_by`、`Arc`、`BlobProxy` 基本用法。
>
> **工作目录**：本书根目录；真实源码：`$MEGFLOW_STAND_ROOT/pplcore-rs`（核查包装版本 1.7.103）。

## 74.1 前置条件与起始状态

```bash
test -d "${MEGFLOW_STAND_ROOT:-../../../code/megflow_stand}/pplcore-rs/src/general_alarm_v2" && echo OK
```

起始文件：`labs/pplcore-rs-filter/start/category_quota_filter.rs`；完成文件：`labs/pplcore-rs-filter/solution/category_quota_filter.rs`；测试：`labs/pplcore-rs-filter/tests/lab_filter.rs`。

先读起始实现：

```rust
{{#include ../../../labs/pplcore-rs-filter/start/category_quota_filter.rs}}
```

## 74.2 先复现失败

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/pplcore-rs-filter/run_lab.sh
```

**真实结果**：

```text
== START (expected failure) ==
running 5 tests
test keeps_top_two_per_category ... FAILED
test tie_breaks_by_smaller_item_id ... FAILED
test min_score_and_missing_attribute_drop_items ... FAILED
test result: FAILED. 2 passed; 3 failed
== SOLUTION (expected pass) ==
test result: ok. 5 passed; 0 failed
LAB OK: start failed, solution passed
```

起始失败原因：它只检查 `min_score`，完全没用 `max_per_category`，也没有按类别分组。所以 3 个合格的人全部保留，期望只保留前 2 个。

## 74.3 读过滤器接口与运行位置

### 1. `FilterBase`

打开：

```text
pplcore-rs/src/general_alarm_v2/v2/filters/mod.rs
```

```rust
pub type ItemList<'a> = Vec<&'a mut Dr<ItemResult>>;
pub type RelatedItems = HashMap<usize, Vec<ItemResult>>;

pub trait FilterBase {
    fn new(name: String, params: Value) -> Self;
    fn run(&mut self, item_results: &mut ItemList<'_>, rule: &AlarmRule,
           internal_info: &mut AlarmIntermediateInfo, related_items: &mut RelatedItems);
    fn skip(...) {}
    fn reset(&mut self) {}
    fn name(&self) -> &str { "unamed_filter" }
}
```

要点：

- `run` 在每帧/每 ROI 的过滤链里执行。
- `ItemList` 是可变引用列表，`retain` 是常见收窄方式。
- `new` 的 `params` 就是报警 JSON 里该过滤器的 `params`。
- 本过滤器无跨帧状态，不需要 `skip/reset`。

### 2. 注册和查找

```rust
pub struct FilterItem(pub &'static str, pub FilterCreator);
inventory::collect!(FilterItem);

pub fn make_filter(filter_type: &str, filter_config_value: Value) -> DynFilterProcess {
    for item in inventory::iter::<FilterItem> {
        if item.0 == filter_type { return (item.1)(filter_config_value); }
    }
    panic!("[{filter_type}] not in registry, ...");
}
```

因此，`register_filter_v2!("[lab]category_quota_filter", ...)` 的字符串必须与配置/测试的 `make_filter` 参数完全一致。

### 3. 属性在哪里

打开：

```text
megflow/flow-message/src/algo_base/base.rs
```

```rust
pub struct Classify {
    pub class_names: Arc<[String]>,
    pub scores: BlobProxy<f32>,
    pub pred_index: Option<usize>,
}
```

`ItemResult.classified_results: HashMap<String, Classify>`。域键（如 `age`）由模型 `param.json` 的 `domain_name` 写入；过滤器只读这个键。

## 74.4 完成版本逐段解释

```rust
{{#include ../../../labs/pplcore-rs-filter/solution/category_quota_filter.rs}}
```

### 1. 参数解析

```rust
domain_name: params["domain_name"].as_str().unwrap().to_owned(),
class_name: params["class_name"].as_str().map(str::to_owned),
min_score: params["min_score"].as_f64().unwrap_or(0.0) as f32,
max_per_category: params["max_per_category"].as_u64().unwrap_or(1) as usize,
```

- `domain_name` 必填，缺失就 panic；这比静默使用错误默认值更容易发现配置错误。
- `class_name` 可选：指定时只比较该类；省略时取域内最高分。
- `min_score` 默认 0；`max_per_category` 默认 1。

### 2. 取分

```rust
if attr.class_names.len() != attr.scores.as_slice().len() { return None; }
if scores.iter().any(|score| !score.is_finite()) { return None; }
if let Some(class_name) = &self.class_name {
    let index = attr.class_names.iter().position(|name| name == class_name)?;
    Some(scores[index])
} else {
    scores.iter().copied().max_by(f32::total_cmp)
}
```

- 长度不一致说明属性损坏，拒绝。
- NaN/Inf 会让排序不稳定，拒绝。
- `class_name` 必须精确匹配；找不到就丢弃该 item。
- 未指定类别时用 `total_cmp`，避免 `partial_cmp` 的 NaN 分支。

### 3. 分组与配额

```rust
let mut by_category: HashMap<String, Vec<(usize, f32)>> = HashMap::new();
...
candidates.sort_by(|a, b| b.1.total_cmp(&a.1).then(a.0.cmp(&b.0)));
for (item_id, _) in candidates.into_iter().take(self.max_per_category) {
    keep.insert(item_id);
}
```

- 先按类别分组，配额才是“每类前 N”。
- 分数降序；同分用 `item_id` 升序，保证确定性。
- 用 `item_id` 而不是 `category+track`：本过滤器只选择本帧候选，不需要跨帧身份。

### 4. describe 与 retain

```rust
if *PPLCORE_RS_DESCRIBE {
    for item in item_results.iter() {
        describe_filter(self.name.clone(), item.item_id,
                        keep.contains(&item.item_id), internal_info);
    }
}
item_results.retain(|item| keep.contains(&item.item_id));
```

必须在 `retain` 前记录，否则被丢弃的候选没有证据。

## 74.5 验证

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/pplcore-rs-filter/run_lab.sh
```

测试内容：

1. `max_per_category=2` 时 3 个人只留前 2。
2. 同分保留较小 `item_id`。
3. 不同 `category` 各留 1 个。
4. `min_score` 与缺失属性都丢弃。
5. NaN 分数拒绝。

**真实结果**：start `2 passed; 3 failed`，solution `5 passed`。

## 74.6 失败分支

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `[lab]category_quota_filter not in registry` | 模块没加进 `without_status/mod.rs` 或注册名不一致 | 检查脚本追加的 `pub mod` 与 `register_filter_v2!` |
| `params["domain_name"]` panic | 测试 JSON 缺必填键 | 在测试里先补键；生产中在 `new` 里给出带上下文的 panic/默认 |
| `Arc<[String]>` 类型不匹配 | 用了 `Vec<String>` | `Arc::from(vec![...])` |
| `BlobProxy<f32>` 构造失败 | 传了 `&[f32]` | `BlobProxy::from(vec![...])` |
| 测试单独跑通过、一起跑失败 | 全局 `ID_COUNTER` 让 item_id 不固定 | 断言相对顺序/集合，不写死 0/1/2 |
| `retain` 后 describe 为空 | 先 retain 再记录 | 先收集 `keep`，describe，再 retain |
| start 也全过 | 测试没覆盖配额/同分 | 增加“3 个合格只留 2 个”的反例 |

## 74.7 与通用组件的关系

生产需求先查：

```text
best_attr_filter   每类保留最高分 1 个
threshold_filter   分数阈值
best_rect_filter   每类最佳框
```

本实验是“每类前 N 个”的训练实现；如果生产只需要“每类 1 个”，应优先复用 `best_attr_filter`。**不要因为会写自定义过滤器就绕过通用组件。**

## 74.8 练习与完整答案

### 练习 1：拒绝 `max_per_category == 0`

在 `new` 中：

```rust
let max_per_category = params["max_per_category"].as_u64().unwrap_or(1) as usize;
assert!(max_per_category > 0, "max_per_category must be > 0");
```

测试：

```rust
#[test]
#[should_panic(expected = "max_per_category")]
fn zero_quota_is_rejected() {
    let _ = make_filter("[lab]category_quota_filter",
        json!({"domain_name":"age","max_per_category":0}));
}
```

### 练习 2：支持回归域

需求：`classified_results` 没有该域时，尝试 `regressed_results`，其 `tags/scores` 结构不同。

参考代码：

```rust
fn score(&self, item: &ItemResult) -> Option<f32> {
    if let Some(attr) = item.classified_results.get(&self.domain_name) {
        // 前面的分类逻辑
    }
    let attr = item.regressed_results.get(&self.domain_name)?;
    if attr.tags.len() != attr.scores.as_slice().len() { return None; }
    let scores = attr.scores.as_slice();
    if scores.iter().any(|s| !s.is_finite()) { return None; }
    if let Some(name) = &self.class_name {
        attr.tags.iter().position(|t| t == name).map(|i| scores[i])
    } else {
        scores.iter().copied().max_by(f32::total_cmp)
    }
}
```

测试：构造 `Regression { tags: Arc::from(vec!["pf".to_owned()]), scores: BlobProxy::from(vec![0.6f32]) }`，断言 `class_name: "pf"` 时保留。

### 练习 3：解释多流状态

本过滤器无状态；如果把它改成“每流每类别配额”，需要新增什么键？答案：至少 `stream` 维度（若实例共享），以及 `frame_id` 的清零/覆盖策略；还要在 `skip/reset` 清理。当前实现只处理单帧 `ItemList`，不应虚构跨流状态。

## 74.9 迁移任务

1. 在 pplcore-rs 副本中新增一个过滤器；
2. 先写一个旧行为会失败的反例；
3. 确认注册名、参数、属性域、return 语义；
4. 跑单测与 describe；
5. 说明它为什么不能直接用通用组件替代。

下一章进入 pplcore-std：把后处理 `Filler` 注册到真实 registry，并用测试证明结果写到正确域。
