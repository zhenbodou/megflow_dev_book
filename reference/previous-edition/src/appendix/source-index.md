# 附录 C 项目与源码索引

> 正文只写逻辑仓库名与相对路径。实际根目录由环境变量/本地布局决定，**不依赖作者机器绝对路径**。

## C.1 源码根目录

```bash
# 推荐设置
export MEGFLOW_BUILDING_ROOT=<path-to>/megflow-building-std
export MEGFLOW_STAND_ROOT=<path-to>/megflow_stand

# 本书脚本的回退：
# MEGFLOW_BUILDING_ROOT = <book-root>/../../megflow-building-std
# MEGFLOW_STAND_ROOT    = <book-root>/../../../code/megflow_stand
```

`scripts/check_sources.py` 会检查下表中的锚点；根目录缺失时报告 SKIP，而不是假装通过。

## C.2 主线仓

| 逻辑名 | 核查版本 | 说明 |
| --- | --- | --- |
| `megflow-building-std` | HEAD `49e5ac1`（2026-12-07），分支 `dev_finish` | 初稿记录 2 个未提交文件（当前已有更多变更）：`building_bw10.graph.py`、`building_all.toml` |
| 本地锁定 | `Cargo.lock`：flow-rs/flow-message 0.8.30、pplcore-rs 1.7.65、pplcore-std 0.6.30、mpp 0.16.5、mmcv-common 0.3.13、blob-proxy 2.0.2 | 本地 `cargo check --locked` 消费 |
| 镜像记录 | `docs/bw10-development.md`：flow-rs/flow-message 0.8.42、pplcore-rs 1.7.104、pplcore-std 0.6.65 | 镜像构建实际消费（文档记录） |

关键相对路径：

```text
Cargo.toml / Cargo.lock
src/lib.rs
src/models/bw10_fire_detector.rs
src/nodes/crop_skeleton_attr_inference.rs
src/image_ops/crop_skeleton_part.rs
src/filters/{multicrop_threshold_filter,template_relation_filter,model_relation_filter,opened_mucktruck_filter,uncleaned_car_filter}.rs
src/postprocess/{uncovered_skin_postprocess,uncleaned_car_postprocess,opened_mucktruck_postprocess}.rs
ppls/v3.0.0/building_bw10.graph.py
ppls/v3.0.0/building_video_all.graph.py
ppls/v3.0.0/bw10/building_all.toml
ppls/v3.0.0/mc40/building_video_all.toml
configs/v3.0.0/bw10/{image,video}/*.json
configs/v3.0.0/mc40/{image,video}/*.json
models/bw10/*/param.json
models/mc40/*/param.json
specs/v3.0.0/bw10/{project.toml,repacker.toml,algo.yaml,defaults.json,Dockerfile}
specs/v3.0.0/mc40/project.toml
tests/pplinf.bw10.{image,video}.yaml
sample/bw10/media/coverage.json
docs/bw10-development.md
docs/bw10-model-provenance.json
scripts/{check_bw10,check_layout,generate_bw10_assets,prepare_bw10_tests}.py
```

## C.3 参考仓（`megflow_stand`）

版本来自本地快照（2026-11-18）；以各仓 `Cargo.toml`/`setup.py` 为准。

| 仓 | 版本/HEAD（快照） | 本书用途 |
| --- | --- | --- |
| `megflow` | 工作区；`project-map` 记录 head `95f870b` | flow-rs/message/derive/plugins/python |
| `pplcore-rs` | 1.7.103；head `76ee5a6`（2026-11-17） | AlarmV2/filters/legacy 模型 |
| `pplcore-rs-std` | 0.6.63；head `0a71d45`（2026-11-17） | SyncInference/Filler/dump |
| `pplcore-template` | 0.1.15 | 图构建 DSL/优化器 |
| `pplpack` | 0.6.20 | 编图/打包 |
| `pplinf` | 0.7.11 | launcher/runner |
| `aissdk` | 2.2.2 | 模型/包/远程构建 |
| `mpp-dev` | 0.16.3；`0.16.3-11-gcb8db47` | Rust FFI/旧 C++ |
| `megsdk-mpp` | 1.0.15；`1.0.14-15-g6f3c3f6` | 新 C++ 实现 |
| `mmcv` | 0.3.24 | MegFlow C SDK |
| `avrs` | 0.2.31 | 解复用/解码 |
| `glider-service` | 1.0.48；monitor 0.1.12；head `f269251`（2026-11-18） | gRPC/监控 |
| `megflow-city-std` | 4.0.1 | 通用布局/BW10 libs |
| `megflow-alarm-std` | 6.0.0 | 警界/分离输出案例 |
| `megflow-safety-std` | 2.6.0 | 安监 |
| `megflow-goods-std` | 6.0.0 | 物品 |
| `megflow-headcount-std` | 1.0.0 | 人数/过线 |
| `megflow-mclz` | 6.0.0 | 火焰/PF |
| `megflow-minor-std` | 1.0.0 | 年龄/帧报警 |
| `academy_of_railway_sciences` | 1.0.0 | 铁科院定制 |
| `safety_production` | 1.0.0 | 安全生产定制 |

