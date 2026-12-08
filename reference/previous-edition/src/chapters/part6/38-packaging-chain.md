# 第 38 章 pplpack：从源码到镜像与包

> **本章解决什么问题**：`make pack-bw10` 一行命令背后是：编图 → 编 whl → 生成 Dockerfile → 构建/推送镜像 → 生成 aipaas tar。嵌入式则是：编图 → 生成 config.cfg → megcanal 打 `.pkg`。理解链路，才能定位“打包成功但镜像里没有我的修改”。

> **前置知识**：第 17、19 章。  
> **完成后你能**：说出 server/embedded 两条打包链的每一步、产物与失败边界。

## 38.1 CLI 与子命令

```text
pplpack
  version
  pack mmcv|whl|image|aipaas|all
  pandora upload|dump-key
  aadc pack
```

常用：

```bash
pplpack pack all -p specs/v3.0.0/bw10/project.toml
```

`pack all`：

- server：whl + image + aipaas。
- embedded：mmcv + aipaas。

> **证据（文档记录 + 源码）**：`pplpack / pplpack/cli.py`；`pplpack/scripts/compile_graph.py`；版本 0.6.20（参考快照）。

## 38.2 server 链路

```text
1. ProjectConfig.loadf(project.toml)
2. compile_graph
     Graph.from_python(definition, **params)
       → graph.to_toml(path)
3. pack_whl
     generate_project_toml_for_whl
     megcanal pack → dist/whl/*.whl + *.pkg
4. pack_image
     generate_dockerfile
     generate_image_name
     docker build / Kaniko
5. generate_algo_yaml
     template → algo.release.yaml（填 PLACEHOLDER）
6. aadc pack → dist/aipaas/*-thin@*.tar
7. pandora upload（可选，需授权）
```

关键点：

- `compile_graph` 只生成 TOML，不打包。
- `generate_dockerfile` 复制 assets、安装 wheel、写环境变量。
- `generate_image_name` 组成 tag：`registry/name:version-stage.commit8.buildtime`。
- `build_image` 会 `docker push`；Kaniko 走远程任务。
- `generate_algo_yaml` 填 `name/version/author/remote_uri`。
- aadc tar 内含 `spec/algo.yaml`、assets、内层 pkg。

## 38.3 embedded 链路

```text
1. compile_graph（embedded 图，无 GliderServer）
2. generate_config_cfg
     pipeline configs + algo.yaml abilities → config.cfg
3. generate_project_toml_for_mmcv
     重写 pipeline 路径，去掉 definition/params
4. megcanal pack → dist/mmcv/*.pkg
5. aadc pack → aipaas tar
```

与本仓 MC40：

- `type="embedded"`、`target=aarch64`、`depend="sdk141"`。
- `[publish.mmcv.assets]`：configs/models/libs。
- 两个 pipeline：`building_video_all`、`building_video_glider_all`。

## 38.4 产物目录

```text
dist/<name>_V<version>.<stage>.build<timestamp>/
  whl/          *.whl + *.pkg
  image/        Dockerfile + image-name 文件
  specs/        algo.release.yaml + project.whl.toml
  aipaas/       *-thin@*.tar
  intermediate/ build_time.txt
dist/mmcv/      embedded *.pkg
dist/test/      pplinf 日志/结果
```

**镜像 tag 文件是交付证据。** `tests/pplinf.*.yaml` 必须指向它。

## 38.5 本次核查的真实产物

初稿记录的是 20261207 旧产物；复审核对到纯火焰修正版：
`3.0.0-A01.49e5ac1e.build20261208110104`。
`dist/bw10/pure-fire-delivery.json`、打包日志、包文件和图片/视频各 4 用例输出均已存在。
完整固定配置为 `tests/pplinf.bw10.verified.yaml`；普通配置可能被素材生成器重置为 PLACEHOLDER，
也可用 `pplinf -a`/Makefile IMAGE 覆盖。必须检查最终有效配置，不能只检查 YAML 默认值。
这些是读取已有记录获得的证据，本次教程复审没有重跑远程打包或推理。详见附录 N。

## 38.6 Dockerfile 生成

`generate_dockerfile`：

- 读 `[publish.image]`；
- 要求 `base_dockerfile` 或 `base_image`；
- 写 ENV、COPY assets、COPY 编译后的 TOML；
- 安装 requirements/wheel；
- 输出 `dist/<root>/image/<dirname>/Dockerfile`。

生成的 Dockerfile 可能与 `specs/.../Dockerfile` 不同：后者是基础模板，前者是实例化结果。**排障要看生成的 Dockerfile。**

## 38.7 失败边界

| 阶段 | 失败症状 | 首查 |
| --- | --- | --- |
| `compile_graph` | `ModuleNotFoundError`/`Unknown device` | Python 环境、模板版本、模型 param |
| `pack_whl` | cargo/cross 错误、私有 registry | 锁文件、feature、target、网络 |
| `generate_dockerfile` | 路径/asset 缺失 | project.toml assets |
| `docker build` | 基础镜像/代理/架构 | Dockerfile、buildx、binfmt |
| Kaniko | 任务创建/日志/S3 | AIS 权限、endpoint、上下文 |
| `generate_algo_yaml` | PLACEHOLDER/remote_uri | project 字段、镜像 tag |
| aadc | tar 失败 | 内层 pkg、assets |
| pandora | token/权限 | 授权，不是代码 |

## 38.8 打包检查清单

```text
[ ] project.toml 字段完整
[ ] repacker install 成功
[ ] compile_graph 成功，生成 TOML 含关键字段
[ ] wheel/pkg 存在
[ ] 生成 Dockerfile 含 assets/env
[ ] 镜像 tag 已记录
[ ] pplinf YAML 已更新 tag
[ ] algo.release.yaml 的 remote_uri 正确
[ ] aipaas tar 内容完整
[ ] 本次是否 push/publish 已说明
```

## 38.9 不要做的事

- 不要在 `cargo check` 通过后就宣布打包成功。
- 不要只更新生成 TOML 就宣布镜像更新。
- 不要把 `dist/whl/*.pkg` 缺失当根因；先看 wheel/cross。
- 不要自动 push/publish；需要明确授权。
- 不要伪造镜像 tag/digest。

## 本章检查清单

- [ ] 能背出 server 七步链路。
- [ ] 能对比 embedded 链路。
- [ ] 知道 `compile_graph` 与 `pack` 的区别。
- [ ] 能解读镜像 tag。
- [ ] 知道当前测试 YAML 指向旧 tag 的风险。

## 练习

1. **概念题**：为什么 `make graph-bw10` 成功不等于镜像更新？
2. **源码追踪题**：在 `pplpack` 中找到 `generate_image_name` 的 tag 组成。
3. **实操题**：核对当前 `dist/` tag 与 `tests/pplinf.*.yaml` 的 `image` 是否一致。
4. **故障诊断题**：打包后测试仍跑旧代码，列出至少五条证据链断点。

## 与下一章的关系

打包需要拉模型/算法包。下一章讲 AIS SDK 的下载、版本与远程构建边界。
