# 第 2 章 Git：工作区、提交与变更追踪

> **本章解决什么问题**：算法仓里同时存在“源文件”“生成文件”“模型二进制”“构建产物”。Git 只能证明其中一部分的历史。本章训练你区分它们，并用 Git 回答“这行行为是什么时候、由谁、基于什么改的”。

> **前置知识**：第 1 章。  
> **完成后你能**：安全地检查工作区、阅读提交、追踪文件历史、比较生成器与生成产物，并且不覆盖他人未提交的工作。

## 2.1 三个区域与四个问题

Git 有三个区域：

```text
工作区（working tree） → 暂存区（index） → 仓库（HEAD / commits）
```

日常先问四个问题：

```bash
git status --short          # 哪些文件改了？
git diff                    # 未暂存的改动是什么？
git diff --staged           # 已暂存的改动是什么？
git log --oneline -10       # 最近发生了什么？
```

> **证据（源码已证实）**：本书核查时 `megflow-building-std` 位于 `dev_finish` 分支，HEAD 为 `49e5ac1`，初稿记录 2 个未提交文件（当前已有更多变更）：
> `ppls/v3.0.0/building_bw10.graph.py` 与 `ppls/v3.0.0/bw10/building_all.toml`。
> 前者把骨骼关键点节点的 `parallelism` 从 4 改为 1；后者是重新生成后的 TOML。**本书不修改、不还原这两个文件。**

### 不要做“顺手清理”

在别人的工作区里执行 `git checkout -- .`、`git reset --hard`、`git clean -fd`，可能直接删除未提交的实现。正确做法：

```bash
git status --short
git diff -- <path>          # 先看
git stash push -- <path>    # 确需临时保存时，明确范围
```

如果任务是“只读分析”，连 `stash` 都不要做。

## 2.2 读提交：先看意图，再看差异

```bash
git log --oneline --decorate -20
git show --stat 49e5ac1
git show 49e5ac1 -- ppls/v3.0.0/building_bw10.graph.py
```

读一个提交时按顺序问：

1. **主题**：它声称做了什么？
2. **范围**：哪些文件变了？是源码、生成物、配置还是二进制？
3. **差异**：关键行为是否改变？有没有顺手改无关内容？
4. **验证**：提交说明或测试是否证明行为？

### 生成物与源码要分开看

在算法仓里，以下通常是生成物：

- `ppls/**/<platform>/*.toml`：由 `*.graph.py` + `project.toml` 生成。
- `specs/**/assets/**/schema.json`：由 `defaults.json` + 模板生成。
- `dist/**`：打包产物。
- `models/**`、`libs/**`：repacker 管理。

这不是“生成物不重要”，而是“**修改生成物不等于修改行为源头**”。正确顺序是改源、再生成、再提交，并在提交说明里区分。

```bash
# 找出某生成 TOML 对应的生成器
rg -n 'definition|path' specs/v3.0.0/bw10/project.toml
```

> **证据（源码已证实）**：`project.toml` 的 `[pipelines.building_image_with_video_all]` 同时声明 `path = "ppls/v3.0.0/bw10/building_all.toml"` 与 `definition = "ppls/v3.0.0/building_bw10.graph.py"`。

## 2.3 追踪文件历史

```bash
git log --follow --oneline -- <path>
git blame -L <start>,<end> -- <path>
git log -S 'BuildingBw10FireDetector' --oneline --all
git log -G 'parallelism=1' --oneline -- ppls
```

- `--follow`：跨重命名追踪单个文件。
- `-S`：找“增删某个字符串”的提交（pickaxe）。
- `-G`：找“差异中包含某个正则”的提交。
- `blame`：每一行最后由哪个提交改动；它只说明“最后改动”，不说明设计原因。

对于模型来源，Git 往往不够：

```bash
git log --follow --oneline -- models/bw10/hvc_det/param.json
md5sum models/bw10/hvc_det/convert_res/*/convert_net.mxr
```

二进制是否相同要靠哈希，不靠文件名或大小。详见第 21 章。

## 2.4 哈希对象：证明“文件没变”

有时你需要证明某个文件与 HEAD 完全一致，而不是“看起来没改”：

```bash
git diff --exit-code HEAD -- path/to/file.rs; echo "exit=$?"
git hash-object path/to/file.rs
git rev-parse HEAD:path/to/file.rs
```

两个哈希相等，说明字节一致。注意：

- `git diff --check` 只检查空白错误，不检查未跟踪文件。
- `git diff HEAD -- <tracked>` 不覆盖未跟踪的新文件；新文件要 `git status` 或显式加入索引后再比较。
- 不要用这些命令去“覆盖”别人的修改；它们只用于证明。

> **证据（文档记录）**：技能参考 `ax650n-nchw-postprocess.md` 建议在确认仓库原本干净、差异均属于自己时，才用 `git diff --exit-code HEAD` 证明旧实现未变。

## 2.5 分支、工作树与实验隔离

算法仓的实验常常需要同时保留旧产物。推荐用独立工作树，而不是在主线工作区反复切换：

```bash
git worktree add ../building-exp -b exp/threshold
cd ../building-exp
# 实验结束后
git worktree remove ../building-exp
```

本书的所有实验都在自己的目录内完成，不创建主线仓分支，也不修改主线仓。

## 2.6 一个真实例子：`parallelism` 的未提交修改

当前工作区中，图生成器的这一行被改过：

```python
# 当前工作区（未提交）
kps = KeyPointDetector(..., parallelism=1)
# HEAD 版本
kps = KeyPointDetector(..., parallelism=4)
```

生成的 TOML 也相应从 `cloned = 4` 变为 `cloned = 1`。这说明：

1. 生成器与生成物**成对变化**，方向正确。
2. 但两者都未提交，镜像也不会自动变化。
3. 如果此时直接打包，镜像会使用工作区版本；如果别人用 HEAD 版本打包，结果不同。

**在交付记录里必须写清楚：基于哪个提交、工作区是否干净、镜像 tag 是什么。** 否则“我改了啊”无法复现。

## 本章检查清单

- [ ] 能区分工作区、暂存区、HEAD，并知道 `git status --short` 每列含义。
- [ ] 能判断一个文件是源码、生成物、二进制还是构建产物。
- [ ] 能用 `--follow`、`-S`、`blame` 追踪一行行为的来源。
- [ ] 能用 `hash-object` 证明文件字节未变。
- [ ] 知道在他人工作区里哪些命令绝对不能随手执行。

## 练习

1. **概念题**：为什么“生成 TOML 已更新”不能证明“镜像已更新”？
2. **源码追踪题**：用 `git log --follow` 找到 `src/filters/multicrop_threshold_filter.rs` 的引入提交，阅读提交说明与差异。
3. **实操题**：选取当前工作区的两个未提交文件，分别记录 `git diff` 摘要与 `git hash-object`。
4. **故障诊断题**：同事说“修复没生效”，你如何用 Git 与镜像 tag 证明他跑的是旧产物？

## 与下一章的关系

Git 管的是文本与版本；Python 管的是“运行时到底导入了哪个模块”。下一章会看到：仓库里的 Python 文件，不一定是进程实际导入的那一份。
