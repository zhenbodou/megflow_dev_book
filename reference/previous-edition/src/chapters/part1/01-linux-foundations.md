# 第 1 章 Linux：路径、进程、日志与动态库

> **本章解决什么问题**：算法仓的绝大多数“玄学问题”，最终都落在这四件事上：命令在哪个目录执行、进程实际读到了哪个文件、环境变量有没有传进去、动态库从哪里加载。本章不追求 Linux 大全，只训练这四条证据链。

> **前置知识**：会打开终端、会输入命令。  
> **完成后你能**：用 `pwd`、`realpath`、`ps`、`/proc`、`ldd`、`env` 和日志定位一个 MegFlow 进程的真实运行环境。

## 1.1 一切从“当前工作目录”开始

Linux 的路径分绝对路径和相对路径。算法仓里大量配置使用相对路径，例如：

```text
ppls/v3.0.0/bw10/building_all.toml
configs/v3.0.0/bw10/image/demux/skip_0
models/bw10/hvc_det/convert_res/.../convert_net.mxr
```

这些路径是相对**进程的当前工作目录（current working directory, CWD）**，不是相对配置文件所在目录。`app/server.py` 把 `WORKSPACE` 设为 `"."`，因此服务必须从仓库根目录启动，否则 `models/...` 和 `configs/...` 会解析到别处。

```bash
# 工作目录：任意
pwd
realpath ppls/v3.0.0/bw10/building_all.toml
readlink -f models/bw10
```

`realpath` 和 `readlink -f` 会展开符号链接。算法仓的 `models/`、`libs/` 经常由 repacker 创建软链接；**看到文件存在，不等于看到真实文件**。

> **证据（源码已证实）**：`megflow-building-std / app/server.py :: config` 中 `"WORKSPACE": "."`；`specs/v3.0.0/bw10/project.toml :: [publish.image.envs]` 使用 `$WORKDIR/libs/...`。

### 权限：先看身份，再看位

```bash
id
ls -l app/server.py libs/bw10/libmpp.so
stat -c '%A %U:%G %n' app/server.py
```

`-rwxr-xr-x` 的三组分别是属主、属组、其他人。动态库至少需要读权限；可执行文件需要执行权限；目录需要执行权限才能进入。容器里常见的问题是“文件存在但当前用户读不了”，而不是“文件不存在”。

### 软链接与挂载

```bash
ls -l libs/bw10
readlink -f libs/bw10/libmpp.so
mount | grep -E 'overlay|data'
```

镜像里的 `/code`、`$WORKDIR` 与宿主机的路径不是同一套命名空间。**在宿主机 `ls` 能看到，不代表容器里能看到。**

## 1.2 进程：命令、参数、环境和打开的文件

```bash
ps -eo pid,ppid,user,etime,args | grep -E 'server.py|pplinf|megflow' | grep -v grep
```

找到 PID 后，`/proc/<pid>/` 是证据金矿：

```bash
tr '\0' ' ' < /proc/<pid>/cmdline; echo
tr '\0' '\n' < /proc/<pid>/environ | sort
ls -l /proc/<pid>/cwd /proc/<pid>/exe
ls -l /proc/<pid>/fd | head
```

四个关键点：

1. `cmdline`：真实的命令行参数，不是 shell 历史里你以为的那条。
2. `environ`：进程启动时的环境变量。**后 `export` 的变量不会进入已启动进程。**
3. `cwd`：进程的真实工作目录，决定相对路径解析。
4. `fd`：进程打开的文件和 socket，能看出它在读哪个模型、连哪个端口。

> **证据（源码已证实）**：`app/server.py` 通过 `os.environ` 读取 `DEBUG`、`PORT`、`GPU_ID`、`PROFILING_MODE`，再把 `WORKSPACE/PORT/GPU_ID/WIDTH/HEIGHT/...` 写入 `dynamic_str` 传给 `megflow.Graph`。这些值在进程启动时固化。

### 退出码与信号

```bash
command; echo "exit=$?"
```

- 退出码 `0`：命令成功。
- `134`：通常对应 `SIGABRT`，Rust `panic`/`abort` 的常见后果。
- `137`：`SIGKILL`，常见于 OOM 或被外部杀掉。
- `143`：`SIGTERM`，正常终止请求。

**`server run failed`、`broken pipe`、`transport error` 往往是下游后果，不是首个原因。** 先看更早的日志。

## 1.3 日志：先找最新，再找首个因果错误

`pplinf` 的产物通常在 `dist/test/<platform>/<task>/pplinf_logs/`。不同版本目录可能不同，先用 `find` 按时间排序：

```bash
find dist/test -type f -name '*.log' -printf '%T@ %p\n' 2>/dev/null | sort -nr | head
```

然后按关键词找上下文：

```bash
rg -n -i -C 8 'panicked|caused by|error|failed|not found|missing field|abort' \
  dist/test -g '*.log'
```

优先读 **`0.server_log.log`**（算法服务日志），而不是只看 runner 的 `0.log`。服务日志里才有模型加载、反序列化、图构建的真实错误。

> **证据（文档记录）**：技能参考 `runtime-debugging.md` 明确区分 runner 日志与服务日志，并指出 `server run failed`、broken pipe、exit 134 多为后果。

### 日志级别

Rust 侧通常用 `RUST_LOG` 控制 `log`/`env_logger`：

```bash
RUST_LOG=debug python3 app/server.py --toml ... --glider
```

`DEBUG=1` 是仓库自己的环境变量，控制 `app/server.py` 的 debug 配置，不要和 `RUST_LOG` 混为一谈。

## 1.4 动态库：`ldd`、`readelf` 与 `LD_LIBRARY_PATH`

