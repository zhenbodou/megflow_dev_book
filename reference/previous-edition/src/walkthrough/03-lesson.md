# 第3课 先定义帧、Tensor和结果的契约

本节成品：画出本书第一条流水线，并能给每个值标注单位。

前置与起点：第1—2课。

## 先理解这一层

压缩文件不是帧；解复用得到编码packet，解码器才输出像素frame。frame通常同时具有显示尺寸、stride、格式、设备和PTS。Tensor又增加dtype、layout、shape和归一化契约。box必须说明在哪个坐标系、右下边界是否包含、是否归一化。

本书CPU实验固定64×48、4fps、12帧，RGB24，box采用左闭右开的像素坐标。原图经过等比缩放成为32×24，再上下各填4像素成为32×32；Tensor是float RGB NCHW。教学推理输出两个重复框，经NMS留下一个。录像第2至9帧存在红色矩形，满足持续0.5秒后报警，冷却1秒。

不要把教学参数套到真实模型：真实仓的图像尺寸、批次、模型类别和输出分支来自param.json及图，不来自这本书的常量。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 labs/full-chain/chain.py --out /tmp/my-algorithm-course/baseline
cat /tmp/my-algorithm-course/baseline/summary.json
```

基线应是frames=12、raw_proposals=16、detections=8、alarms=2。先把这四个量抄进笔记，再解释为何16个候选只能得到8个检测，而8个检测只产生2次报警。后面每课都回到这个基线做单变量实验。

数据流：压缩视频→RGB Frame→NCHW→候选框→原图框/NMS→track→ROI/时间状态→报警→PNG/视频/JSONL。图运行时负责如何运行这些节点，算法仓负责组合和业务契约。

## 故意做错一次

把“运行成功”和“报警大于0”混为一谈会误诊健康负样本。下一课开始分别记录每层计数。

## 修复与验收

16来自每个目标帧的2个重复proposal；NMS得8；连续状态首次在sequence=4报警，随后sequence=8再次报警。

## 对照真实源码与继续阅读

- [深入阅读第6章](../chapters/part1/06-images-video-tensors.md)
- [深入阅读第7章](../chapters/part1/07-cv-tasks-and-alarm-semantics.md)
- [深入阅读第9章](../chapters/part2/09-pipeline-anatomy.md)
- [深入阅读第12章](../chapters/part2/12-from-lab-to-real-warehouse.md)
