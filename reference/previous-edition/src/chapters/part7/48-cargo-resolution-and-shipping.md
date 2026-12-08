# 第 48 章 Cargo 依赖解析与“为什么修改没有进镜像”

> **本章解决什么问题**：你改了旁边的 `pplcore-rs`，`cargo check` 通过，但镜像行为没变。原因通常不是编译缓存，而是：最终应用解析的是 registry 版本，不是你的 checkout；或者镜像构建时重新解析了依赖。

> **前置知识**：第 2、3、44、47 章。  
> **完成后你能**：证明最终产物实际消费了哪个 crate 版本，并判断一次源码修改会不会进镜像。

## 48.1 四层版本

```text
1. Cargo.toml 的版本范围
2. Cargo.lock 的锁定版本
3. 构建时实际解析（可能被 megcanal/工具重写）
4. 镜像/包里的 .so 实际版本
```

本仓：

```text
Cargo.toml:
  flow-rs ~0.8.21
  flow-message ~0.8.21
  pplcore-rs >=1.7.65,<1.8.0
  pplcore-std ~0.6.0
  mpp ~0.16.3

Cargo.lock:
  flow-rs/flow-message 0.8.30
  pplcore-rs 1.7.65
  pplcore-std 0.6.30
  mpp 0.16.5
  mmcv-common 0.3.13
  blob-proxy 2.0.2

docs/bw10-development.md 记录的镜像构建:
  flow-rs/flow-message 0.8.42
  pplcore-rs 1.7.104
  pplcore-std 0.6.65
```

**三组数字都不同。** 本地 `cargo check --locked` 消费的是锁文件；镜像可能消费另一组。

## 48.2 版本范围与锁文件

- `~0.8.21`：允许 `0.8.x >= 0.8.21`。
- `>=1.7.65,<1.8.0`：允许 1.7.x。
- `Cargo.lock` 把范围解析成具体版本。
- `--locked` 要求锁文件不变；否则报错。
- 不带 `--locked` 可能升级。

**“本地能编译”只证明本地解析组合可用。**

## 48.3 registry vs path

```toml
pplcore-rs = { version = "...", registry = "megvii" }
```

这是 registry 依赖。旁边的 `pplcore-rs/` checkout 不会自动覆盖，除非：

```toml
pplcore-rs = { path = "../pplcore-rs" }
```

或 `[patch]`。

`[patch]` 的生效范围：

```text
只在当前 workspace 根生效
不会自动传播到依赖它的上层应用
```

`glider-service` 在 workspace 根 patch `glider-monitor`，不代表使用它的算法仓也会用同一个 patch。

## 48.4 重复 crate 实例

同一个 crate 可能以不同版本/来源同时存在：

```text
算法仓 → pplcore-std 0.6.30
  └── flow-rs 0.8.30
另一个依赖 → flow-rs 0.8.42
```

后果：

- 两个 `lazy_static`/`OnceLock` 实例；
- 监控注册表不共享；
- 类型不兼容（不同 crate 实例的 `ItemResult` 不是同一类型）；
- 动态库各自链接。

检查：

```bash
cargo tree -d
cargo tree -e features -i flow-rs
cargo tree -e features -i pplcore-std
cargo tree -i glider-monitor
```

## 48.5 features 统一

Cargo 会合并同一 crate 的 features（同一解析图内）。但不同实例/不同构建可能不同。

```bash
cargo tree -e features -i pplcore-std
```

看实际启用的 feature：

- `python`
- `image_rs`
- `sql`
- 平台相关

**feature 没开，代码可能根本没编译。**

## 48.6 镜像为什么可能重新解析

`pplpack`/`megcanal` 的构建流程可能：

- 生成临时 project.toml；
- 使用自己的 lock/缓存；
- 在构建镜像里重新 `cargo build`。

因此：

- 本地 `Cargo.lock` 不是最终证据；
- 构建日志里的版本才是；
- 镜像里的 `.so` 哈希/字符串是最终证据。

## 48.7 证明实际消费版本

```bash
# 1) 本地解析
cargo metadata --locked --format-version 1 | jq '.packages[] | select(.name|test("pplcore|flow-rs|mpp")) | {name,version,source}'

# 2) 依赖树
cargo tree -e features -i pplcore-std
cargo tree -e features -i pplcore-rs

# 3) 构建日志
rg -n 'pplcore-std|pplcore-rs|flow-rs|Compiling' <build-log>

# 4) 镜像内 .so 字符串/哈希
strings /path/to/megflow.so | rg 'pplcore|0\.6\.'
```

## 48.8 Python 侧同样的问题

```bash
python3 -c 'import pplcore_template; print(pplcore_template.__file__)'
python3 -m pip show pplcore-template
```

- 旁边的 `pplcore-template/` 不会自动被导入。
- `PYTHONPATH` 临时覆盖只证明那份源码可用。
- `requirements.txt` 改了不等于安装了。
- 镜像内 Python 包可能又是另一版本。

## 48.9 “修改没进镜像”的排查顺序

```text
1. 改的是源码还是生成物？
2. 生成物重新生成了吗？
3. Cargo.toml 是 path 还是 registry？
4. Cargo.lock 解析到哪个版本？
5. 构建时是否重新解析？
6. 镜像 tag 变了吗？
7. pplinf 指向新 tag 吗？
8. .so 里有你的符号/字符串吗？
```

## 48.10 一个真实差异

本仓 `docs/bw10-development.md`：

```text
本地锁文件编译消费 pplcore-std 0.6.30
本次镜像编译实际消费 pplcore-std 0.6.65、pplcore-rs 1.7.104、flow-rs/flow-message 0.8.42
```

含义：

- 你在本地读的 0.6.30 源码，可能不是镜像里跑的 0.6.65。
- 一个在 0.6.65 修复的 Filler 问题，本地 0.6.30 可能仍有。
- 反过来说，本地 0.6.30 的新修改，镜像 0.6.65 不一定包含。

**排障时必须确认实际消费版本。**

## 本章检查清单

- [ ] 能说出四层版本。
- [ ] 知道 `--locked` 的作用。
- [ ] 知道 path/registry/`[patch]` 的生效范围。
- [ ] 能检查重复 crate 实例与 features。
- [ ] 能证明镜像实际版本。

## 练习

1. **概念题**：为什么 `cargo check --locked` 通过不能证明镜像行为？
2. **源码追踪题**：在 `Cargo.lock` 中找出本仓实际解析的五个关键 crate 版本。
3. **实操题**：运行 `cargo tree -e features -i pplcore-std`，记录输出。
4. **故障诊断题**：改了 sibling `pplcore-rs` 但镜像没变，列出至少六条原因。

## 与下一章的关系

依赖/版本是运行时的一部分。下一章开始系统排障：证据驱动、首个因果错误、产物链。
