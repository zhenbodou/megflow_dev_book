# 附录 A 中英文术语表

> 术语按主题分组。第一次出现时以正文解释为准；本表用于复习与消歧。

## 算法仓与平台

| 中文 | 英文/缩写 | 含义 |
| --- | --- | --- |
| 算法仓 | algorithm warehouse | 一个可打包、可部署的 MegFlow 算法工程 |
| 算法卡片 | algorithm card | 平台上的一个业务能力条目（事件+目标+表单+Schema） |
| 布控 | deployment rule | 平台按流下发的运行规则 JSON（ROI/阈值/时长/冷却） |
| 事件类型 | event_type | 业务事件名，如 `UNCOVERED_SKIN` |
| 目标类型 | target_type | 平台报警对象，如 `PERSON`/`CAR`/`FIRE` |
| 模型类别 | category | 模型输出类别，如 `body`/`vehicle`/`fire` |
| 阈值键 | threshold key | 如 `UNCLEANED_CAR__VEHICLE` |
| 能力 | ability | `algo.yaml` 中的 IMAGE/VIDEO 注册 |
| 包名/cabin | package/cabin name | 镜像/包/平台的标识 |

## 计算图与运行时

| 中文 | 英文/缩写 | 含义 |
| --- | --- | --- |
| 计算图 | graph | 节点与连接的 DAG/子图 |
| 节点 | node | Actor，循环 `exec` 收发消息 |
| 端口 | port | 节点的输入/输出端点 |
| 连接 | connection | `ports = ["a:out","b:inp"]` |
| 通道 | channel | 有界/无界消息队列，`cap` 容量 |
| 反压 | back-pressure | 下游慢导致上游等待 |
| 子图 | subgraph | 可被 `ty` 复用的图 |
| 共享节点 | shared node | 顶层 `[[nodes]]`，应用级一份 |
| 克隆 | cloned/parallelism | 同一逻辑节点的多实例 |
| 动态子图 | dynamic subgraph | `DynDemux`/`DynPorts` 按流创建 |
| 消息 | message | 通道中的载荷 |
| 信封 | Envelope | 路由/调度元数据 + payload |
| 帧结果 | FrameResult | 一帧的 items/images/binds/metas |
| 目标结果 | ItemResult | 单个检测/属性结果 |
| 部分 ID | partial_id | Reorder 排序键 |
| 跳过 | skipped | 节点可跳过但仍转发 |

## 模型与视觉

| 中文 | 英文/缩写 | 含义 |
| --- | --- | --- |
| 模型契约 | model contract | `param.json` 的完整声明 |
| 模型类型 | model_type | Filler/后处理注册键 |
| 推理框架 | model_framework | `mxr`/`mge`/`neu`/`om` 等 |
| 预处理 | preprocess | 颜色/尺寸/归一化/裁剪 |
| 后处理 | postprocess | 张量→框/类别/关键点 |
| 填充器 | Filler | pplcore-std 的模型后处理器 |
| 锚框 | anchor | 检测框先验 |
| 非极大值抑制 | NMS | 去除重复框 |
| 交并比 | IoU | 框重叠度量 |
| 置信度 | confidence/score | 检测/分类/PF 分数 |
| 关键点 | keypoint | 坐标+置信度 |
| 分割 | segmentation | 像素级掩码 |
| 跟踪 | tracking | 跨帧分配 track_id |
| 属性域 | domain_name | `classified_results`/`regressed_results` 的键 |
| 分类 | classification | 输出类别概率 |
| 回归/PF | regression/PF | 输出标量/质量分 |
| 量化 | quantization | 整型/定点表示 |
| 布局 | layout | NCHW/NHWC/NCM/NC |
| 步长 | stride | 一行/一个样本的物理跨度 |
| NV12 | NV12 | Y 平面+UV 交错，4:2:0 |
| NV21 | NV21 | 同 NV12，V/U 顺序相反 |

## 报警与过滤

| 中文 | 英文/缩写 | 含义 |
| --- | --- | --- |
| 报警引擎 | AlarmV2 | 按规则/ROI/过滤链/后处理收窄候选 |
| 规则 | AlarmRule | 平台下发的实例 |
| 中间状态 | AlarmIntermediateInfo | 每帧的过滤/元数据状态 |
| 过滤器 | FilterBase | 报警过滤扩展点 |
| 描述 | describe | 记录每个候选 PASS/DROP |
| 冷却 | cooldown | 报警后一段时间内抑制 |
| 持续时长 | duration/window | 目标需持续满足的时间 |
| ROI | region of interest | 多边形/线段区域 |
| 遮罩 | mask | 排除区域 |
| 帧级报警 | frame alarm | 无框/区域状态报警 |
| 报警标志 | alarm_flag | 每 ROI 是否应报警 |
| 自定义参数 | custom/extra_rule | 业务参数通道 |
| 去重 | duplicate filter | 抑制重复上报 |
| 静态误检 | static false positive | 长时间不动的框/帧 |

## 工具与交付

| 中文 | 英文/缩写 | 含义 |
| --- | --- | --- |
| 图模板库 | pplcore-template | Python 图构建 DSL/优化器 |
| 打包工具 | pplpack | 编图/whl/镜像/pkg/tar |
| 推理启动器 | pplinf | launcher/backend/runner/评测 |
| 重打包器 | repacker | 安装 models/libs |
| 模型仓库 | AIS | 模型/数据/算法包/远程构建 |
| 服务 | Glider | gRPC 分析服务 |
| 监控 | glider-monitor | HTTP 监控/画廊 |
| 嵌入式 C SDK | MMCV | 本生态的 MegFlow C SDK |
| 解码抽象 | AVRS | 解复用/解码后端 |
| 硬件抽象 | MPP | 推理/图像/编解码 |
| 镜像标签 | image tag | `registry/name:version-stage.commit.buildtime` |
| 摘要 | digest | 镜像内容哈希 |
| 产物链 | artifact chain | 源→生成物→镜像→YAML→运行 |

## 易混词

| 不要混淆 | 区别 |
| --- | --- |
| MMCV vs OpenMMLab MMCV | 前者是本生态 C SDK |
| pplcore-rs vs pplcore-std | 报警/legacy vs 标准视觉/Filler |
| model_type registry vs filter registry | 模型后处理 vs 报警过滤 |
| event_type vs target_type vs category | 业务事件/平台目标/模型类别 |
| threshold vs custom | 标准分数阈值 vs 业务参数 |
| cloned vs batch | 实例数 vs 一次推理样本数 |
| decode size vs model input | 分析画面 vs 模型预处理尺寸 |
| Frame.width vs display_width | stride vs 可见宽度 |