## C.4 关键符号索引

| 主题 | 仓库/相对路径 | 符号 |
| --- | --- | --- |
| 图构建 | `megflow / flow-rs/src/lib.rs` | `Builder::build` |
| 配置解析 | `megflow / flow-rs/src/config/parser.rs` | `Parser::from_str` |
| 类型推断 | `megflow / flow-rs/src/config/interlayer.rs` | `MsgTypeId` |
| Actor | `megflow / flow-rs/src/node/mod.rs` | `trait Actor` |
| 通道 | `megflow / flow-rs/src/channel/storage.rs` | `ChannelStorage::new` |
| 信封 | `megflow / flow-rs/src/envelope/envelope.rs` | `Envelope/EnvelopeInfo` |
| 共享节点 | `megflow / flow-rs/src/node/shared/runner.rs` | `SharedRunner` |
| 动态子图 | `megflow / flow-rs/src/node/demux.rs` | `DynDemux` |
| 帧/条目 | `megflow / flow-message/src/algo_base/{frame,item}.rs` | `FrameResult/ItemResult` |
| Glider 节点 | `megflow / flow-plugins/src/glider/mod.rs` | `GliderServer` |
| Python 桥 | `megflow / flow-python/src/lib.rs` | `#[pymodule] megflow` |
| AlarmV2 | `pplcore-rs / src/nodes/alarm_v2.rs` | `AlarmV2` |
| 过滤器 trait | `pplcore-rs / src/general_alarm_v2/v2/filters/mod.rs` | `FilterBase/describe_filter` |
| 规则 | `pplcore-rs / src/core/alarm.rs` | `AlarmRule` |
| 中间状态 | `pplcore-rs / src/general_alarm_v2/v2/alarm_info.rs` | `AlarmIntermediateInfo` |
| 动态布控 | `pplcore-rs / src/utils/dynamic_options.rs` | `DynamicAlarmConfigs` |
| Filler | `pplcore-rs-std / src/models/mod.rs` | `Filler/FillerRegistry` |
| 同步推理 | `pplcore-rs-std / src/nodes/sync_inference.rs` | `SyncInference` |
| 批处理 | `pplcore-rs-std / src/utils/batching.rs` | `Batching` |
| 超时 | `pplcore-rs-std / src/utils/timeout_scaler.rs` | `TimeoutScaler` |
| dump | `pplcore-rs-std / src/utils/inference_dump.rs` | `PPLCORE_STD_DUMP_MODELS` |
| 图 DSL | `pplcore-template / pplcore_template/nodes/detector.py` | `Detector/DetectorStd` |
| 报警图 | `pplcore-template / pplcore_template/graphs/alert_graph.py` | `AlertGraph` |
| 编图 | `pplpack / pplpack/scripts/compile_graph.py` | `compile` |
| pplinf 配置 | `pplinf / pplinf/config.py` | `Config` |
| MPP C ABI | `mpp-dev / include/mpp/api.h` | `mpp*V0` |
| MMCV 流 | `mmcv / mmcv-core/src/stream.rs` | 流生命周期 |
| AVRS 帧 | `avrs / src/frame.rs` | `FrameI` |
| Glider trait | `glider-service / glider-service/src/pipeline.rs` | `Pipeline/PipelineBuilder` |
| AIS 下载 | `aissdk / ais/download.py` | `download_whatever` |

## C.5 版本核查说明

- 参考仓是源码快照，不等于部署镜像。
- `project-map.md` 的版本/HEAD 是 2026-11-18 快照；书中标注“文档记录”。
- 主线仓的镜像依赖来自 `docs/bw10-development.md`，与本地 `Cargo.lock` 不同。
- 没有 Git 信息的目录，不声称提交/作者；以文件哈希/包版本为准。

## C.6 复审源文件指纹

`meta/source-snapshot.json` 记录本次核对锚点的仓库、相对路径、符号和 SHA256。
它标识实际读取的工作区文件，而不是用 HEAD 代表未提交差异。
`meta/current-case-evidence.json` 单独保存已有构建/用例证据的相对路径、哈希与重数结果。
两者都不是部署镜像的完整软件物料清单，不能证明未列出文件的内容。
