> 复审说明：下表“已读”是初稿作者的历史记录。本次关键源码与版本核查以 source-snapshot.json、source-revisions.json 为准。Claude 7 个补充原件本次未定位，coverage-matrix.json 已标 gap；不得把历史记录当作本次读取证据。

# 源资料清单与读取记录

核查日期：2026-12-08。路径以逻辑名/相对路径记录，不写作者机器绝对路径。

## 1. 技能入口

| 来源 | 状态 | 用途 |
| --- | --- | --- |
| `.codex/skills/megflow-dev/SKILL.md` | 已读 | 工程流程、路由、约束 |
| `.codex/skills/megflow-dev/references/project-map.md` | 已读 | 21 个项目、职责、版本快照 |
| `.codex/.../warehouse-delivery.md` | 已读 | 复用/打包/测试交付 |
| `.codex/.../algorithm-warehouse-maintenance.md` | 已读 | 模型替换/事件改名/阈值/describe |
| `.codex/.../runtime-debugging.md` | 已读 | 产物链/日志/动态库/AIS |
| `.codex/.../bw10-platform-adaptation.md` | 已读 | BW10 设备/克隆/环境 |
| `.codex/.../custom-atlas-warehouse.md` | 已读 | 定制仓/ARM/GLIBC |
| `.codex/.../glider-monitor-image-testing.md` | 已读 | 监控/image_bench/版本边界 |
| `.codex/.../inference-artifact-dumping.md` | 已读 | dump/黑图/batch/画廊 |
| `.codex/.../mc-embedded-model-lifecycle.md` | 已读 | batch/性能/NPU |
| `.codex/.../model-outputs-thresholds-and-video-sizing.md` | 已读 | 分离输出/阈值/尺寸 |
| `.codex/.../ax650n-nchw-postprocess.md` | 已读 | NCHW/NCM/opt-in |
| `.claude/skills/.../architecture.md` | 已读 | Actor/消息/数据流 |
| `.claude/.../pipeline-graph.md` | 已读 | graph.py/TOML/优化器 |
| `.claude/.../nodes-and-filters.md` | 已读 | 节点/Filter/Filler/param |
| `.claude/.../model-and-events.md` | 已读 | 双 registry/binding/describe |
| `.claude/.../build-and-run.md` | 已读 | pplpack/repacker/pplinf |
| `.claude/.../embedded-and-performance.md` | 已读 | batch/延迟/共享/NPU |
| `.claude/.../runtime-debugging.md` | 已读 | 与 codex 同名补充 |

## 2. 当前算法仓（只读）

已读/核对：

```text
README.md, Makefile, Cargo.toml, Cargo.lock, app/server.py
src/lib.rs, src/filters/*, src/models/*, src/nodes/*, src/image_ops/*, src/postprocess/*, src/utils/*
ppls/v3.0.0/building_bw10.graph.py, building_video_all.graph.py
ppls/v3.0.0/bw10/building_all.toml, ppls/v3.0.0/mc40/*.toml
configs/v3.0.0/{bw10,mc40}/**/*.json
models/{bw10,mc40}/*/param.json 与目录清单
specs/v3.0.0/{bw10,mc40}/{project.toml,repacker.toml,algo.yaml,defaults.json,Dockerfile,assets}
tests/pplinf.*.yaml, tests/tasks.yaml
sample/bw10/**, sample/mc40/**
docs/bw10-development.md, docs/bw10-model-provenance.json, docs/layout-migration.md
scripts/{check_bw10,check_layout,generate_bw10_assets,prepare_bw10_tests}.py
dist/ 产物与 tag（只读）
```

本次仅修改教程；业务仓存在独立的纯火焰工作区变更，复审没有修改或还原。

## 3. 参考源码集合

已核对（版本见附录 C）：

```text
megflow: flow-rs/flow-message/flow-derive/flow-plugins/flow-python
pplcore-rs: AlarmV2/filters/model registry
pplcore-rs-std: nodes/models/Filler/dump
pplcore-template: builders/optimizers
pplpack: compile_graph/pack
pplinf: config/backends
aissdk: download/modelhub/algohub
mpp-dev / megsdk-mpp / mmcv / avrs / glider-service
其他仓：city/alarm/safety/goods/headcount/mclz/minor/railway/safety_production（仅按 project-map 与技能参考对比）
```

## 4. 知识缺口

- 未执行真实打包/设备/性能；
- 未读取训练数据/评测真值；
- 未逐行复核所有 21 个参考仓；
- 参考仓版本可能漂移；
- `delivery.json` 缺失；
- MC40 图片/custom 键仅静态发现，未运行验证。

## 5. 敏感信息

本书未写入 token/access key/secret/Authorization；AIS/S3 URL 中的模型/revision 标识保留，凭据参数未记录。
