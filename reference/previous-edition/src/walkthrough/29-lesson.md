# 第29课 毕业工程：从单流教学链走到多模型多卡算法仓

本节成品：分四轮实现和验收一个复杂仓，逐步撤去提示。

前置与起点：全部前置课程；真实设备阶段需目标平台环境。

## 先理解这一层

复杂仓的难点来自组合约束：多模型共享资源、检测与属性父子关系、不同卡片规则、图重建、跨流状态、队列背压、设备内存和发布兼容。不能给“任意复杂算法仓”一个无条件保证，但可以用逐项可复核的工程能力持续扩大处理范围。

第一轮用教学CPU链解释每个中间值；第二轮在隔离练习仓开发一张卡；第三轮组合多个模型/卡并测试共享与隔离；第四轮在真实平台上构建、测试、排障和维护变更。没有设备证据时第四轮应保持未完成。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

第一轮：从空文件复写第4—13课，不看参考答案完成完整视频链，输入换为蓝色矩形时明确是变更算法需求还是健康负样本。交源码、测试、媒体和解释。

第二轮：挑一张已有标准卡，复用模型和通用组件。按命名表建schema/defaults/config/graph/spec；新增一个通用组件不支持的自定义规则；让describe能解释通过与拒绝。先本地单元/配置/图验证，再打包、正反例pplinf。

第三轮：增加人检测→裁剪→关键点/属性和一个物体事件；图片和视频分开配置；两流同frame_id、配置更新、结束track、无目标帧、满batch与partial batch、慢输出都要验。确认同一个模型是否真的共享Session，别只看图节点名。

第四轮：用同一素材在两个目标平台建立逐卡行为/性能对照；制造一个库加载故障和一个结果语义故障，由另一个人仅凭交付物复现。写发布/回滚步骤和兼容性说明，修复后回归所有受影响卡。

验收每轮先给一份真实结果，再解释未覆盖项；空结果的合理性必须由负样本定义证明。高级设计/评分材料见第78、80章。

## 故意做错一次

用纯CPU合成实验宣称已掌握真实火焰/姿态精度或嵌入式SDK安全。

## 修复与验收

将算法正确性、框架行为、设备集成、性能和业务验收分开给证据；缺一项就明确下一轮补足。


## 真实仓切片：共享 stem 新增一张卡

```bash
MEGFLOW_BUILDING_ROOT=<path-to>/megflow-building-std BOOK_PYTHON=<graph-python> \
  ./labs/warehouse-slice/run_lab.sh
```

起始只加配置：6 个 AlarmV2、新卡缺失，检查失败；完成加 `AlertGraph`：8 个 AlarmV2，image/video 各一个新卡，`CropSkeletonAttrInference` 仍为 2 个顶层声明（未新增模型）。它真实运行 `compile_graph`，不打包/不推理/不验证设备。

## 对照真实源码与继续阅读

- [深入阅读第63章](../chapters/part10/63-project-read-card.md)
- [深入阅读第64章](../chapters/part10/64-project-threshold-change.md)
- [深入阅读第65章](../chapters/part10/65-project-replace-model.md)
- [深入阅读第66章](../chapters/part10/66-project-custom-filter.md)
- [深入阅读第67章](../chapters/part10/67-project-custom-warehouse.md)
- [深入阅读第68章](../chapters/part10/68-project-package-acceptance.md)
- [深入阅读第69章](../chapters/part10/69-project-fault-diagnosis.md)
- [深入阅读第70章](../chapters/part10/70-project-performance-optimization.md)
- [深入阅读第78章](../chapters/part11/78-complex-warehouse-design.md)
- [深入阅读第80章](../chapters/part11/80-expert-assessment.md)
