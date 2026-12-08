# 第27课 性能优化：用队列和数据移动解释瓶颈

本节成品：设计一次能定位瓶颈的实验，避免只看平均FPS。

前置与起点：第13、18、25课。

## 先理解这一层

稳定输入速率λ乘平均停留时间W近似为系统内在途量L。队列持续增长说明生产速率超过消费；增加队列容量只能延迟溢出。batch提升吞吐时也可能增加低负载延迟，cloned增加Actor数量不一定增加设备执行能力。

内存带宽、布局重排、device→host和图片编码都可能占主耗时。NCHW view能避免某些整tensor转置，但后续逐行收集仍可能分配，不能仅凭用了view就宣称零拷贝。优化前后的数值等价和禁用诊断开关时的开销必须分别验证。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 -m unittest discover -s labs/performance -v
cat labs/performance/nchw_view.py
```

先读row方法为什么仍生成list，再找真实Filler发生整tensor复制的位置。选择一个输入tensor固定shape/layout和数据，保存原实现输出；新实现按索引读取同样数据，逐框/逐分数比较误差与排序。之后在相同设备、相同素材、相同并发下记录p50/p95/p99、吞吐、队列长度、RSS、device利用率与丢帧。

在教学runtime测试中，capacity=1的try_send第二次返回Full，证明背压行为；这不是性能基准。真实测速要有预热、固定时长和多轮统计，不能用Python教学循环耗时预测NPU表现。

## 故意做错一次

FPS上升但尾延迟变差，或输出数量减少造成“加速”。

## 修复与验收

先核对输入/输出数量与数值等价，再看等待时间/执行时间分解。对batch、clone和诊断开关每次只改一个变量。

## 对照真实源码与继续阅读

- [深入阅读第57章](../chapters/part9/57-platform-landscape.md)
- [深入阅读第60章](../chapters/part9/60-mc-batch-lifecycle.md)
- [深入阅读第61章](../chapters/part9/61-performance-metrics-and-tuning.md)
- [深入阅读第62章](../chapters/part9/62-ax650n-nchw-postprocess.md)
- [深入阅读第75章](../chapters/part11/75-pplcore-std-maintainer.md)
