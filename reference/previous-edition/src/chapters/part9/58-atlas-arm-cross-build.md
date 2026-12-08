# 第 58 章 交叉编译、Atlas ARM 与 GLIBC

> **本章解决什么问题**：在 x86 开发机上打 ARM 镜像/包，失败可能来自 target triple、交叉工具链、构建缓存 glibc、Docker buildx/binfmt、或 pplpack/Kaniko。把它们分开，才能定位。

> **前置知识**：第 17、38、57 章。  
> **完成后你能**：检查交叉编译链，并解释两类常见失败。

## 58.1 目标与工具链

```text
target = "aarch64-unknown-linux-gnu"
Cross.toml
.cargo/config.toml
toolchains/*.cmake
```

需要：

- Rust target；
- 交叉 linker/编译器；
- sysroot/glibc；
- 目标平台库（MPP/MAVC）；
- Docker/buildx/binfmt（若执行 ARM 二进制）。

## 58.2 两类典型失败

### A. GLIBC 缓存污染

```text
build-script-build: libc.so.6: weak version `GLIBC_2.25' not found
relocation error: symbol getrandom, version GLIBC_2.25 not defined
```

含义：挂载的 Cargo target 缓存里有**宿主**编译的 build script，链接了比构建镜像更新的 glibc。ARM 构建执行它时找不到符号。

修复：

1. 用任务专属 `CARGO_TARGET_DIR`；
2. 或删除受影响的**可再生成** target 缓存（确认范围、获得授权）；
3. 在目标构建镜像里重跑；
4. 不要先怀疑后面的 `dist/whl/*.pkg` 缺失——那是后果。

### B. x86 上执行 ARM 镜像

```text
RUN 步骤失败：exec format error
```

原因：x86 宿主没有 binfmt/QEMU，无法执行 ARM 二进制。

检查：

```bash
uname -m
docker buildx inspect
ls /proc/sys/fs/binfmt_misc/
```

修复：使用支持多架构的 builder，或注册 binfmt（需要权限）。**不要静默修改宿主状态。**

## 58.3 pplpack/镜像

- `publish.target` 必须与镜像架构一致。
- `generate_dockerfile` 可能带 `--platform`。
- Kaniko 的 `PLATFORMS` 映射：`linux/arm64 → linux/arm64/v8`。
- 基础镜像必须支持目标架构。

## 58.4 库/ABI

```bash
file libs/atlas/libmpp.so
readelf -h ...
readelf -d ... | grep NEEDED
strings ... | grep GLIBC
```

检查：

- aarch64；
- NEEDED 闭包；
- GLIBC 版本；
- RPATH/RUNPATH；
- 与 Rust crate/头文件匹配。

## 58.5 构建缓存策略

- 不使用跨任务共享的 target 缓存。
- 构建前检查磁盘。
- 缓存可再生成，但不要在未授权时删除用户缓存。
- 记录构建镜像/tag/时间。

## 58.6 验证顺序

```text
1. target/toolchain 一致
2. 构建镜像架构正确
3. binfmt/buildx 可用
4. Cargo target 缓存干净
5. 库架构/ABI 匹配
6. pplpack/Kaniko 参数正确
7. 镜像/包能启动
8. 设备能加载
```

## 58.7 常见误判

| 现象 | 误判 | 实际 |
| --- | --- | --- |
| `dist/whl/*.pkg` 缺失 | pplpack 错 | 前面的 cross/wheel 失败 |
| `GLIBC_2.25` | 代码错 | 缓存/构建镜像 |
| `exec format error` | Dockerfile 错 | 宿主无 binfmt |
| `wrong ELF class` | 模型错 | 架构混用 |
| 镜像能拉不能跑 | 代码错 | 架构/入口 |

## 本章检查清单

- [ ] 能说出 target/toolchain/sysroot。
- [ ] 能解释 GLIBC 缓存污染。
- [ ] 知道 x86 执行 ARM 需要 binfmt。
- [ ] 能检查库架构/ABI。
- [ ] 不把后果当根因。

## 练习

1. **概念题**：为什么宿主编译的 build script 会污染 ARM 构建？
2. **源码追踪题**：在 `Cross.toml`/`.cargo/config.toml` 中找到 target/linker。
3. **实操题**：用 `file/readelf` 检查一个 ARM 库。
4. **故障诊断题**：ARM 镜像 RUN 失败，列出构建器/binfmt/基础镜像检查。

## 与下一章的关系

BW10 是另一种适配：x86 server + Hygon DCU/XPU。下一章讲设备、解码、克隆与模型契约。