算法仓的推理最终依赖 `libmpp.so`、MAVC、MMCV 等动态库。加载失败时，按以下顺序查：

```bash
# 1) 文件是否存在、架构是否匹配
file libs/bw10/libmpp.so
readelf -h libs/bw10/libmpp.so | grep -E 'Class|Machine|OS/ABI'

# 2) 依赖闭包是否齐全
ldd libs/bw10/libmpp.so

# 3) 动态符号与版本需求
readelf -d libs/bw10/libmpp.so | grep -E 'NEEDED|RPATH|RUNPATH'
strings libs/bw10/libmpp.so | grep -E 'GLIBC_|libmavc|libmcvsdk'
```

关键概念：

- **`NEEDED`**：这个库依赖哪些 soname。
- **`RPATH`/`RUNPATH`**：库自带的搜索路径。
- **`LD_LIBRARY_PATH`**：进程启动时的额外搜索路径，只在启动时生效。
- **`MPP_LIB_PATH`**：PPLCore/MMP 加载器可能优先检查的显式路径，不是 Linux 通用变量。

> **证据（源码已证实）**：`specs/v3.0.0/bw10/project.toml` 写入 `LD_LIBRARY_PATH = "$WORKDIR/libs/mavc/lib:$WORKDIR/libs:$LD_LIBRARY_PATH"` 与 `MPP_LIB_PATH = "$WORKDIR/libs/libmpp.so"`。注意 `libs` asset 被 `rename = "libs"`，所以镜像内是 `$WORKDIR/libs/libmpp.so`，而 MAVC 在 `$WORKDIR/libs/mavc/lib`。

### 常见动态库错误

| 现象 | 先查 |
| --- | --- |
| `libmpp.so: cannot open shared object file` | 文件是否进镜像、`LD_LIBRARY_PATH`/`MPP_LIB_PATH`、`/proc/<pid>/maps` |
| `version 'GLIBC_2.25' not found` | 构建缓存/宿主 glibc 与目标镜像不一致，换干净 `CARGO_TARGET_DIR` |
| `wrong ELF class` / `Exec format error` | x86 与 ARM 架构混用 |
| `undefined symbol` | ABI/版本不匹配，库与 Rust crate 不是同一套 |

```bash
# 查看进程实际加载了哪个库
grep -E 'libmpp|libmavc|libmcvsdk' /proc/<pid>/maps
```

**这比 `ldd` 更接近事实**：`ldd` 模拟加载，`/proc/<pid>/maps` 是已经加载。

## 1.5 环境变量传递的三道门

一个变量从你的 shell 到模型进程，要过三道门：

```text
shell export
  → 启动器（pplinf / docker / rjob / systemd）
    → 容器或远端进程
```

任何一道门丢了，进程都看不到。检查：

1. 本地：`env | grep XXX`。
2. `pplinf` YAML：`runner.environments` 是否声明。
3. 远端：日志里打印的环境、`/proc/<pid>/environ`、或镜像启动命令。

> **证据（源码已证实）**：`tests/pplinf.bw10.video.yaml :: runner.environments` 显式声明 `AVRS_BACKEND: mavc`、`DEBUG: '1'`、`RUST_BACKTRACE: '1'` 等；它们不会自动继承你 shell 里的同名变量。

## 1.6 一次最小排障演练

假设命令失败，按顺序执行：

```bash
# 1) 记录精确命令、目录、环境
pwd
command -v pplinf python3 cargo
# 只记录有关变量，避免把认证信息写入教程或日志
python3 -c 'import os,json; print(json.dumps({k:os.getenv(k) for k in ["MPP_LIB_PATH","AVRS_BACKEND","PPLCORE_RS_DESCRIBE","PPLCORE_STD_DESCRIBE"]}, indent=2))'

# 2) 复现并保留退出码
<exact-command>; echo "exit=$?"

# 3) 找最新日志和首个错误
find dist/test -type f -name '*.log' -printf '%T@ %p\n' | sort -nr | head
rg -n -i -C 8 'panicked|missing field|not found|failed' dist/test -g '*.log'

# 4) 核对产物链
ls -l ppls/v3.0.0/bw10/building_all.toml tests/pplinf.bw10.video.yaml
readlink -f dist/.../image/* 2>/dev/null
```

只有完成第 4 步，才能判断“是代码错，还是跑错了产物”。

## 本章检查清单

- [ ] 能说出当前命令的 CWD，以及它如何影响 `configs/...` 相对路径。
- [ ] 能用 `/proc/<pid>/{cmdline,environ,cwd,maps}` 证明进程实际读了什么。
- [ ] 能区分 `LD_LIBRARY_PATH`、`MPP_LIB_PATH`、`RPATH` 的作用。
- [ ] 看到 `server run failed` 时，知道先找 `0.server_log.log` 的首个因果错误。
- [ ] 能解释为什么“宿主机能看到文件”不等于“容器里能加载”。

## 练习

1. **概念题**：为什么 `export MPP_LIB_PATH=...` 对已经启动的服务无效？
2. **源码追踪题**：在 `app/server.py` 中找到 `WORKSPACE`、`WIDTH`、`HEIGHT` 的来源，说明它们如何进入生成图。
3. **实操题**：用 `readelf -d` 和 `ldd` 检查 `libs/bw10/libmpp.so` 的依赖，记录架构与 `NEEDED`。
4. **故障诊断题**：日志只有 `transport error` 和 `broken pipe`，你的下一步是什么？列出至少三条证据。

## 与下一章的关系

本章训练“运行环境”的证据意识。下一章训练“代码版本”的证据意识：你看到的文件，究竟来自哪个提交、哪个工作区、哪次生成。
