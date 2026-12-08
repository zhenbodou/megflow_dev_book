# 第6课 前处理：从RGB字节到可解释的NCHW

本节成品：写出letterbox并保存可核对的Tensor。

前置与起点：第4—5课。

## 先理解这一层

NCHW是[batch,channel,height,width]；单样本红通道位置为0到H×W-1，绿通道随后，蓝通道最后。NHWC把每个像素的通道相邻存放，二者不是只改shape即可互换。UInt8输入和Float32归一化也不能混用。

等比缩放后需要记录实际缩放宽高rw、rh，再使用sx=rw/原宽、sy=rh/原高做逆变换。取整可能让两个比值略不同，不能只记一个理论scale。这里最近邻采样用于便于手算，生产模型的插值、padding、mean/std、通道顺序必须完全按训练/转换契约执行。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

在练习副本继续添加preprocess。先看tensor长度3×32×32，再逐行跟踪通道偏移，最后看transform怎样记录padding。
```python
{{#include ../../labs/full-chain/chain.py:68:81}}
```

```bash
python3 - <<'PYCODE'
import runpy
m=runpy.run_path('/tmp/my-algorithm-course/chain.py')
f=list(m['decode']('/tmp/my-algorithm-course/input.mkv'))[2]
t,g=m['preprocess'](f)
print(g)
assert len(t)==3072
assert g['top']==4 and g['sx']==.5
print(t[10*32+8],t[2*32*32+10*32+8])
PYCODE
```

预期top=4、sx=sy=0.5，选定目标像素红通道为1、蓝通道为0。基线输出tensor.json可同时检查shape、数值、transform，便于将来与真实dump比对。

## 故意做错一次

把红蓝通道互换会使后续red detector无候选；这和高阈值过滤不同，raw_count就已经为0。

## 修复与验收

恢复RGB；再用带stride的Frame测试前处理，确保逐行取像素。真实链路继续读pplcore-std/src/image_ops及模型输入dtype处理。

## 对照真实源码与继续阅读

- [深入阅读第6章](../chapters/part1/06-images-video-tensors.md)
- [深入阅读第20章](../chapters/part4/20-param-json-contract.md)
- [深入阅读第54章](../chapters/part8/54-inference-artifact-dump.md)
- [深入阅读第55章](../chapters/part8/55-visualization-and-result-artifacts.md)
