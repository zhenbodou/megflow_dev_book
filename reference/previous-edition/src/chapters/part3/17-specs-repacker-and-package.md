# 第 17 章 project.toml、repacker 与包规格

> **本章解决什么问题**：同一个仓既能打 BW10 镜像，也能打 MC40 `.pkg`。差别不在源码，而在 `specs/`：包类型、架构、资源、发布物、repacker 来源。本章解释构建期的每个字段。

> **前置知识**：第 13—16 章。  
> **完成后你能**：读懂 `project.toml`，判断一次打包会产出什么、模型/库从哪来、镜像 tag 长什么样。

## 17.1 `project.toml` 的五个区块

以 BW10 为例：

### `[package]`

```toml
name = "mf-building-bw10-video-image"
version = "3.0.0"
device = "bw10"
type = "server"
stage = "A01"
authors = "megvii"
format_name = false
description = "Megflow Building Algo application"
```

- `name`：包名/镜像仓库名的一部分。
- `version` + `stage`：进入镜像 tag。
- `type`：`server` 或 `embedded`。
- `device`：平台元数据；不一定等于 `param.json` 的 `device`。
- `format_name`：是否规范化包名。

### `[publish]`

```toml
target = "x86_64-unknown-linux-gnu"
docker_registry = "docker.megvii-inc.com"
```

- `target`：Rust 交叉编译目标。
- `docker_registry`：镜像仓库。

### `[publish.whl]`

```toml
build_image = "docker.megvii-inc.com/ubuntu18.04-python3.8-rust:0.0.2"
features = ["python"]
```

- 编译 `megflow.so` 的构建镜像。
- `features=["python"]` 打开 Python 绑定。

### `[publish.image]`

```toml
base_dockerfile = "specs/v3.0.0/bw10/Dockerfile"
[publish.image.assets]
app = { path = "app", keep_layout = true }
nodes = { path = "nodes", keep_layout = true }
configs = { path = "configs/v3.0.0/bw10/", keep_layout = true }
models = { path = "models/bw10", keep_layout = true }
libs = { path = "libs/bw10", rename = "libs" }
[publish.image.envs]
AVRS_BACKEND = "mavc"
LD_LIBRARY_PATH = "$WORKDIR/libs/mavc/lib:$WORKDIR/libs:$LD_LIBRARY_PATH"
MPP_LIB_PATH = "$WORKDIR/libs/libmpp.so"
```

- `assets`：哪些目录进入镜像，是否保留布局，是否重命名。
- `envs`：镜像环境变量。
- `libs` 的 `rename="libs"` 使镜像内路径为 `/code/libs`，而不是 `/code/libs/bw10`。

### `[pipelines]`

```toml
[pipelines.building_image_with_video_all]
path = "ppls/v3.0.0/bw10/building_all.toml"
definition = "ppls/v3.0.0/building_bw10.graph.py"
[pipelines.building_image_with_video_all.params]
graph_type = "server"
configs_path = "configs/v3.0.0/bw10"
models_path = "models/bw10"
device = "bw10"
```

- `definition`：生成器。
- `path`：生成 TOML 的输出路径。
- `params`：传给 `main()` 的参数。

## 17.2 MC40 的差异

```toml
[package]
name = "building"
type = "embedded"
depend = "sdk141"
device = "mc40"
stage = "A05"

[publish]
target = "aarch64-unknown-linux-gnu"

[publish.mmcv.assets]
configs = { path = "configs/v3.0.0/mc40", keep_layout = true }
models = { path = "models/mc40", keep_layout = true }
libs = { path = "libs/mc40", rename = "libs" }

[pipelines.building_video_all]
definition = "ppls/v3.0.0/building_video_all.graph.py"
path = "ppls/v3.0.0/mc40/building_video_all.toml"
[pipelines.building_video_all.configs]
pipeline_type = "video"
license_type = "capture"
algorithm_type = "alert"
platform_type = "MC40"
```

差异：

- `type="embedded"`、`target=aarch64`、`depend="sdk141"`。
- `publish.mmcv.assets` 而不是 `publish.image.assets`。
- `[pipelines.*.configs]` 生成 SDK 的 `config.cfg`。
- 两个 pipeline：`building_video_all` 与 `building_video_glider_all`，后者带 Glider 代理。

> **证据（源码已证实）**：`specs/v3.0.0/{bw10,mc40}/project.toml`。

## 17.3 repacker：模型/库从哪来

`repacker.toml` 把本地路径映射到远程 artifact：

```toml
[dependencies."models/bw10/hvc_det"]
ais = "http://?rawRevision=<rev>&model=<model>&revision=<rev>&project=<project>&tenant=<tenant>"

[dependencies."models/bw10/skeleton_skin/param.json"]
path = "s3://<bucket>/<path>/param.json"

[dependencies."models/bw10/skeleton_skin/convert_res/<id>/convert_net.mxr"]
path = "s3://<bucket>/<path>/convert_net.mxr"

[dependencies."libs/bw10"]
path = "../megflow-city-std/libs/bw10"
link = false
```

- AIS URL：模型/转换版本。
- `path`：S3 或本地路径。
- `libs/bw10`：从相邻城管仓复用，`link=false` 表示复制而不是软链。

