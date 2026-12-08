# 第25课 建立观测：在问题消失的位置之前保存证据

本节成品：将原始候选、过滤计数、Tensor与输出连成证据链。

前置与起点：第11、17—18课。

## 先理解这一层

排查最快的路径是先找“最后一层正常”和“第一层异常”。无报警至少可能是无输入、无解码、前处理错、模型无候选、阈值删除、坐标错ROI、时间未满或结果未送达。最终结果只给0无法区分。

教学chain已保存frame身份、raw_count、detections和alarms；tensor.json保存前处理。真实PPLCore dump还涉及feature、环境传播、selector、batch样本和设备读回，启用之前应明确成本与作用范围。诊断开关关闭时不应继续复制tensor或同步device。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 labs/full-chain/chain.py --out /tmp/my-algorithm-course/color --fault color
python3 labs/full-chain/chain.py --out /tmp/my-algorithm-course/threshold --fault threshold
python3 - <<'PYCODE'
import json
from pathlib import Path
for name in ['baseline','color','threshold']:
 print(name,json.loads((Path('/tmp/my-algorithm-course')/name/'summary.json').read_text()))
PYCODE
```

预期color的raw=0；threshold的raw=16但detections=0。这两者最终都没有alarm.png，却应采取不同修复。再读真实inference_dump.rs与模型inference_dump_bridge.rs，查目录创建和host copy发生在启用对象之后的哪个位置。

动手给自己的chain增加每层耗时：用time.perf_counter测执行耗时，别用frame.pts相减；日志带stream/sequence/revision，避免不同流串日志。

## 故意做错一次

看不到dump目录不一定没编译：也可能环境未到runner、selector不匹配，或还没走到写目录的分支。

## 修复与验收

按feature→环境→配置读取时机→选择器→数据转换→创建目录→写入顺序追踪；先定位证据断点。

## 对照真实源码与继续阅读

- [深入阅读第49章](../chapters/part8/49-evidence-driven-debugging.md)
- [深入阅读第53章](../chapters/part8/53-no-alarm-vs-failure.md)
- [深入阅读第54章](../chapters/part8/54-inference-artifact-dump.md)
- [深入阅读第55章](../chapters/part8/55-visualization-and-result-artifacts.md)
- [深入阅读第56章](../chapters/part8/56-glider-gallery-and-monitor-performance.md)
