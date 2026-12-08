# 第5课 送帧、解复用、解码与EOF

本节成品：生成真实FFV1视频，解码后验证帧数、格式和PTS。

前置与起点：第4课；FFmpeg/FFprobe在PATH中。

## 先理解这一层

容器记录流和时间信息；解复用器分离视频packet；解码器可能缓存packet，并在输入结束后才吐出最后的帧。因此读完packet不等于所有frame已收齐。B帧还会带来DTS与PTS、输入次序与显示次序的差异。错误恢复需要区分网络读超时、编码损坏、解码器错误和正常EOF。

实验使用FFmpeg作为真实CPU编解码器，但为便于观察，将全部原始数据读入内存，且只接受指定CFR素材；这里用n/FPS重建PTS，仅对该素材成立。生产流必须读取解码后的真实PTS并有有界buffer、取消和尾帧flush，不能照搬这个解码器到RTSP/VFR。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

在练习副本Frame后添加command、fixture、decode。command把非零退出码变成异常；fixture把12帧RGB编码进Matroska；decode先核对尺寸/帧率，再明确请求rgb24。

```python
{{#include ../../labs/full-chain/chain.py:12:13}}
```

```python
{{#include ../../labs/full-chain/chain.py:41:50}}
```

```python
{{#include ../../labs/full-chain/chain.py:53:65}}
```

```bash
python3 - <<'PYCODE'
import runpy
from pathlib import Path
m=runpy.run_path('/tmp/my-algorithm-course/chain.py')
p=Path('/tmp/my-algorithm-course/input.mkv');m['fixture'](p)
frames=list(m['decode'](p))
assert len(frames)==12
print(frames[2].sequence,frames[2].pts,frames[2].rgb(16,12))
PYCODE
```

预期2、0.5、(255,0,0)。真实源码按avrs/src/demux.rs的DemuxI::read→codec.rs的VDecSendI/VDecRecvI→backend具体实现阅读。VDecOpt把decode device、target_device、target_size、interval、keydecode分开，不能把model resize当decode尺寸。

## 故意做错一次

把文件路径改成不存在的文件，观察CalledProcessError；把别的尺寸视频送入decode，应得到教学契约拒绝。

## 修复与验收

恢复fixture路径后成功；排查真实问题先保存stream_info、packet/decoded计数、PTS范围，再查库加载/backend。不要在打不开文件时改模型。

## 对照真实源码与继续阅读

- [深入阅读第25章](../chapters/part4/25-resolution-chain.md)
- [深入阅读第46章](../chapters/part7/46-mmcv-and-avrs.md)
- [深入阅读第59章](../chapters/part9/59-bw10-adaptation.md)
