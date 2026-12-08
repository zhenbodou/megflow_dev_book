# 第23课 从单条规则做成一张算法卡

本节成品：建立event、target、category、threshold和schema的一致性表。

前置与起点：第17、22课。

## 先理解这一层

卡片描述外部用户能配置和看到的能力，和模型类别不一一对应。event可能是ai-paas/legacy/limbo映射；target_type与模型class也未必同名。threshold键要使用当前实际消费的完整名称，不能根据UI显示名推导。

图片通常是单帧判断，视频才有时长、冷却、跟踪等控制；不要给图片表单暴露无效的持续时间。自定义参数进入extendParams.custom，再通过AlarmRule.extra_rule消费；保留已有标准阈值字段的语义。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

以本书RED_OBJECT为练习规格，先写一张表：外部event=RED_OBJECT，内部模型class=red-object，target=object，score门限0.9，duration0.5秒，cooldown1秒，ROI使用原图像素。将它们写到自己的JSON配置，再在练习run中读取并验证；不要继续使用散落的硬编码。

接着对照真实building FIRE，逐文件检查configs、specs下defaults/schema/algo.yaml、图alert kinds和Rust查阈值位置。当前模型阈值键包括FIRE__FIRE__fire，用户短键与模型完整键不能互换；以实际源码为准。

受控变更练习：把RED_OBJECT重命名为RED_REGION，先用全仓搜索列出影响面，再一次性更新配置、输出、schema、测试素材与断言。仅改输出字段会让客户端和规则配置错位。参考答案提供迁移表，不提供未验证生产补丁。

## 故意做错一次

过滤器正常但规则不匹配event/target，或用户阈值改了未到实际读取点。

## 修复与验收

先打印规则映射与有效阈值，确认它们进入相同事件/目标，再检查filter describe。

## 对照真实源码与继续阅读

- [深入阅读第18章](../chapters/part3/18-card-schema-defaults-algo-yaml.md)
- [深入阅读第24章](../chapters/part4/24-threshold-layers.md)
- [深入阅读第31章](../chapters/part5/31-custom-params-dynamic-rules.md)
- [深入阅读第33章](../chapters/part5/33-event-rename-atomic-change.md)
- [深入阅读第37章](../chapters/part6/37-custom-warehouse-naming.md)
