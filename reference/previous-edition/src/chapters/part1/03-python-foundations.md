# 第 3 章 Python：环境、导入与脚本阅读

> **本章解决什么问题**：图生成器 `*.graph.py` 是 Python 脚本，但它导入的 `pplcore_template` 可能来自另一个环境；`make graph-bw10` 失败，常常不是语法错，而是“你用错了 Python”。本章训练你定位解释器、模块路径和依赖版本。

> **前置知识**：第 1、2 章。  
> **完成后你能**：回答“这个脚本由哪个 Python 执行、导入了哪个包、包是什么版本、为什么和旁边的 checkout 不一致”。

## 3.1 解释器、`sys.path` 与虚拟环境

先固定三件事：

```bash
which python3
python3 --version
python3 -c 'import sys; print(sys.executable); print("\n".join(sys.path))'
```

`sys.executable` 是真实解释器路径；`sys.path` 是模块搜索顺序。常见环境：

- 系统 Python（`/usr/bin/python3`）
- conda 环境（如 `mypython38`）
- venv（项目内 `.venv`）
- 容器内 Python（镜像自带）

`PATH` 决定 `python3` 解析到哪个。切换环境时不要把 Rust 工具链路径弄丢：

```bash
export PATH=/path/to/conda/env/bin:$PATH   # 前置 Python
command -v python3 cargo pplpack pplinf     # 一次核对
```

> **证据（文档记录）**：`docs/bw10-development.md` 要求在 `mypython38` 环境执行图生成与打包，并显式 `export PATH=.../mypython38/bin:$PATH`。

## 3.2 模块从哪里来：`__file__` 与版本

```bash
python3 - <<'PY'
import pplcore_template, megflow_compile
print('pplcore_template:', pplcore_template.__file__)
print('megflow_compile:', megflow_compile.__file__)
try:
    from importlib.metadata import version
    print('pplcore-template dist:', version('pplcore-template'))
except Exception as e:
    print('version lookup failed:', e)
PY
```

要点：

- `__file__` 是**实际导入**的文件，不是你以为的 checkout。
- 旁边的 `pplcore-template/` 源码不会自动覆盖已安装包；Cargo 的 path 依赖也不会自动覆盖 registry 依赖。
- `pip install -e`、`PYTHONPATH`、虚拟环境、容器镜像都会改变导入结果。

### 真实案例：`Unknown device BW10`

技能参考记录了一次环境错配：已安装的 `pplcore-template 0.1.12` 能识别 `BW100`，但不识别 `BW10`；本地 checkout `0.1.15` 才包含 BW10 映射。用临时 `PYTHONPATH` 运行成功，只能证明那份源码可用，不能证明 `make pack-bw10` 的默认环境可用。

正确排查顺序：

```bash
python3 -c 'import sys; print(sys.executable)'
python3 -c 'import pplcore_template; print(pplcore_template.__file__)'
python3 -c 'import megflow_compile; print(megflow_compile.__file__)'
rg -n "BW10|BW100" <pplcore_template的实际路径>
```

> **证据（文档记录）**：技能参考 `bw10-platform-adaptation.md` 的 “Fix The Actual Python Environment” 小节；版本号是当时快照，不是通用最低版本。

## 3.3 脚本阅读法：从入口到副作用

读一个 Python 脚本，不要从第一行读到最后一行。按以下顺序：

1. **入口**：`if __name__ == "__main__":` 调用了什么？
2. **参数**：`argparse`、环境变量、默认值。
3. **输入**：读哪些 JSON/TOML/模型目录？
4. **输出**：写哪些文件？是否覆盖？
5. **副作用**：是否创建目录、下载、打包、上传、启动子进程？

以 `scripts/check_bw10.py` 为例：

```text
main()
  ├── 读 specs/.../project.toml
  ├── 读并渲染生成 TOML（jinja2），再用 toml 解析
  ├── 遍历 models/bw10/*/param.json，校验 MD5 与 anchor MD5
  ├── 检查 image assets 路径存在
  ├── 断言图里包含 BuildingBw10FireDetector
  └── 逐卡读取 schema 与 sample，做 JSON Schema 校验
```

