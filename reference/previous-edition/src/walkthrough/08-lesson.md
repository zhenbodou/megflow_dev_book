# 第8课 后处理：还原坐标、过滤分数与NMS

本节成品：实现IoU和按类别NMS，把模型框恢复为原图框。

前置与起点：第7课；能够区分模型空间与原图空间。

## 先理解这一层

坐标还原先减padding再除缩放；把结果裁剪到显示尺寸。IoU是交集面积/并集面积；边缘刚好相接时交集为0。按score降序贪心保留框，仅在同类别IoU超过阈值时抑制后续框。不同类别是否应互相抑制属于模型契约，不能默认。

NaN比较可能绕过阈值逻辑，所以显式拒绝非有限分数和坐标。模型阈值、NMS阈值与AlarmV2业务阈值作用阶段不同。候选被早期阈值删除以后，后期放宽业务阈值无效。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

添加iou和postprocess。
```python
{{#include ../../labs/full-chain/chain.py:98:103}}
```

```python
{{#include ../../labs/full-chain/chain.py:106:126}}
```

```bash
python3 - <<'PYCODE'
import runpy
m=runpy.run_path('/tmp/my-algorithm-course/chain.py');f=list(m['decode']('/tmp/my-algorithm-course/input.mkv'))[2]
t,g=m['preprocess'](f);p=m['infer'](t,g)
o=m['postprocess'](p,g,f,threshold=.8)
assert len(o)==1 and o[0]['box']==[16,12,40,32]
assert m['postprocess'](p,g,f,threshold=.99)==[]
print(o)
PYCODE
```

先用0.8阈值让两个重复候选进入NMS；默认0.9时低分候选先被分数过滤。二者都得到一个框，但消失原因不同，应分别设置计数。

## 故意做错一次

漏减top会使y整体下移8个原图像素；若图看起来框偏移，先核对transform，而不是改anchor。

## 修复与验收

恢复(y-top)/sy。再测零面积、全越界框、同类别重复框及不同类别重叠框。

## 对照真实源码与继续阅读

- [深入阅读第22章](../chapters/part4/22-detector-postprocess-contracts.md)
- [深入阅读第24章](../chapters/part4/24-threshold-layers.md)
- [深入阅读第55章](../chapters/part8/55-visualization-and-result-artifacts.md)
- [深入阅读第62章](../chapters/part9/62-ax650n-nchw-postprocess.md)
