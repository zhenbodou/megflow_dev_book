# 第 62 章 AX650N NCHW/NCM 后处理优化

> **本章解决什么问题**：检测后处理里常见的 `permuted_axes(...).as_standard_layout().to_owned()` 会对每个输出张量做一次 `O(N*C*H*W)` 分配+拷贝。AX650N 的 NCHW/NCM 输出可以用逻辑视图避免这次拷贝，但必须保持业务语义与数值完全一致。

> **前置知识**：第 6、22、44、61 章；Rust ndarray 基础。  
> **完成后你能**：识别慢路径、实现零拷贝视图、隔离新 model_type、验证行序与性能。

## 62.1 慢路径

```rust
let view = match ndarray.ndim() {
    4 => ndarray.permuted_axes(IxDyn(&[0, 2, 3, 1])),
    3 => ndarray.permuted_axes(IxDyn(&[0, 2, 1])),
    _ => unreachable!(),
};
let owned = view.as_standard_layout().to_owned();
```

- `permuted_axes` 通常只改元数据。
- `as_standard_layout().to_owned()` 分配并拷贝所有元素。
- 每个输出张量、每个特征层、每次推理都做一次。
- 临时内存/带宽/延迟都增加。

**先证明这条路径真的在跑。** 同名的另一个 Filler/节点可能不是实际消费者。

## 62.2 零拷贝 NMC 视图

```rust
fn nchw_to_nmc_view<'a>(tensor: ArrayViewD<'a, f32>) -> ArrayViewD<'a, f32> {
    let tensor = match tensor.ndim() {
        4 => {
            let shape = tensor.shape();
            let (n, c, m) = (shape[0], shape[1], shape[2] * shape[3]);
            tensor.into_shape(IxDyn(&[n, c, m]))
                .expect("NCHW output should be contiguous")
        }
        3 => tensor,
        _ => unreachable!(),
    };
    tensor.permuted_axes(IxDyn(&[0, 2, 1]))
}
```

映射：

```text
[N,C,H,W] → [N,C,M] → [N,M,C]
```

`M = H*W`。没有分配/拷贝，但候选行是 strided 的；大通道/不同访问模式可能让 stride/cache 成本上升，**必须实测**。

## 62.3 行序测试

对 `[1,3,2,2]`，元素按 NCHW 线性排列：

```text
0 1 2 3   (c0,h0w0..h1w1)
4 5 6 7   (c1)
8 9 10 11 (c2)
```

NMC 视图的行（M 维）应为：

```text
row0: [0, 4, 8]
row1: [1, 5, 9]
row2: [2, 6, 10]
row3: [3, 7, 11]
```

测试：

- view 指针等于源指针；
- 每行值/顺序正确；
- 3D NCM 也正确；
- 非连续输入必须拒绝/回退。

## 62.4 `output_format` 必须显式

优化分支通常要求：

```json
"output_format": "NCHW"
```

或 3D 的 `"NCM"`。

如果缺失且实现默认 NHWC，优化分支不会走，**且不会报错**。不要为了触发优化伪造格式；格式必须与模型真实输出一致。

## 62.5 隔离新 model_type

要求“不影响旧模型”时：

```text
DetectorAnchorNCHWBase
  → DetectorAnchorNCHWBaseWithAnchorFile
  → DetectorAnchorNCHWBaseWithoutAnchorFile

GeneralBindingDetNCHW / GeneralBindingNCHW
  → 独立 Binding 实现
```

步骤：

1. 复制旧 Filler 逻辑到新文件。
2. 新结构体名注册到 `FillerRegistry`。
3. `mod.rs` 声明（否则 inventory 不链接）。
4. `src/utils/parse/model.rs` 的所有 match 分支加新类型。
5. `param.json` 的 `model_type` 改为新类型。
6. 保留旧文件字节不变（在仓库原本干净/差异均属于自己时）。

验证旧文件：

```bash
git diff --exit-code HEAD -- path/to/original.rs
git hash-object path/to/original.rs
git rev-parse HEAD:path/to/original.rs
```

## 62.6 业务语义不能变

保持：

- 输出名/类别顺序/映射偏移；
- anchor 与特征层顺序；
- 阈值/归一化/NMS；
- 坐标投影/边界；
- Binding Required/Optional 关系；
- 结果写入字段。

Binding 优化中：

- 缓存主目标分数/centerness；
- Required 复用；
- Optional 只算自己的 bind score；
- NaN 边界用 `if !(score * ctrness >= threshold) { continue; }`。

## 62.7 验证

```bash
cargo fmt --check
git diff --check -- <changed tracked files>
cargo test --lib
cargo test --test param_json_parser
```

未跟踪的新文件要显式 `cargo fmt --check`/编译；`git diff --check` 不检查它们。

性能：

1. 重启监控。
2. 同负载/同目标密度。
3. 对比 `cur/avg/max`。
4. 分阶段计时：`tensor_to_host`、layout、decode、NMS、result write。
5. 如果仍高，继续 profile，不要假设 layout 仍是瓶颈。

## 62.8 本仓的相似点

`src/models/bw10_fire_detector.rs` 的 `fill()` 对非 NHWC 输出做：

```rust
let permuted_ndarray = ndarray.permuted_axes(...);
let final_ndarray = permuted_ndarray.as_standard_layout().to_owned();
```

这是 BW10 火焰 Filler，不是 AX650N 优化目标；但它展示了同一种慢路径模式。若要在本仓做类似优化，必须：

- 证明实际消费的是该 Filler；
- 新建 opt-in 类型；
- 保持旧类型不变；
- 重新生成/打包；
- 设备实测。

**本书未在本仓实施该优化。**

## 62.9 常见错误

| 错误 | 后果 |
| --- | --- |
| 优化了同名但非实际 Filler | 无效果 |
| 缺 `output_format` | 走慢路径 |
| 伪造格式 | 数值错 |
| 视图后假设连续 | 越界/错行 |
| 新类型未加 mod.rs | 注册不到 |
| 旧文件被改 | 影响旧模型 |
| 只看速度不核对数值 | 业务回归 |

## 本章检查清单

- [ ] 能识别慢路径。
- [ ] 能写出 NMC 视图与行序测试。
- [ ] 知道 `output_format` 必须显式。
- [ ] 能隔离新 model_type。
- [ ] 知道先证明瓶颈再优化。

## 练习

1. **概念题**：为什么 `permuted_axes` 本身不是瓶颈？
2. **源码追踪题**：在 `bw10_fire_detector.rs` 中找到 `as_standard_layout().to_owned()`。
3. **实操题**：为 `[1,3,2,2]` 写出 NMC 行序并写测试。
4. **诊断题**：优化后速度没变，列出“是否走优化分支/是否实际 Filler/是否仍有 D2H 拷贝”检查。

## 与下一章的关系

底层与性能讲完，进入综合项目。第 63 章从“阅读一张真实卡片”开始，把全书能力串起来。
