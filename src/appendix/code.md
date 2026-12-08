# 同一份Rust工程的完整源码

下面是正文一直构建的同一份参考工程。每个文件包含必要import、类型外壳和回归测试，可用来核对正文中的新增片段。先在/tmp/my-road自己实现；使用恢复工具时它会保留你的旧文件，并明确标为参考答案。

```bash
cargo test --offline --manifest-path labs/one-road/Cargo.toml
cargo run --offline --manifest-path labs/one-road/Cargo.toml -p mini-warehouse -- /tmp/one-road-output
```

第二条命令真实编码12张PNG请求，在服务入口解码后进入图；结果为12帧、16候选、8检测、2报警。需要ffmpeg在PATH中，运行时不是gRPC服务。

## 工作区和图

```toml
{{#include ../../labs/one-road/Cargo.toml}}
```

```text
{{#include ../../labs/one-road/graph.flow}}
```

每个crate的Cargo.toml仅包含相邻path依赖，离线不需要下载第三方crate。类型化服务与线性图是教学选择，真实MegFlow TOML和Glider proto不是这个格式。

## mini-flow：信封、注册、解析、通道和关闭

```rust
{{#include ../../labs/one-road/mini-flow/src/lib.rs}}
```

## mini-service：送入、解码边界与配对

```rust
{{#include ../../labs/one-road/mini-service/src/lib.rs}}
```

## mini-vision：像素、codec、Tensor、模型适配与NMS

```rust
{{#include ../../labs/one-road/mini-vision/src/lib.rs}}
```

## mini-rules：跟踪、ROI、时长与冷却

```rust
{{#include ../../labs/one-road/mini-rules/src/lib.rs}}
```

## mini-warehouse：节点适配与注册

```rust
{{#include ../../labs/one-road/mini-warehouse/src/lib.rs}}
```

## 应用入口：同时送与收，产出结果

```rust
{{#include ../../labs/one-road/mini-warehouse/src/main.rs}}
```

## 第36章C入口实验的完整代码

它为同一类图建立另一种入口，只验证教学ABI；不是MMCV的真实ABI。

```c
{{#include ../../labs/c-abi/sdk.h}}
```

```rust
{{#include ../../labs/c-abi/sdk.rs}}
```

```c
{{#include ../../labs/c-abi/client.c}}
```

在书根目录运行：

```bash
mkdir -p /tmp/road-abi
rustc --edition=2021 --crate-type cdylib labs/c-abi/sdk.rs -o /tmp/road-abi/liblesson.so
cc -std=c11 -Wall -Wextra -Werror labs/c-abi/client.c -L/tmp/road-abi -llesson -Wl,-rpath,/tmp/road-abi -o /tmp/road-abi/client
/tmp/road-abi/client
```

预期copied input; callback drained; count=1; closed send rejected。不能把这个通过结论外推到真实MMCV回调释放安全。
