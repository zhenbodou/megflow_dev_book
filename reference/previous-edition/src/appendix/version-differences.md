# 附录 D 版本差异与已知限制

> 核查日期：2026-12-08。版本会漂移；阅读时以当前仓库/锁文件/镜像日志重新核对。

## D.1 主线仓的三组版本

| 对象 | flow-rs/flow-message | pplcore-rs | pplcore-std | mpp |
| --- | --- | --- | --- | --- |
| `Cargo.toml` 范围 | `~0.8.21` | `>=1.7.65,<1.8.0` | `~0.6.0` | `~0.16.3` |
| `Cargo.lock` | 0.8.30 | 1.7.65 | 0.6.30 | 0.16.5 |
| 镜像构建记录 | 0.8.42 | 1.7.104 | 0.6.65 | 未记录 |

**本地 `cargo check --locked` 消费锁文件；镜像可能重新解析。** 不能把本地源码行为直接当镜像行为。

## D.2 参考仓快照版本

```text
pplcore-rs       1.7.103 (head 76ee5a6, 2026-11-17)
pplcore-std      0.6.63  (head 0a71d45, 2026-11-17)
pplcore-template 0.1.15
pplpack          0.6.20
pplinf           0.7.11
aissdk           2.2.2
mpp-dev          0.16.3 (0.16.3-11-gcb8db47)
megsdk-mpp       1.0.15 (1.0.14-15-g6f3c3f6)
mmcv             0.3.24
avrs             0.2.31
glider-service   1.0.48 / interface 1.6.11 / proto 1.13.1 / monitor 0.1.12
glider head      f269251 (2026-11-18, 去掉图片测试)
```

这些是**源码快照**，不是部署镜像。

## D.3 工作区状态

HEAD 记录为 49e5ac1，当前有纯火焰相关配置、Schema、样例、图和文档等多处未提交变更。
初稿“只有两处图差异”不再成立。保留工作区差异与源文件哈希，不用 HEAD 单独代表本次内容。

## D.4 镜像 tag 与测试 YAML

当前已有纯火焰构建 `3.0.0-A01.49e5ac1e.build20261208110104`，
完整固定配置是 `tests/pplinf.bw10.verified.yaml`。普通模板可能被素材生成器重置为 PLACEHOLDER，
可通过 `pplinf -a` 指定镜像；判断最终有效配置。20261207 的旧 tag 差异仅作为历史排障案例保留。
已有结果及缺口见[附录 N](current-case-evidence.md)。

## D.5 已知功能边界

| 事项 | 事实 | 影响 |
| --- | --- | --- |
| web image-test | 参考 head 已移除 | 不要按旧文档找 `/api/algorithm-test/*` |
| inference dump 画廊 | 保留 | 可用 `/inference-dump` 相关接口 |
| `duration_filter`/`window_filter` | 只在 legacy `Alarm` registry | AlarmV2 用 `window_duration_filter` |
| pplcore-rs dump 变量 | 也用 `PPLCORE_STD_*` 前缀 | 没有 `PPLCORE_RS_DUMP_*` |
| MC40 图片配置 | 引用 `uncovered_skin_filter`，当前源码未找到注册 | 当前 spec 不注册图片能力；未运行时验证 |
| 裸土 custom 参数 | 过滤器读 `uncoveredGround.expectedCoveredRatio`，sample 发 `UNCOVERED_GROUND.tarpaulin_coverage_thres` | 静态键名不一致，可能回退 0.5；未运行时验证 |
| megcodec resize | 参考源码中高度误用 `target_size.0` | 特定版本/后端缺陷，不代表所有后端 |
| 当前交付记录 | dist/bw10/pure-fire-delivery.json 已存在，相关包/日志/结果已核查 | 既有烟测证据，未重新远程执行 |

## D.6 已知数据/素材限制

```text
皮肤：合成场景已有图片/视频触发，未做标注真值评测
车辆：有车，无标注入口/出口/喷淋序列
火焰：无本地正例，黑屏占位
```

联合素材只能证明集成/运行，不足以证明准确率或三卡全部通过。

## D.7 未验证项

- 本次复审没有重跑 BW10；已有 8 用例烟测记录已读取核对，车辆/火焰有效正例仍缺；
- 真实 MC40 设备/AX650N 性能；
- `pplpack pack`、Kaniko、AIS 下载、发布；
- 模型精度/召回；
- 复审未重跑 verified 合并配置或验证远端镜像拉取；
- MC40 图片能力与 custom 键的实际运行行为。

## D.8 如何更新本附录

1. 重新核查 `git log/status`、`Cargo.lock`、镜像日志。
2. 更新版本表与 tag。
3. 重跑 `scripts/check_sources.py` 与仓库检查。
4. 重跑 `mdbook build`。
5. 在验证记录中写日期、命令、结果。
