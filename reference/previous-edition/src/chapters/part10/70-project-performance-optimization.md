# 项目八 对一个实际瓶颈做可复现优化

> **项目目标**：针对 AX650N 检测后处理的 NCHW→NHWC 全量拷贝，完成一次可复现优化：证明瓶颈、实现零拷贝视图、隔离新 model_type、验证数值/业务/性能。

> **说明**：本项目需要 AX650N 设备与真实模型；本书未执行设备部分。离线部分（行序测试/代码审查）可在本地完成。

## 项目需求

- 目标：降低单帧后处理时间与临时内存；
- 约束：旧 `model_type` 行为完全不变；
- 交付：基线、改动、数值对比、性能对比、回归。

## 设计依据

慢路径：

```rust
let view = ndarray.permuted_axes(...);
let owned = view.as_standard_layout().to_owned();
```

`to_owned()` 对每个输出张量做 `O(N*C*H*W)` 分配+拷贝。

优化：

```rust
fn nchw_to_nmc_view<'a>(tensor: ArrayViewD<'a, f32>) -> ArrayViewD<'a, f32> {
    let tensor = match tensor.ndim() {
        4 => {
            let (n, c, m) = {
                let s = tensor.shape();
                (s[0], s[1], s[2] * s[3])
            };
            tensor.into_shape(IxDyn(&[n, c, m])).expect("contiguous NCHW")
        }
        3 => tensor,
        _ => unreachable!(),
    };
    tensor.permuted_axes(IxDyn(&[0, 2, 1]))
}
```

## 改动范围

```text
pplcore-rs-std/src/models/detector/**_nchw.rs   新增（或等价位置）
pplcore-rs-std/src/models/mod.rs                注册
pplcore-rs-std/src/utils/parse/model.rs         新 model_type 分支
算法仓 param.json                                opt-in 新类型
```

旧文件保持不变。

## 实施步骤

### 1. 证明实际 Filler

```text
param.json model_type
  → 生成 TOML model_params.model_type
    → Model::new
      → FillerRegistry::get
        → 具体 Filler::fill
```

如果实际是 Binding Filler，不要优化 Detector。

### 2. 建立基线

- 重启进程；
- 同流/同分辨率/同目标密度；
- 记录 `cur/avg/max`；
- 分阶段计时：D2H、layout、decode、NMS、result write。

### 3. 实现视图

- 仅对 `output_format=NCHW`（4D）或 `NCM`（3D）；
- 非连续拒绝/回退；
- 保持解码/NMS/坐标/绑定逻辑不变。

### 4. 行序测试

`[1,3,2,2]`：

```text
row0 [0,4,8]
row1 [1,5,9]
row2 [2,6,10]
row3 [3,7,11]
```

断言 view 指针 == 源指针，值/顺序正确。

### 5. 隔离注册

- 新结构体名；
- `register!(New => FillerRegistry)`；
- `mod.rs` 声明；
- parser match 分支；
- `param.json` 改新类型；
- 旧文件 `git diff --exit-code` 证明未变。

### 6. 打包/设备验证

```bash
cargo fmt --check
cargo test --lib
cargo test --test param_json_parser
make pack-<platform>
```

设备：

- 同负载；
- 预热/重启；
- 对比 E2E/后处理/内存；
- 核对框/分数/类别/绑定逐项一致。

## 证据

```text
[ ] 实际 Filler 链
[ ] 基线测量
[ ] 慢路径代码位置
[ ] 视图实现/行序测试
[ ] output_format 证据
[ ] 新类型注册/parser
[ ] 旧文件哈希
[ ] 数值对比
[ ] 性能对比
[ ] 未验证项
```

## 验收标准

- 旧 model_type 行为不变（哈希/测试）；
- 新 model_type 输出数值与旧路径逐项一致；
- 行序/指针测试通过；
- 后处理时间/内存有改善（设备实测）；
- 业务报警/绑定关系不变；
- 未设备验证则明确标注。

## 回归检查

```text
[ ] 旧 Filler 文件未改
[ ] 旧 param.json 仍可用
[ ] 生成图其他节点未变
[ ] 绑定 Required/Optional 语义不变
[ ] NaN/边界处理不变
[ ] 打包/测试 tag 一致
```

## 复盘问题

1. 为什么 `permuted_axes` 不是瓶颈？
2. 零拷贝视图仍可能有哪些成本？
3. 为什么必须显式 `output_format`？
4. 如何证明旧类型完全没变？
5. 如果性能没改善，下一步 profile 什么？

## 交付物

- 基线/优化代码；
- 行序测试；
- 数值对比；
- 性能对比；
- 回归表；
- 设备未验证说明。
