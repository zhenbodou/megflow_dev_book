# 第10课 过滤与报警：用时间状态机解释每一次触发

本节成品：实现ROI、持续时间、冷却和关流清理。

前置与起点：第9课；区别媒体时间与处理时间。

## 先理解这一层

业务规则将检测转成事件：目标中心须在ROI内，连续满足至少0.5秒，报警后冷却1秒。状态键为stream/revision/track。没有目标时清掉连续状态；新revision重建状态。重复或迟到帧忽略，间隔大于0.3秒视为中断。0.3只适用于4fps实验，真实系统必须根据采样、丢帧和业务语义选择。

本课链路要求配置版本单调推进，不能处理外部传来的旧版本回滚；更完整版本在expert-state-machine实验中显式拒绝旧revision。状态机也不是跟踪器，不负责推断目标是否为同一实体。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

添加Alarm。在纸上列出sequence=2,3,4时pts=0.5,0.75,1.0，第一次满足0.5秒在4。冷却后下一次为8。
```python
{{#include ../../labs/full-chain/chain.py:150:181}}
```

```bash
python3 -m unittest discover -s labs/full-chain -p test_chain.py -v
python3 -m unittest discover -s labs/expert-state-machine -v
```

第一条测试验证完整参考代码；要验证自己的副本，继续到第11课使用run结果比较。现在先手工创建Frame及item调用Alarm.update，观察states中的since/last/alarm，不要只看最终alarm数量。

## 故意做错一次

删除空帧时的active清理，会把目标离开期间也计入连续时间；关流不close则下次同stream可能带入旧状态。

## 修复与验收

恢复清理；进一步使用TemporalRule实验验证TTL、两流不同时间轴、revision回滚、结束track、边界持续时间和冷却。

## 对照真实源码与继续阅读

- [深入阅读第27章](../chapters/part5/27-alarmv2-model.md)
- [深入阅读第28章](../chapters/part5/28-standard-filter-chain.md)
- [深入阅读第30章](../chapters/part5/30-filter-state-and-image-video.md)
- [深入阅读第31章](../chapters/part5/31-custom-params-dynamic-rules.md)
- [深入阅读第32章](../chapters/part5/32-frame-level-absence-alarm.md)
- [深入阅读第74章](../chapters/part11/74-pplcore-rs-maintainer.md)
