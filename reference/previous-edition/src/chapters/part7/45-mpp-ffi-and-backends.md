# 第 45 章 MPP：Rust FFI、C++ 实现与动态库

> **本章解决什么问题**：模型推理、图像缩放、解码最终都落到 MPP。仓库里有 `mpp-dev`、`megsdk-mpp` 两个实现，名字都产出 `libmpp.so`。搞错来源/ABI，就会出现“编译通过、运行崩溃/找不到符号”。

> **前置知识**：第 1、6、44 章。  
> **完成后你能**：说清 MPP 的 C ABI、Rust 封装、动态加载与两个实现的边界。

## 45.1 两层 API

```text
C ABI：include/mpp/api.h
  217 个 mpp*V0 函数
  不透明句柄 mppTensor_t/mppImage_t/mppModel_t/mppSession_t/mppContext_t
  枚举 MPP_IMAGE_FORMAT_*/MPP_DATA_TYPE_KIND_*

C++ 封装：include/mpp/mpp.hpp
  Tensor/Image/Model/Session

Rust：
  mpp-sys  bindgen + libloading
  mpp-rs   安全封装，crate 名 mpp
```

> **证据（源码已证实）**：`mpp-dev / include/mpp/api.h`、`mpp-dev / mpp-sys/build.rs`、`mpp-dev / mpp-rs/src/lib.rs`。

## 45.2 动态加载

`mpp-sys`：

```text
bindgen over api.h/debug.h
no_copy for opaque structs
unless feature "static":
  .dynamic_library_name("mpp")
```

`load(path)` 用 `libloading` 加载；`api()` 找不到时 panic：

```text
dynamic library [mpp] is not found
```

特性：

- `static`：静态链接 `mpp`/`mpp_core`/`mpp_naive`/`mpp_vendor_*`。
- `mc40`：平台相关。

`mpp-rs::initialize()` 调 `mppContextCreateV0`；`get_version()` 调 `mppContextGetVersionV0`。

## 45.3 核心对象

```text
Tensor：alloc/load_npy/sync/sync_to_array/reshape/slice/cast/dump_npy
Image：ImageBuilder(height,width,format,memory_node)/to_tensor/to_image/from_rgb
Model：load_from_path/load_from_bytes(executor,path,ty)
Session：create(max_batch)/config/bind_input/output/execute/take_output
```

典型生命周期：

```text
Model::load_from_path
  → create_session(max_batch)
    → bind_input/bind_output
      → execute
        → take_output
```

**谁分配、谁释放、同步/异步**是 FFI 排障的核心。

## 45.4 vendor 后端

`mpp-dev/src/vendor/`：

```text
ascend, ax620, ax630, corex, cuda, hi35xx,
ingenic, naive, rv11xx, ssc37x
```

`scripts/build.py` 预设：

```text
mc40-1.5.1/1.13.0 → ax630a
mc20 → ax620a
t40/t41/a1 → ingenic
sigmastar377 → ssc377
cuda-* → cuda
rv1109/1126 → rv11xx
atlas → ascend310p
corex → corex
```

**设备字符串到后端的映射不是唯一真相**；以实际构建脚本/打包库为准。

## 45.5 `megsdk-mpp`：独立实现

```text
C++17, CMake >= 3.15.2
-DPLAT_HOST 选择 toolchains/${PLAT_HOST}.toolchain.cmake
构建 libmcvsdk_hal.so，再构建 libmpp.so
安装到 output/${PLAT_HOST}/{include,lib}
```

平台：

```text
sigmastar377/379, hi3516cv610, hi3402, hi3519dv500,
bm1684, ax650n, ax620q, ax615
```

HAL：

```text
Image/Mat/Blob/ModelInterface/SessionInterface/MatProc
platform.h: MgvPlatformInit/MgvDeviceInit
```

## 45.6 两个实现能互换吗

**不能默认互换。**

- 两者是独立代码库，没有共享构建/子模块。
- 都产出 `libmpp.so`、同名符号前缀，但头文件/符号集有差异（例如 `mppWhereV0`、`MPP_DATA_TYPE_KIND_BOOL`）。
- `mpp-sys` 的 bindgen 绑定的是 `mpp-dev` 的头文件。
- ABI/结构体布局/枚举值必须逐项验证。

正确做法：

1. 确认镜像里的 `libmpp.so` 来自哪个实现/版本。
2. 确认 Rust crate 的 bindgen 头文件与库匹配。
3. 用 `readelf`/`strings`/符号检查。
4. 不把“新实现”当“自动兼容”。

## 45.7 `MPP_LIB_PATH` 与加载顺序

本仓：

```toml
MPP_LIB_PATH = "$WORKDIR/libs/libmpp.so"
LD_LIBRARY_PATH = "$WORKDIR/libs/mavc/lib:$WORKDIR/libs:$LD_LIBRARY_PATH"
```

PPLCore 加载器可能：

```text
MPP_LIB_PATH
  → Python/workspace 位置
    → LD_LIBRARY_PATH 的库名
```

不同版本可能不同。**看实际加载器实现，而不是猜。**

## 45.8 常见故障

| 现象 | 首查 |
| --- | --- |
| `dynamic library [mpp] is not found` | 文件、`MPP_LIB_PATH`、`LD_LIBRARY_PATH`、`/proc/<pid>/maps` |
| `undefined symbol` | 库/头文件/crate 版本不匹配 |
| `wrong ELF class` | x86/ARM 混用 |
| `GLIBC_2.25 not found` | 构建缓存/宿主 glibc |
| 模型加载后崩溃 | 结构体布局/枚举/ABI |
| 图像花屏 | stride/format/内存域 |

## 45.9 最小检查命令

```bash
file libs/bw10/libmpp.so
readelf -h libs/bw10/libmpp.so | grep -E 'Class|Machine'
readelf -d libs/bw10/libmpp.so | grep -E 'NEEDED|RPATH|RUNPATH'
strings libs/bw10/libmpp.so | grep -E 'mppContext|mppModel|GLIBC'
grep -E 'libmpp' /proc/<pid>/maps
```

## 本章检查清单

- [ ] 能说出 C ABI/C++/Rust 三层。
- [ ] 知道 `mpp-sys` 如何动态加载。
- [ ] 能列出核心对象生命周期。
- [ ] 知道两个实现不能默认互换。
- [ ] 能定位动态库加载失败。

## 练习

1. **概念题**：为什么 `libmpp.so` 同名不代表 ABI 相同？
2. **源码追踪题**：在 `mpp-sys/build.rs` 中找到 `dynamic_library_name`。
3. **实操题**：用 `readelf`/`strings` 检查本仓 `libmpp.so`。
4. **故障诊断题**：`undefined symbol`，列出从库到 crate 的五级检查。

## 与下一章的关系

MPP 之上还有 MMCV 与 AVRS：一个管嵌入式流/回调，一个管解复用/解码。下一章讲它们的生命周期与帧契约。
