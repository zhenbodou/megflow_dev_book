# 第7课 推理接口与教学后端：先让每个输出可解释

本节成品：实现一个可替换的教学推理函数，认识真实后端契约。

前置与起点：第6课。

## 先理解这一层

推理引擎接收输入tensor并输出tensor，不直接产生业务报警。真实MPP还管理device、Model、Session、buffer和同步。模型输入配置、模型文件和runtime库必须匹配。教学infer没有模型权重，而是按红色像素求框；这样每个数都能手算，但不具备火焰识别或泛化能力。

这里特意输出两个同框候选，score分别为0.95和0.85，类别red-object。半开边界max+1使单个像素宽高也能为1。将来替换成真实后端时，应把这个函数边界替换为Session执行和输出解析，保留输入/输出身份与transform。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

在练习副本添加infer。用上节Tensor调用它，预期box=[8,10,20,20]，两个分数分别为0.95/0.85。模型空间的y起点10包含上方padding4和原图y=12缩放后的6。
```python
{{#include ../../labs/full-chain/chain.py:84:95}}
```

```bash
python3 - <<'PYCODE'
import runpy
m=runpy.run_path('/tmp/my-algorithm-course/chain.py')
f=list(m['decode']('/tmp/my-algorithm-course/input.mkv'))[2]
t,g=m['preprocess'](f)
print(m['infer'](t,g))
assert m['infer'](t,g,swap_rb=True)==[]
PYCODE
```

做一张纯黑Frame再运行，应返回空列表；空列表是正常的阴性输出。真实模型调试先核对tensor名称、shape、dtype及输入数值，不直接调报警。

## 故意做错一次

交换red/blue后raw为空。若后处理阈值改变但raw仍空，无法补回推理阶段已经没有的候选。

## 修复与验收

修正通道契约。真实模型输出不要盲目sigmoid，也不要未经代码核对就乘centerness；当前building fire有专用后处理。

## 对照真实源码与继续阅读

- [深入阅读第20章](../chapters/part4/20-param-json-contract.md)
- [深入阅读第21章](../chapters/part4/21-model-provenance.md)
- [深入阅读第22章](../chapters/part4/22-detector-postprocess-contracts.md)
- [深入阅读第45章](../chapters/part7/45-mpp-ffi-and-backends.md)
