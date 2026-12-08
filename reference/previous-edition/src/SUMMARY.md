# 从第一行代码开始

- [新书导读与使用约定](course-intro.md)
- [提示词与课程要求](authoring-prompt.md)
- [新书验证与范围](verification.md)


# 带做阶段 1

- [第1课 先学会在终端里完成一次实验](walkthrough/01-lesson.md)
- [第2课 Rust与C的最小入门：所有权决定能否安全送帧](walkthrough/02-lesson.md)
- [第3课 先定义帧、Tensor和结果的契约](walkthrough/03-lesson.md)

# 带做阶段 4

- [第4课 亲手实现Frame：显示尺寸、stride与身份](walkthrough/04-lesson.md)
- [第5课 送帧、解复用、解码与EOF](walkthrough/05-lesson.md)
- [第6课 前处理：从RGB字节到可解释的NCHW](walkthrough/06-lesson.md)
- [第7课 推理接口与教学后端：先让每个输出可解释](walkthrough/07-lesson.md)
- [第8课 后处理：还原坐标、过滤分数与NMS](walkthrough/08-lesson.md)
- [第9课 跟踪、跨帧关联与多流身份](walkthrough/09-lesson.md)
- [第10课 过滤与报警：用时间状态机解释每一次触发](walkthrough/10-lesson.md)
- [第11课 编码与输出：跑通自己写的完整视频链](walkthrough/11-lesson.md)

# 带做阶段 12

- [第12课 开发一个可调用服务：请求、校验与错误边界](walkthrough/12-lesson.md)
- [第13课 从头写最小Rust运行时：注册、图、有界通道与关闭](walkthrough/13-lesson.md)
- [第14课 异步、锁、取消和资源：读懂Send错误](walkthrough/14-lesson.md)
- [第15课 真实C调用Rust动态库：复制、回调、flush与release](walkthrough/15-lesson.md)

# 带做阶段 16

- [第16课 MegFlow源码带读：把配置变成运行中的节点](walkthrough/16-lesson.md)
- [第17课 pplcore-rs源码带做：从规则到过滤器证据](walkthrough/17-lesson.md)
- [第18课 pplcore-std源码带读：模型、Session、批次与Filler](walkthrough/18-lesson.md)
- [第19课 MMCV源码带读：从C入口追到回调结束](walkthrough/19-lesson.md)
- [第20课 Glider源码带读：proto、选图、复用、重建与监控](walkthrough/20-lesson.md)

# 带做阶段 21

- [第21课 分类、关键点、绑定与分割：扩展模型家族](walkthrough/21-lesson.md)
- [第22课 图生成与配置：亲手追一个参数穿过三层](walkthrough/22-lesson.md)
- [第23课 从单条规则做成一张算法卡](walkthrough/23-lesson.md)
- [第24课 从源码到镜像到pplinf：交付链也是程序的一部分](walkthrough/24-lesson.md)

# 带做阶段 25

- [第25课 建立观测：在问题消失的位置之前保存证据](walkthrough/25-lesson.md)
- [第26课 跨平台、MPP与AVRS：找准ABI和设备边界](walkthrough/26-lesson.md)
- [第27课 性能优化：用队列和数据移动解释瓶颈](walkthrough/27-lesson.md)
- [第28课 故障排查带练：未知故障、最小复现与回归](walkthrough/28-lesson.md)

# 带做阶段 29

- [第29课 毕业工程：从单流教学链走到多模型多卡算法仓](walkthrough/29-lesson.md)
- [第30课 把“所有代码”变成可维护的学习档案](walkthrough/30-lesson.md)

- [带做改动的参考答案](walkthrough/answers.md)

# 深入阅读与原有实验资料

# 前言

- [序言：为什么写这本书](introduction.md)
- [如何使用本书](how-to-read.md)

# 第一篇 必要基础与全局地图

- [第 1 章 Linux：路径、进程、日志与动态库](chapters/part1/01-linux-foundations.md)
- [第 2 章 Git：工作区、提交与变更追踪](chapters/part1/02-git-foundations.md)
- [第 3 章 Python：环境、导入与脚本阅读](chapters/part1/03-python-foundations.md)
- [第 4 章 Rust：为阅读 MegFlow 而学](chapters/part1/04-rust-foundations.md)
- [第 5 章 JSON、YAML、TOML、Schema 与模板](chapters/part1/05-data-formats-and-templates.md)
- [第 6 章 图像、视频、像素格式与 Tensor](chapters/part1/06-images-video-tensors.md)
- [第 7 章 视觉任务、跟踪、NMS 与报警语义](chapters/part1/07-cv-tasks-and-alarm-semantics.md)
- [第 8 章 算法仓生态地图与职责边界](chapters/part1/08-ecosystem-map.md)

# 第二篇 从输入到结果的最小闭环