`repacker.lock` 记录解析后的来源与哈希；`make init-bw10` 执行 `repacker install`。

**不要在 `models/`、`libs/` 里手改**：下次安装会被覆盖。要改来源，改 `repacker.toml`，再安装。

### 来源证据

`docs/bw10-model-provenance.json` 记录：

```text
models.<name>.param_sha256
models.<name>.files.<relative-path> = sha256
device / framework / model_type / batch_size
libraries.files.<path> = sha256
```

这比“目录名看起来一样”强得多。第 21 章会用它做模型替换审计。

## 17.4 Dockerfile：镜像里的环境

`specs/v3.0.0/bw10/Dockerfile`：

```dockerfile
FROM --platform=linux/amd64 docker.megvii-inc.com/haiguang_dev/haiguang-dev:0.33
WORKDIR /code/
ENV WORKDIR=/code/
ADD specs/v3.0.0/bw10/requirements.txt /code/
RUN pip3 install ... pplcore==0.5.0a1 ...
ENV AVRS_BACKEND="mavc"
ENV LD_LIBRARY_PATH=/code/libs/mavc/lib:$LD_LIBRARY_PATH
ENV LD_LIBRARY_PATH=/code/libs:$LD_LIBRARY_PATH
ENV MPP_LIB_PATH=/code/libs/libmpp.so
ENV GPU_ID=0
CMD ["/bin/bash"]
```

要点：

- 基础镜像固定 `linux/amd64`。
- `WORKDIR /code` 与 `project.toml` 的 `$WORKDIR` 对齐。
- `pplcore==0.5.0a1` 是 Python 包，不是 Rust `pplcore-rs`。
- 两个 `LD_LIBRARY_PATH` 分别暴露 MAVC 与 `libs`。
- `MPP_LIB_PATH` 指向实际 `libmpp.so`。

**Dockerfile 里的依赖与 Cargo.lock 是两套依赖。** 前者是运行时 Python/C++ 库，后者是编译期 Rust crate。

## 17.5 产物与镜像 tag

`pplpack pack all` 产出：

```text
dist/<name>_V<version>.<stage>.build<timestamp>/
  whl/          megflow.so wheel + .pkg
  image/        Dockerfile + image-name tag file
  specs/        algo.release.yaml + project.whl.toml
  aipaas/       thin tar
  intermediate/ build_time.txt
```

镜像 tag 形如：

```text
ampregistry.megvii-inc.com/mf-building-bw10-video-image:3.0.0-A01.49e5ac1e.build20261207174512
```

组成：`registry/name:version-stage.commit8.buildtime`。

- `commit8`：构建时 Git 提交前 8 位。
- `buildtime`：构建时间。
- **tag 是不可变证据**；改了源码但 tag 没变，说明没有重新构建。

## 17.6 构建命令与前置条件

```bash
# 工作目录：算法仓根
make init-bw10       # repacker 安装模型/库
make schema-bw10     # 生成 Schema 与样例
make graph-bw10      # 编图
python3 scripts/check_bw10.py
cargo fmt --check
cargo check --locked --features python
cargo test --locked --lib
make pack-bw10       # 打包
```

前置：

- 内部网络与私有 Cargo registry 权限；
- Docker 或 Kaniko；
- `pplpack`、`megcanal`、`pplcore-template`；
- 模型/库可访问（AIS/S3/相邻仓）。

**本次未执行 `make pack-bw10`。** 书中的镜像 tag 来自已有 `dist/`，不是本次构建。

## 17.7 构建失败的第一因果错误

| 现象 | 先查 |
| --- | --- |
| `repacker install` 失败 | 网络、AIS/S3 权限、路径、相邻仓是否存在 |
| `compile_graph` 失败 | Python 环境、`pplcore_template`、生成器参数、模型 `param.json` |
| `cargo check --locked` 失败 | 私有 registry、锁文件、feature、Rust 版本 |
| Docker build 失败 | 基础镜像、代理、requirements、架构 |
| Kaniko 失败 | 任务创建、日志、S3 上下文、权限 |
| `dist/whl/*.pkg` 缺失 | 前面的 wheel/cross 构建失败，是后果不是原因 |

> **证据（文档记录）**：技能参考 `runtime-debugging.md` 与 `custom-atlas-warehouse.md` 的 GLIBC/ARM 案例。

## 本章检查清单

- [ ] 能说出 `project.toml` 五个区块的作用。
- [ ] 能对比 BW10 与 MC40 的发布物与架构。
- [ ] 知道 `models/`/`libs/` 由 repacker 管理。
- [ ] 能拆解镜像 tag 的组成。
- [ ] 知道 Dockerfile 依赖与 Cargo.lock 是两套。

## 练习

1. **概念题**：为什么 `project.toml` 的 `device` 与 `param.json` 的 `device` 可以不同？
2. **源码追踪题**：列出 BW10 `publish.image.assets` 的每一项，说明镜像内路径。
3. **实操题**：解读当前 `dist/` 镜像 tag 的每个字段。
4. **故障诊断题**：`make pack-bw10` 报 `dist/whl/*.pkg not found`，你的排查顺序是什么？

## 与下一章的关系

构建期把包、镜像、模型装起来；下一章看平台侧的卡片契约：Schema、defaults、algo.yaml 如何描述能力与阈值。
