# 第 40 章 pplinf：launcher、backend 与测试配置

> **本章解决什么问题**：`pplinf` 不是“一个跑推理的命令”，它负责读配置、准备输入、创建 runner、启动服务、收集结果、评测。搞不清 launcher 与远端 runner 的边界，就会把集群错误当算法错误。

> **前置知识**：第 38、39 章。  
> **完成后你能**：读/写 pplinf YAML，区分本地启动失败与远端执行失败。

## 40.1 CLI

```text
pplinf -c <config.yaml> [--eval] [--vis] [-a <image/pkg>] [-ty <tasks.yaml>]
```

常用参数（以安装版本为准）：

- `-c/--config`：pplinf 配置。
- `-ty/--tasks-yaml`：任务配置。
- `-a/--algocabin`：镜像/包。
- `--eval`：评测。
- `--vis`：可视化。
- `--input-path`/`--config-path`：覆盖输入/布控。
- `--run-type`：ana/sdk/mcv/sidecar/glider_interface。
- `--ppl-type`：pipeline 名。
- `--only-config`：只生成配置。
- `-d/--debug`。

> **证据（文档记录 + 源码）**：`pplinf / pplinf/cli.py`；版本 0.7.11（参考快照）。

## 40.2 配置结构

下例为字段结构示意，省略号和资源组占位不应直接运行。当前可复现实例、DCU 资源与 8 用例解释见[附录 N](../../appendix/current-case-evidence.md)。


```yaml
type: glider_interface
image: <image-tag>
inference_output: dist/test/bw10/image/inf
eval_output: dist/test/bw10/image/eval
runner:
  runner_type: rjob2
  cpu: 4
  gpu: 0
  memory: 16384
  charged_group: rface
  platform: x86_64
  init_command: python3 -u app/server.py --toml ... --port 8424 --glider
  environments:
    AVRS_BACKEND: mavc
    DEBUG: '1'
tasks:
  - name: building_bw10_image_joint
    cfg:
      ppl_type: building_image_all
      is_image: true
      concurrency_num: 1
    testcases:
      - name: joint
        config_path: sample/bw10/image/all.json
        input_path: sample/bw10/media/joint.jpg
```

字段分工：

- `type`：运行后端。
- `image`/`pkg_path`/`tar_path`：产物。
- `inference_output`：日志/结果根目录。
- `runner`：远端资源与启动命令。
- `tasks[].cfg.ppl_type`：图里的 pipeline 名。
- `is_image`：图片/视频模式。
- `testcases[].config_path/input_path`：布控与素材。

> **证据（源码已证实）**：`tests/pplinf.bw10.image.yaml`、`tests/pplinf.bw10.video.yaml`；`pplinf / pplinf/config.py :: Config`。

## 40.3 后端

| `type` | 用途 |
| --- | --- |
| `glider_interface` | 远端 Glider 服务，`image`/`algo_addr` |
| `sidecar` | sidecar/本地服务 |
| `ana` | meg-ana/Glider |
| `sdk` | 嵌入式 SDK（korok） |
| `sdk_sport` | SDK sport |
| `mcv` | MMCV |

本仓 BW10 用 `glider_interface`；MC40 用 SDK/MMCV 路径（以 tests 为准）。

## 40.4 launcher 与 runner

```text
pplinf（本地）
  ├── 读 YAML、准备输入、生成配置
  ├── 创建 runner spec（cpu/gpu/mem/镜像/环境）
  └── 提交到 reprocess2 执行
        └── 远端容器：启动命令 → 服务 → 推理
```

- **launcher 错误**：YAML 解析、路径不存在、CLI 参数、凭据。
- **runner 错误**：资源不足、镜像拉取、启动命令、网络。
- **算法错误**：模型加载、图构建、推理。

`server run failed`/`broken pipe` 通常是**服务进程退出后的后果**，要看 `0.server_log.log`。

## 40.5 图片与视频

图片：

```yaml
cfg:
  ppl_type: building_image_all
  is_image: true
  concurrency_num: 1
```

视频：

```yaml
cfg:
  ppl_type: building_video_all
```

- 图片走 `AnalyzeImage`。
- 视频走流式 `SendAnalyzeStreamFrame`。
- 视频输入需要 `.ts`/`.264` 等 runner 支持的格式。
- 并发/限速字段以安装版本为准。

## 40.6 任务与布控

`testcases[]`：

- `input_path`：图片/视频。
- `config_path`：布控 JSON。
- 一个 task 可以多个 testcase。
- 联合配置（`all.json`）启用所有卡；单卡配置定位问题。

**路径必须对运行端可达。** 本地相对路径会被上传/映射；S3 路径需要权限。

## 40.7 `ppl_type` 必须与图名一致

```text
project.toml pipeline 名
  = algo.yaml PPLNAME_*
  = pplinf cfg.ppl_type
  = 图里 main graph 名
```

这些名称应按当前契约协调。实际表现由消费版本决定：参考插件 build_graph 在名字不存在时可能警告并退到默认图，并非一定启动失败。必须核查实际选中的图，详见第77章。

## 40.8 结果与日志

```text
inference_output/
  pplinf.yaml / pplinf.json / spec.json
  logs/
  testcase 输出
```

先看：

```bash
find dist/test -type f -name '*.log' -printf '%T@ %p\n' | sort -nr | head
rg -n -i -C 8 'panicked|missing field|not found|failed' dist/test -g '*.log'
```

## 40.9 常见错误

| 症状 | 首查 |
| --- | --- |
| `pplinf: command not found` | 环境/路径 |
| YAML 解析失败 | 缩进/字段名 |
| 镜像拉取失败 | tag/registry/权限 |
| 服务起不来 | init_command/图/模型/动态库 |
| 推理不动 | 输入路径/格式/流配置 |
| 零报警 | 布控/阈值/事件/模型 |
| 结果目录为空 | inference_output/权限/挂载 |

## 40.10 本次核查的真实 tag 风险

初稿记录的是 20261207 旧产物；复审核对到纯火焰修正版：
`3.0.0-A01.49e5ac1e.build20261208110104`。
`dist/bw10/pure-fire-delivery.json`、打包日志、包文件和图片/视频各 4 用例输出均已存在。
完整固定配置为 `tests/pplinf.bw10.verified.yaml`；普通配置可能被素材生成器重置为 PLACEHOLDER，
也可用 `pplinf -a`/Makefile IMAGE 覆盖。必须检查最终有效配置，不能只检查 YAML 默认值。
这些是读取已有记录获得的证据，本次教程复审没有重跑远程打包或推理。详见附录 N。

## 本章检查清单

- [ ] 能读出 YAML 的 type/image/runner/tasks。
- [ ] 能区分 launcher/runner/算法错误。
- [ ] 知道 `ppl_type` 与图名一致。
- [ ] 知道图片/视频的 `is_image` 差异。
- [ ] 能区分普通模板、verified 固定配置与 -a 的最终覆盖。

## 练习

1. **概念题**：为什么 `server run failed` 不是根因？
2. **源码追踪题**：在 `pplinf/config.py` 中找到 `runner` 字段的拆分。
3. **实操题**：为一张新卡写一个最小 `testcases`。
4. **故障诊断题**：任务提交成功但容器立即退出，列出本地/远端检查。

## 与下一章的关系

测试配置准备好后，素材决定能否真正覆盖每张卡。下一章讲 60 秒联合视频、联合图片与覆盖缺口。