- [第 9 章 图片与视频流水线的解剖](chapters/part2/09-pipeline-anatomy.md)
- [第 10 章 MegFlow 图、节点、消息与并发](chapters/part2/10-megflow-graph-messages.md)
- [第 11 章 实验：搭建可运行的教学流水线](chapters/part2/11-minimal-pipeline-lab.md)
- [第 12 章 把教学流水线映射回真实算法仓](chapters/part2/12-from-lab-to-real-warehouse.md)

# 第三篇 读懂算法仓及配置生成

- [第 13 章 算法仓目录导览](chapters/part3/13-repository-tour.md)
- [第 14 章 三个配置平面：构建期、图期、运行期](chapters/part3/14-three-config-planes.md)
- [第 15 章 逐行读懂 BW10 图生成器](chapters/part3/15-graph-generator-bw10.md)
- [第 16 章 生成 TOML、Glider 与图编译产物](chapters/part3/16-generated-toml-and-glider.md)
- [第 17 章 project.toml、repacker 与包规格](chapters/part3/17-specs-repacker-and-package.md)
- [第 18 章 算法卡 Schema、defaults 与 algo.yaml](chapters/part3/18-card-schema-defaults-algo-yaml.md)
- [第 19 章 配置如何逐层传递与丢失](chapters/part3/19-config-propagation-and-regeneration.md)

# 第四篇 模型契约与算法语义

- [第 20 章 param.json：推理节点的完整契约](chapters/part4/20-param-json-contract.md)
- [第 21 章 模型来源、哈希与替换流程](chapters/part4/21-model-provenance.md)
- [第 22 章 检测后处理契约：anchor、分离输出与 NMS](chapters/part4/22-detector-postprocess-contracts.md)
- [第 23 章 分类、PF、关键点与属性链路](chapters/part4/23-attribute-classification-keypoints.md)
- [第 24 章 三层阈值：模型、后处理与报警](chapters/part4/24-threshold-layers.md)
- [第 25 章 输入流、解码输出与模型输入尺寸](chapters/part4/25-resolution-chain.md)
- [第 26 章 替换模型后的完整验证](chapters/part4/26-model-replacement-validation.md)

# 第五篇 AlarmV2 与业务开发

- [第 27 章 AlarmV2 的数据结构与过滤链](chapters/part5/27-alarmv2-model.md)
- [第 28 章 通用过滤器：优先复用而不是重写](chapters/part5/28-standard-filter-chain.md)
- [第 29 章 开发仓内自定义过滤器](chapters/part5/29-custom-filter-development.md)
- [第 30 章 过滤器状态、跟踪与图片/视频差异](chapters/part5/30-filter-state-and-image-video.md)
- [第 31 章 自定义参数、动态报警与 extra_rule](chapters/part5/31-custom-params-dynamic-rules.md)
- [第 32 章 帧级报警、缺失类算法与无框报警](chapters/part5/32-frame-level-absence-alarm.md)
- [第 33 章 事件改名与阈值的全链路一致性](chapters/part5/33-event-rename-atomic-change.md)
- [第 34 章 describe：为每个候选对象留下证据](chapters/part5/34-describe-filter-evidence.md)

# 第六篇 复用、迁移与完整交付

- [第 35 章 算法仓家族与参考价值](chapters/part6/35-warehouse-family-map.md)
- [第 36 章 跨仓复用卡片、模型与组件](chapters/part6/36-cross-warehouse-reuse.md)
- [第 37 章 新建定制仓与命名契约](chapters/part6/37-custom-warehouse-naming.md)
- [第 38 章 pplpack：从源码到镜像与包](chapters/part6/38-packaging-chain.md)
- [第 39 章 AIS SDK、模型获取与远程构建边界](chapters/part6/39-ais-sdk-and-provenance.md)
- [第 40 章 pplinf：launcher、backend 与测试配置](chapters/part6/40-pplinf-and-test-configs.md)
- [第 41 章 测试素材与逐卡验收](chapters/part6/41-test-media-and-per-card-acceptance.md)
- [第 42 章 交付证据链与交接记录](chapters/part6/42-delivery-evidence-and-handover.md)

# 第七篇 运行时、底层组件与依赖

- [第 43 章 MegFlow 运行时深入](chapters/part7/43-megflow-runtime-deep.md)
- [第 44 章 pplcore-rs 与 pplcore-std 的实际消费路径](chapters/part7/44-pplcore-std-rs-deep.md)
- [第 45 章 MPP：Rust FFI、C++ 实现与动态库](chapters/part7/45-mpp-ffi-and-backends.md)
- [第 46 章 MMCV 与 AVRS：流生命周期与解码](chapters/part7/46-mmcv-and-avrs.md)
- [第 47 章 Glider：gRPC、服务与监控](chapters/part7/47-glider-service-and-monitor.md)
- [第 48 章 Cargo 依赖解析与“为什么修改没有进镜像”](chapters/part7/48-cargo-resolution-and-shipping.md)

