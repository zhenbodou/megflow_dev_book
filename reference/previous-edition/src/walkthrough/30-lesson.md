# 第30课 把“所有代码”变成可维护的学习档案

本节成品：建立逐文件阅读与维护证据，不把文件数量当掌握程度。

前置与起点：第16—20、29课。

## 先理解这一层

源码会变化，专家能力也需要持续维护。清单覆盖仓库文件，只能说明阅读范围存在；解释、追踪、改动和验证需要个人证据。本书保留五核心项目及支持项目的候选源码清单，明确排除了vendor、payload和构建缓存，不声称其中每个文件都已逐行讲解。

逐文件学习采用五个状态：unread→explained→traced→modified→verified。进入explained要能解释输入/输出/不变量；traced能给出调用链和运行证据；modified要有最小补丁；verified要有适当回归与设备证据。源码hash变化后需要复核，不继承旧状态。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 scripts/source_study.py index --output /tmp/my-algorithm-course/inventory.json
python3 scripts/source_study.py check --help
```

按meta/core-maintenance-curriculum.json的模块划分，从MegFlow config/node/channel开始，再走PPLCore、std、MMCV、Glider。为每次读源码保存一篇自己的笔记：路径/hash、功能解释、上下游、关键不变量、可能故障、修改和测试。旧清单的状态不代表你已读过，保持空ledger开始。

后面的80章深入阅读和附录提供具体领域资料、旧代码答案和五项目维护题。新主线30课承担按顺序带做，深入阅读承担横向查阅。五项目每个都必须实际完成至少一次受控维护、一次边界故障复现、一次集成验收，才能把相应模块记为verified。不能只因为离线测试全通过，就勾选真实项目已掌握。

## 故意做错一次

源码已更新但学习记录仍写verified；或读完模块名称就计为精通。

## 修复与验收

比对hash并重走受影响调用链；保留最近一次有效测试和真实限制。按问题需要继续加深，而不是承诺书可穷尽全部未来内容。

## 对照真实源码与继续阅读

- [深入阅读第71章](../chapters/part11/71-expert-contract.md)
- [深入阅读第72章](../chapters/part11/72-source-study-atlas.md)
- [深入阅读第73章](../chapters/part11/73-megflow-maintainer.md)
- [深入阅读第74章](../chapters/part11/74-pplcore-rs-maintainer.md)
- [深入阅读第75章](../chapters/part11/75-pplcore-std-maintainer.md)
- [深入阅读第76章](../chapters/part11/76-mmcv-maintainer.md)
- [深入阅读第77章](../chapters/part11/77-glider-maintainer.md)
- [深入阅读第78章](../chapters/part11/78-complex-warehouse-design.md)
- [深入阅读第79章](../chapters/part11/79-diagnostic-apprenticeship.md)
- [深入阅读第80章](../chapters/part11/80-expert-assessment.md)
