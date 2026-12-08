# 多局部一致性过滤器

业务规则 `multicrop_consistency_logic.rs` 可用标准 Rust 独立测试：

```bash
# 工作目录：本书根目录。需要 rustc，不下载 crate，不运行推理。
tmpdir=$(mktemp -d)
rustc --edition=2021 --test examples/custom_filter/multicrop_consistency_logic.rs -o "$tmpdir/logic-tests"
"$tmpdir/logic-tests"
```

应有 10 个测试通过，包括严格阈值、缺失分数、非有限数、最大分数、非法计数。
二进制只写入临时目录。规则测试证明数值决策，不能证明 registry、配置、报警链或设备工作。

`multicrop_consistency_filter.rs` 是接入真实 `FilterBase` 的教学适配器。
在**算法仓练习副本**将两个 `.rs` 文件复制到 `src/filters/`，在 `mod.rs`
声明 `pub mod multicrop_consistency_filter;`，并检查仓库已依赖宏展开需要的 `inventory`。
报警配置使用 `[building]multicrop_consistency_filter`，参数为 `class_name`、`min_count`、`default_thr`。
这个输入是扁平的 `multi_crop_part_result`，不提供未消费的 `attr_domain_name` 控件。

适配器按同类有限分数计数，并写 `multi_crop_pass_count`、`multi_crop_reduced_score`。
describe 保存 PASS/DROP；计数需从 `item_metas` 查看，不会自动变成 describe 的数字字段。
新规则无跨帧状态，使用 trait 默认的 `skip/reset`；它不能接管上游 duration/cooldown 状态。

适配器已与参考源码核对签名，但未完成消费仓 crate 编译、打包或真实推理。
复制后必须执行 `cargo fmt --check`、`cargo test --locked --lib`，
补充 FrameResult→run→item_metas/describe 的集成断言，再编图、打包、正负例推理。
不能把 10 个纯函数测试写成设备验收。