它不是“跑模型”，而是**静态契约检查**。运行它不会修改仓库，但会读取大量文件。

### `__pycache__` 说明什么

```bash
find . -name '__pycache__' -type d
find . -name '*.pyc' -printf '%TY-%Tm-%Td %TH:%TM %p\n' | sort
```

`.pyc` 只能说明“某个 Python 曾经编译过这个文件”，不能证明当前进程用了它。解释器会按时间戳/哈希失效缓存，跨 Python 版本也不通用。排障时不要用 `__pycache__` 当运行证据。

## 3.4 图生成器如何被执行

`make graph-bw10` 的等价命令是：

```bash
python3 -m pplpack.scripts.compile_graph -p specs/v3.0.0/bw10/project.toml
```

它读取 `project.toml` 的 `definition` 与 `params`，导入 `building_bw10.graph.py` 并调用 `main(...)`。因此，**生成器里的 `import` 错误会在这一步暴露**，而不是等到打包。

```bash
# 只生成图，不打包
make graph-bw10

# 如果失败，先确认环境
python3 -c 'import megflow_compile, pplcore_template; print("ok")'
```

> **证据（源码已证实）**：`Makefile :: graph-bw10` 调用 `python3 -m pplpack.scripts.compile_graph -p $(BW10_SPEC)/project.toml`；`specs/v3.0.0/bw10/project.toml :: [pipelines...]` 声明 `definition` 与 `params`。

## 3.5 依赖与版本记录

Python 依赖分三类：

1. **仓库声明**：`requirements.dev.txt`、`specs/**/requirements.txt`。
2. **实际安装**：`pip show` / `importlib.metadata.version`。
3. **镜像内**：Dockerfile 安装结果。

三者可能不同。记录证据时写清楚是哪一层：

```bash
python3 -m pip show pplcore-template pplpack pplinf aissdk
python3 -m pip freeze | sort > /tmp/pip.freeze
```

**不要用 `pip freeze` 代替镜像依赖证据**；镜像可能在构建时重新解析依赖。第 48 章会详细讲。

## 3.6 常见 Python 故障表

| 现象 | 先查 |
| --- | --- |
| `ModuleNotFoundError: megflow_compile` | `sys.executable`、`sys.path`、是否装在了另一个环境 |
| `Unknown device BW10` | 实际导入的 `pplcore_template` 与平台映射 |
| `SyntaxError` 指向生成器 | Python 版本是否过低，或文件被部分写入 |
| `PermissionError: socket` | 沙箱/网络限制，不是仓库代码错 |
| 改了脚本但行为没变 | `.pyc`、装错包、执行了另一份 checkout、镜像未重建 |

## 本章检查清单

- [ ] 能用 `sys.executable` 与 `sys.path` 证明解释器和模块来源。
- [ ] 能说出 `pplcore_template` 实际导入路径与版本。
- [ ] 读脚本时先找入口、输入、输出、副作用，而不是逐行翻译。
- [ ] 知道 `make graph-bw10` 只生成图，不等于打包。
- [ ] 能区分仓库声明、实际安装、镜像内依赖三层。

## 练习

1. **概念题**：为什么在仓库根目录运行脚本，仍可能导入另一个目录的 `pplcore_template`？
2. **源码追踪题**：阅读 `scripts/generate_bw10_assets.py`，列出它写入的所有路径。
3. **实操题**：记录当前环境的 `sys.executable`、`pplcore_template.__file__` 和 `pplcore-template` 版本。
4. **故障诊断题**：`make graph-bw10` 报 `Unknown device BW10`，但 `python3 -c 'import pplcore_template'` 成功。给出至少四条排查证据。

## 与下一章的关系

Python 生成图；图最终由 Rust 节点执行。下一章补齐阅读 Rust 所需的最小知识：类型、所有权、错误处理、trait、宏、feature、workspace、FFI 与 async。
