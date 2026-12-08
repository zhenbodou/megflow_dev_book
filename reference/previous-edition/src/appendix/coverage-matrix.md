# 附录 H 源资料覆盖矩阵

> 源数据：`meta/coverage-matrix.json`。`scripts/check_book.py` 会验证每个参考文件与章节链接存在。

## H.1 技能参考覆盖

### Codex 技能（11 个文件）

| 参考文件 | 主要章节 | 状态 |
| --- | --- | --- |
| `project-map.md` | 8、35 | 覆盖 |
| `warehouse-delivery.md` | 41、42、68 | 覆盖 |
| `algorithm-warehouse-maintenance.md` | 21、26、33、34、64、65 | 覆盖 |
| `runtime-debugging.md` | 49—52、42 | 覆盖 |
| `bw10-platform-adaptation.md` | 25、57、59 | 覆盖 |
| `custom-atlas-warehouse.md` | 37、58、67 | 覆盖 |
| `glider-monitor-image-testing.md` | 40、47、56 | 覆盖 |
| `inference-artifact-dumping.md` | 54—56 | 覆盖 |
| `mc-embedded-model-lifecycle.md` | 57、60、61 | 覆盖 |
| `model-outputs-thresholds-and-video-sizing.md` | 22、24、25 | 覆盖 |
| `ax650n-nchw-postprocess.md` | 22、54、62、70 | 覆盖 |

### Claude 技能（7 个补充来源，原件尚未重新定位）

以下“覆盖”仅指对应知识已有正文，原稿声称的文件读取没有在本次复审中复证。机器矩阵已将这 7 个来源标记为 gap，不作为已核验来源。

| 参考文件 | 主要章节 | 状态 |
| --- | --- | --- |
| `architecture.md` | 8、10、43 | 知识已有正文，原件待核验 |
| `pipeline-graph.md` | 15、16、44 | 知识已有正文，原件待核验 |
| `nodes-and-filters.md` | 20、28、29 | 知识已有正文，原件待核验 |
| `model-and-events.md` | 21、22、33 | 知识已有正文，原件待核验 |
| `build-and-run.md` | 38—40 | 知识已有正文，原件待核验 |
| `embedded-and-performance.md` | 60—62 | 知识已有正文，原件待核验 |
| `runtime-debugging.md`（同名补充） | 49—52 | 知识已有正文，原件待核验 |

**合计 18 个来源条目（按来源区分同名文件）（Codex 11 + Claude 7）。**

## H.2 十篇知识范围

| 篇 | 范围 | 章节 |
| --- | --- | --- |
| I | Linux/Git/Python/Rust/格式/图像与 Tensor/视觉任务/生态 | 1—8 |
| II | 图片/视频流水线、图节点消息、最小闭环、映射真实仓 | 9—12 |
| III | 目录、三平面、graph.py、生成 TOML、spec、Schema/defaults、配置传递 | 13—19 |
| IV | param.json、provenance、检测后处理、属性、阈值、分辨率、替换 | 20—26 |
| V | AlarmV2、通用/自定义过滤器、状态、自定义参数、帧报警、改名、describe | 27—34 |
| VI | 仓家族、复用、定制仓、pplpack、AIS、pplinf、素材、交付 | 35—42 |
| VII | MegFlow、PPLCore、MPP、MMCV/AVRS、Glider、Cargo | 43—48 |
| VIII | 排障方法、launcher/runner、模型/库、反序列化、零报警、dump、可视化、画廊 | 49—56 |
| IX | 平台版图、Atlas ARM、BW10、MC batch、性能、AX650N | 57—62 |
| X | 八个综合项目 | 63—70 |

## H.3 需求条目对照（摘要）

| 需求 | 章节 |
| --- | --- |
| 能力—章节—实验—验收表 | 序言、附录 G/H、每章检查清单 |
| 事实规则/证据等级 | 序言、如何使用本书、每章证据块 |
| 主线案例与选择依据 | 序言、`meta/design.md` |
| 同一教学卡片演进 | 序言、11—12、15—34、63—70 |
| 零基础 Linux/Git/Python/Rust/格式/视觉 | 1—7 |
| 生态地图/职责边界 | 8、35 |
| 图片/视频最小闭环 | 9—12 |
| 目录/param/图生成/模板/生成 TOML | 13—19 |
| 模型来源/contract/阈值/分辨率/替换 | 20—26 |
| AlarmV2/ROI/mask/时长/冷却/自定义/eventType/describe | 27—34 |
| 仓家族/复用/定制/pplpack/AIS/pplinf/素材/交付 | 35—42 |
| MegFlow/PPLCore/MPP/MMCV/AVRS/Glider/Cargo | 43—48 |
| 统一排障/launcher/模型加载/配置/dump/黑图/画廊 | 49—56 |
| T4/Atlas/BW10/MC/AX650N/交叉编译/批量/性能 | 57—62 |
| 八个综合项目 | 63—70 |
| 术语/速查/源码索引/版本/故障/答案/路线 | 附录 A—G |
| 覆盖矩阵/验证/维护 | 附录 H—J、`meta/` |

## H.4 知识缺口

| 缺口 | 原因 | 影响 | 补齐 |
| --- | --- | --- | --- |
| 真实设备推理 | 本次未重跑；已有 8 用例烟测文件已核查 | 车辆/火焰完整正例仍缺 | 见附录 N |
| 真实打包/Kaniko/AIS | 未执行 | 无真实镜像/产物 | 按第 38—40 章执行 |
| 模型精度 | 无真值数据 | 无准确率 | 有标签数据 + 评测 |
| 当前交付记录 | pure-fire-delivery.json 已存在 | 已核对引用文件和报警数 | 见附录 N |
| 最终镜像选择 | 普通模板/verified/-a 需区分 | 不可只看默认 image | 保存最终有效配置 |
| MC40 图片/custom | 静态不一致，未运行 | 行为未知 | 设备验证/统一键名 |
| AX650N 性能 | 无设备 | 无实测 | 设备基准 |

**缺口不等于省略章节；正文已讲完整流程，只是未执行。**

## H.5 专家训练补充

第十一篇71—80章以五核心项目维护为主线，具体任务映射见附录O和 core-maintenance-curriculum.json。
全代码候选清单9051项、五核心项目919项仅表示学习范围；读者等级初始未登记。
原有十篇覆盖不等于达标，必须提交各项目补丁/反例/有效消费与陌生任务迁移证据。
