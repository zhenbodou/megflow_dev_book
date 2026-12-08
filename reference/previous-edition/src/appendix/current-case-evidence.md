# 附录 N 当前纯火焰案例与已有验收证据

复审日期：2026-12-08。本附录纠正初稿把旧“无人火焰”当作当前工地主线的描述。
当前源码、已有构建结果和本次复审执行是三类证据，下面分别报告。

## N.1 当前卡片契约

| 项目 | 当前内容 | 事实来源 |
| --- | --- | --- |
| 火焰事件/目标 | ai-paas 为 FIRE/FIRE，legacy 为 flame | configs/v3.0.0/bw10/{image,video}/fire.json |
| 模型类别 | fire | alarms.filters 的 itemresult_filter |
| 火焰报警默认 | detection 键 FIRE__FIRE__fire=0.68145，布控短键 FIRE | alarm config、defaults、sample |
| 抽样 | 0.5 fps | fire.json 的 fps |
| 模型实现 | BuildingBw10FireDetector | 图生成器覆盖有效 model_type |
| 图依赖 | 独立火焰检测，视频短跟踪 history/min_boxes/miss_tolerance 均为 1 | building_bw10.graph.py::build |
| 人员条件 | 有/无人员均允许报警，仍需满足分数/ROI/时序 | 图源与过滤链无人员抑制 |
| 当前不存在的工地文件 | src/filters/flame_wo_human_filter.rs 已移除 | src/filters/mod.rs 与文件清单 |
| 对照参考 | megflow-mclz 的同名过滤器仍有人抑制 | 该参考仓源码，非当前工地消费链 |

第 11 章模拟器保留有人抑制与 0.86 教学阈值，用来说明过滤顺序会改变行为。
它没有模拟当前 FIRE，不能用其报警帧断言当前设备表现。

## N.2 已有产物身份

```text
image: ampregistry.megvii-inc.com/mf-building-bw10-video-image:3.0.0-A01.49e5ac1e.build20261208110104
digest: sha256:57668f9b7ae080512f9a8635ff1c450259d266b3284145162e2607bd4016af45
record: dist/bw10/pure-fire-delivery.json
package: dist/mf-building-bw10-video-image_V3.0.0.A01.build20261208110104/aipaas/mf-building-bw10-video-image-thin@3.0.0-A01.tar
```

来源是主线仓现有记录。复审读取了记录、包文件和日志，
没有重新构建、推送或查询远端 registry；“已推送”和 digest 的远端状态属于既有记录。
同一个 HEAD 下还有多处未提交源码差异，因此提交片段不足以唯一确定工作区内容。

## N.3 逐用例结果与结论边界

复审重新统计 output.cvp 的 alarmEvents，并对照每个 `.run.json` 返回码：

| 模式 | 用例 | 返回码 | 重数报警 | 客户端帧数（记录值） | 能证明什么 |
| --- | --- | --- | --- | --- | --- |
| image | joint | 0 | UNCOVERED_SKIN=1 | 图片不按视频帧计 | 联合图请求完成，皮肤有触发 |
| image | uncovered_skin | 0 | UNCOVERED_SKIN=1 | 同上 | 合成皮肤单卡触发 |
| image | uncleaned_car | 0 | 0 | 同上 | 请求完成，缺完整正例 |
| image | fire | 0 | 0 | 同上 | 黑色负例，无火焰正例 |
| video | joint | 0 | UNCOVERED_SKIN=41 | 1480 | 联合视频运行与皮肤触发 |
| video | uncovered_skin | 0 | UNCOVERED_SKIN=40 | 468 | 合成皮肤单卡触发 |
| video | uncleaned_car | 0 | 0 | 487 | 推理烟测，缺入口/出口/喷淋正例 |
| video | fire | 0 | 0 | 476 | 负例烟测，缺有/无人员火焰正例 |

客户端帧数不等于检测目标数，原始检测数在本次报警导出中不可得，应写未知。
视频 CVP 为空可以表示没有报警，需与 run 状态和处理帧数一起判断。
记录内旧 coverage 文案仍有“皮肤正例未确认”，现在应区分：合成素材触发已观察，
代表性标注数据的准确率/召回仍未评估。

这批证据支持 A1—A3 的已有运行记录及部分皮肤触发，不能证明三卡 A4 完整验收或 A5 效果评测。

## N.4 完整测试配置如何使用

主线仓 `tests/pplinf.bw10.verified.yaml` 固定上述镜像，包含 2 个任务、每任务 4 个用例。
正文第 40 章的简化 YAML 只解释结构，实际执行以这个完整文件和本机安装版本为准。

```bash
# 在算法仓练习副本根目录；需要匹配的 Python、内部网络、runner/DCU 权限。
# 本次文档复审未执行此命令。
pplinf -c tests/pplinf.bw10.verified.yaml
```

普通 `tests/pplinf.bw10.{image,video}.yaml` 可能被 prepare_bw10_tests.py 重置为 PLACEHOLDER；
Makefile 的 `IMAGE=...` 会通过 `pplinf -a` 覆盖 image。verified 文件独立固定镜像。
已有输出是否跳过由 pplinf/backend 决定；需要重跑时先选择独立输出副本，
确认覆盖范围后使用该版本的覆盖选项，保留原始证据。

配置应读懂这些具体字段：

- `type: glider_interface`：Glider 客户端后端。
- `runner.platform: x86_64`，`gpu: 0`：没有申请 CUDA GPU；不代表没有 DCU。
- `custom_resources.hygon.com/dcu: 1`：向匹配集群申请一张 HYGON DCU，属于该资源环境的字段。
- `init_command`：在镜像内启动 app/server.py，加载实际 building_all.toml。
- 图片任务 `ppl_type: building_image_all`、`is_image: true`，视频任务为 building_video_all。
- 每个 testcase 的 input_path 指素材，config_path 指含 rulesParams 的布控。
- 不添加 `--eval`：没有真值，不能生成有意义的准确率结论。

迁移到自己的环境时修改资源组、namespace、runner、镜像和可达输入路径；
不应将原集群的内部资源字段当作所有平台通用参数。

## N.5 本次复审的可复现检查

```bash
# 本书根目录；MEGFLOW_BUILDING_ROOT 指向主线仓。
python3 scripts/check_current_case.py
```

脚本读取现有记录与文件，核对 FIRE 配置和固定镜像，重数 8 个结果文件的报警，
检查 `.run.json` 退出码并计算证据文件 SHA256。
保存机器报告可加 `--output meta/current-case-evidence.json`，只写本书，不修改算法仓。
机器报告含相对证据路径与哈希，读者可追溯版本漂移。

若主线仓不含这些历史产物，报告 unavailable，不能靠新建空结果文件使检查变绿。
仍可学习完整流程并运行离线实验，但该环境没有复证已有设备记录。