# 第八篇 系统化排障与可观测性

- [第 49 章 证据驱动排障法](chapters/part8/49-evidence-driven-debugging.md)
- [第 50 章 区分 launcher、runner 与服务错误](chapters/part8/50-launcher-vs-runner.md)
- [第 51 章 模型加载与动态库故障](chapters/part8/51-model-load-dynamic-library.md)
- [第 52 章 配置反序列化与字段丢失](chapters/part8/52-config-deserialization.md)
- [第 53 章 无报警与运行失败的区别](chapters/part8/53-no-alarm-vs-failure.md)
- [第 54 章 推理输入输出 dump](chapters/part8/54-inference-artifact-dump.md)
- [第 55 章 黑图、错色、布局与结果可视化](chapters/part8/55-visualization-and-result-artifacts.md)
- [第 56 章 Glider 监控、画廊与性能问题](chapters/part8/56-glider-gallery-and-monitor-performance.md)

# 第九篇 跨平台与性能优化

- [第 57 章 平台版图：T4、Atlas、BW10、MC 与 AX650N](chapters/part9/57-platform-landscape.md)
- [第 58 章 交叉编译、Atlas ARM 与 GLIBC](chapters/part9/58-atlas-arm-cross-build.md)
- [第 59 章 BW10 适配：设备、解码、克隆与模型契约](chapters/part9/59-bw10-adaptation.md)
- [第 60 章 MC 平台 batch1/4/8 的原子契约](chapters/part9/60-mc-batch-lifecycle.md)
- [第 61 章 性能指标、批处理与 NPU 利用率](chapters/part9/61-performance-metrics-and-tuning.md)
- [第 62 章 AX650N NCHW/NCM 后处理优化](chapters/part9/62-ax650n-nchw-postprocess.md)

# 第十篇 综合项目与专家能力

- [项目一 阅读并解释一张真实算法卡片](chapters/part10/63-project-read-card.md)
- [项目二 修改阈值并证明参数到达消费者](chapters/part10/64-project-threshold-change.md)
- [项目三 替换模型并验证完整契约](chapters/part10/65-project-replace-model.md)
- [项目四 实现一个通用组件无法满足的过滤器](chapters/part10/66-project-custom-filter.md)
- [项目五 复用多仓卡片组装定制仓](chapters/part10/67-project-custom-warehouse.md)
- [项目六 打包与逐卡验收](chapters/part10/68-project-package-acceptance.md)
- [项目七 对一个故障做证据驱动排查](chapters/part10/69-project-fault-diagnosis.md)
- [项目八 对一个实际瓶颈做可复现优化](chapters/part10/70-project-performance-optimization.md)

# 第十一篇 核心框架维护与专家训练

- [第71章 专家能力目标与掌握等级](chapters/part11/71-expert-contract.md)
- [第72章 全代码地图与学习账本](chapters/part11/72-source-study-atlas.md)
- [第73章 MegFlow运行时与宏维护](chapters/part11/73-megflow-maintainer.md)
- [第74章 pplcore-rs规则引擎维护](chapters/part11/74-pplcore-rs-maintainer.md)
- [第75章 pplcore-rs-std推理与内存维护](chapters/part11/75-pplcore-std-maintainer.md)
- [第76章 MMCV接口与生命周期维护](chapters/part11/76-mmcv-maintainer.md)
- [第77章 Glider服务与监控维护](chapters/part11/77-glider-maintainer.md)
- [第78章 复杂算法仓设计与状态实验](chapters/part11/78-complex-warehouse-design.md)
- [第79章 未知故障诊断与匿名靶场](chapters/part11/79-diagnostic-apprenticeship.md)
- [第80章 五项目维护与独立交付考核](chapters/part11/80-expert-assessment.md)

# 附录

- [附录 A 中英文术语表](appendix/glossary.md)
- [附录 B 命令与配置速查](appendix/cheatsheet.md)
- [附录 C 项目与源码索引](appendix/source-index.md)
- [附录 D 版本差异与已知限制](appendix/version-differences.md)
- [附录 E 故障检索表](appendix/troubleshooting-index.md)
- [附录 F 习题答案与评分标准](appendix/exercise-answers.md)
- [附录 G 自学路线与知识依赖图](appendix/learning-path.md)
- [附录 H 源资料覆盖矩阵](appendix/coverage-matrix.md)
- [附录 I 验证记录](appendix/validation-record.md)
- [附录 J 后续维护说明](appendix/maintenance-guide.md)

- [附录 K 零基础实操与最小程序](appendix/foundations-workshop.md)
- [附录 L 248 道练习逐题参考答案](appendix/exercise-solutions.md)
- [附录 M 离线故障实验与验收记录](appendix/offline-fault-workshop.md)
- [附录 N 当前纯火焰案例与已有验收证据](appendix/current-case-evidence.md)
- [附录 O 全代码范围与23个模块训练](appendix/source-study-scope.md)
