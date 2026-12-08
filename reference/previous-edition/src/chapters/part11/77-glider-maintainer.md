# 第 77 章 在 Glider 中实现可选的严格 Pipeline 选择

> **这一节要做出的具体结果**：在真实 glider-service 源码副本中新增 `select_pipeline_name`；默认保持旧行为（未知名称允许 fallback），设置 `GLIDER_STRICT_PIPELINE_NAME` 时未知名称返回带上下文的错误；把它接进 `AnalyzeService::create_stream`。起始 helper 在严格模式仍返回 Ok，测试失败；完成版通过。
>
> **前置**：第 47、48、56 章；Rust `Result`/错误格式化。
>
> **边界**：本实验真实编译 glider-service 并运行 helper 集成测试；不启动 gRPC 服务、不创建真实流。

## 77.1 前置条件与起始状态

```bash
test -d "${MEGFLOW_STAND_ROOT:-../../../code/megflow_stand}/glider-service/glider-service/src" && echo OK
```

实验文件：

```text
labs/glider-pipeline/start/pipeline_selection.rs
labs/glider-pipeline/solution/pipeline_selection.rs
labs/glider-pipeline/tests/lab_pipeline.rs
labs/glider-pipeline/run_lab.sh
```

起始 helper：

```rust
{{#include ../../../labs/glider-pipeline/start/pipeline_selection.rs}}
```

## 77.2 先复现失败

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/glider-pipeline/run_lab.sh
```

**真实结果**：

```text
== START (expected failure) ==
running 4 tests
test strict_rejects_unknown_name_with_context ... FAILED
test strict_rejects_when_registry_is_empty ... FAILED
test result: FAILED. 2 passed; 2 failed
== SOLUTION (expected pass) ==
test result: ok. 4 passed; 0 failed
LAB OK: start failed, solution passed
```

起始 helper 永远返回 Ok，所以“严格模式拒绝未知名称”的反例失败；非严格 fallback 和合法名称两个测试仍然通过。

## 77.3 读服务端的选择路径

打开：

```text
glider-service/glider-service/src/service.rs
```

`create_stream` 的关键路径：

```rust
let params = stream::StreamParams::new(req.stream_info...)?;
let mut streams = self.streams.write().await;
...
if self.video_ppl.as_ref().map(|name| name == &params.info.pipeline_name).unwrap_or(false) {
    let stream = self.build_pipeline(true, &params).await?;
    streams.add_stream(params, stream);
} else if ... image_ppl ... {
    ...
} else {
    streams.add_lazy_stream(params);
}
```

这说明：

- `pipeline_name` 不匹配 `PPLNAME_VIDEO`/`PPLNAME_IMAGE` 时，不一定报错，而是走 lazy/fallback。
- 名称错误可能直到实际建图才暴露，或者静默用默认图。
- 需求要“严格模式”时，必须在 `create_stream` 的最早可用点验证，且默认行为不能变。

再看插件侧：

```text
megflow/flow-plugins/src/glider/pipeline.rs :: build_graph
```

它先检查 `graph_names` 是否含目标名；不含时可能 `warn` 并走默认路径。**RPC 成功不等于选中了正确业务图。**

## 77.4 完成版本逐段解释

```rust
{{#include ../../../labs/glider-pipeline/solution/pipeline_selection.rs}}
```

### 1. 默认兼容

```rust
if !strict || available.iter().any(|candidate| candidate == name) {
    return Ok(());
}
```

- `strict=false`：不改变旧行为。
- `strict=true` 且名称存在：通过。
- `strict=true` 且名称不存在：错误。

### 2. 错误上下文

```rust
Err(Error::Failure(format!(
    "strict pipeline selection: unknown pipeline {:?}; available={:?}",
    name, available
)))
```

错误里带请求名与可用名，方便定位；不要泄露无关内部配置。

### 3. 严格开关

```rust
pub fn strict_selection_enabled() -> bool {
    std::env::var("GLIDER_STRICT_PIPELINE_NAME").is_ok()
}
```

用环境变量是最小侵入方式；生产也可以改成配置/协议字段，但必须保持旧请求缺省语义。

## 77.5 接进 `create_stream`

实验脚本在 `service.rs` 的 `let mut streams = ...` 之前插入：

```rust
crate::pipeline_selection::select_pipeline_name(
    &params.info.pipeline_name,
    &self.option.pipeline_names,
    crate::pipeline_selection::strict_selection_enabled(),
)?;
```

为什么放在这里：

- `params.info.pipeline_name` 已经解析；
- `self.option.pipeline_names` 是服务启动时从图注册得到的可用列表；
- 在创建/复用流之前失败，避免创建一半状态；
- 错误会通过 `create_stream` 的 `Result` 返回给 RPC。

在 `lib.rs` 增加 `pub mod pipeline_selection;`，让集成测试可以访问。

## 77.6 验证

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand \
  ./labs/glider-pipeline/run_lab.sh
```

测试覆盖：

1. 非严格 + 未知名称 → Ok（旧行为）。
2. 严格 + 已注册名称 → Ok。
3. 严格 + 未知名称 → 错误，文本含 `typo` 和 `building_video_all`。
4. 严格 + 空列表 → 错误。

**真实结果**：start `2 passed; 2 failed`，solution `4 passed`。

## 77.7 失败分支

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `cannot find function strict_selection_enabled` | start helper 没提供该函数，但 service 已调用 | 在 helper 中补默认 false |
| `Error` 不能 `Display` | 错误类型只实现 Debug | 测试用 `{:?}`；生产中按错误类型转字符串 |
| `no test target named lab_pipeline` | `tests/` 目录不存在 | `mkdir -p tests` |
| `cannot find create_stream insertion point` | 源码版本不同 | 手动找 `let mut streams = ...` 并插入 |
| 严格模式仍 fallback | helper 返回 Ok / 环境变量名不一致 | 检查 `GLIDER_STRICT_PIPELINE_NAME` |
| 旧客户端失败 | 默认 strict=true 或字段必填 | 默认关闭，旧请求不带选项 |

## 77.8 未验证项

本实验没有：

- 启动 gRPC 服务；
- 真实 `CreateStream`/`AnalyzeImage`；
- 并发创建流/重建；
- 监控状态一致性。

这些需要真实图/模型/端口，步骤见第 47、56 章；设备结果不能由 helper 测试代替。

## 77.9 练习与完整答案

### 练习 1：合法名称大小写

要求：严格模式对 `Building_Video_All` 是否报错？当前实现是大小写敏感；测试断言报错。若不希望，改为规范化比较，但必须写兼容测试，说明旧名称行为。

### 练习 2：重复可用名称

`available` 有重复名称时仍应通过；测试：

```rust
let names = vec!["a".to_owned(), "a".to_owned()];
assert!(select_pipeline_name("a", &names, true).is_ok());
```

### 练习 3：错误不泄露列表（可选）

如果可用名称属于敏感内部信息，错误只保留请求名和数量：

```rust
Err(Error::Failure(format!("unknown pipeline {:?} ({} available)", name, available.len())))
```

代价是排障信息减少；在测试里断言不含具体内部名称。

## 77.10 迁移任务

1. 在 Glider 副本中实现一个可选严格模式；
2. 默认行为回归旧客户端；
3. 接进 `create_stream` 并返回 RPC 错误；
4. 跑 helper 测试与编译；
5. 记录真实服务/并发/监控仍未验证。

下一章把五个项目的实验串成一个复杂算法仓的逐步演进。
