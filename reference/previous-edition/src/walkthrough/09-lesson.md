# 第9课 跟踪、跨帧关联与多流身份

本节成品：实现最小IoU关联，观察目标消失后的身份变化。

前置与起点：第8课。

## 先理解这一层

检测每帧只产生候选，track_id为时序规则提供关联身份。本课按上一帧同类别最大IoU匹配，旧id每帧最多使用一次；未匹配目标分配新id。关联状态按stream隔离。该算法没有运动预测、遮挡缓存或重识别，目标短暂消失会重新编号，不能当作生产跟踪器。

真实多模型链需要保持frame→item→crop→batch sample→model output的身份。框排序变化不应让属性绑定到另一个目标；并行返回的次序也不能当作输入身份。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

添加Tracker并逐句读eligible/used/out。
```python
{{#include ../../labs/full-chain/chain.py:129:147}}
```

```bash
python3 - <<'PYCODE'
import runpy
Tracker=runpy.run_path('/tmp/my-algorithm-course/chain.py')['Tracker'];t=Tracker()
d=[{'box':[0,0,10,10],'class':'red','score':1}]
a=t.update('a',d)[0]['id'];b=t.update('a',d)[0]['id'];c=t.update('b',d)[0]['id']
assert a==b and a!=c
t.update('a',[])
assert t.update('a',d)[0]['id']!=a
print(a,b,c)
PYCODE
```

预期1、1、2。然后给第二帧两个目标交换顺序，确认匹配依赖空间关系而非列表下标。学习真实tracker前，先在图中查它是否仅视频启用，以及miss_tolerance/min_boxes等实际配置。

## 故意做错一次

如果把previous按一个全局列表存储，两流同位置目标会共享id；单流测试无法发现。

## 修复与验收

恢复按stream分桶。复杂遮挡问题需要追真实tracker/生命周期契约，本课只证明最简单的关联和隔离。

## 对照真实源码与继续阅读

- [深入阅读第7章](../chapters/part1/07-cv-tasks-and-alarm-semantics.md)
- [深入阅读第23章](../chapters/part4/23-attribute-classification-keypoints.md)
- [深入阅读第30章](../chapters/part5/30-filter-state-and-image-video.md)
- [深入阅读第75章](../chapters/part11/75-pplcore-std-maintainer.md)
