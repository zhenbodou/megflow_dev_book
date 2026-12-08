# 第11课 编码与输出：跑通自己写的完整视频链

本节成品：产出画框视频、报警截图、Tensor和逐帧JSONL。

前置与起点：第4—10课的函数已按顺序写入练习副本。

## 先理解这一层

画框必须使用原图坐标和原图stride。编码器接收像素并压缩成媒体，输出层再把媒体路径、报警元数据和请求身份交给调用方。报警截图与持续录像是不同产物：没有报警时仍可有录像，但不应保留上次运行的截图。

本课用FFV1验证无损像素链，PNG验证报警截图；生产环境还需codec、GOP、码率、时间戳、文件/流封装、缓冲和失败重试。JSON序列化成功也不代表外部接收成功；实际服务需要确认发送、重试/幂等策略和输出schema。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

最后添加draw和run。练习副本已在starter导入所有依赖；W/H/FPS固定为64/48/4。复制run后给文件底部添加如下入口，再执行。
```python
{{#include ../../labs/full-chain/chain.py:184:192}}
```

```python
{{#include ../../labs/full-chain/chain.py:195:223}}
```

```bash
cat >> /tmp/my-algorithm-course/chain.py <<'PYCODE'
if __name__ == '__main__':
    print(run('/tmp/my-algorithm-course/my-result'))
PYCODE
python3 /tmp/my-algorithm-course/chain.py
ffprobe -v error -show_entries stream=width,height,nb_frames -of json /tmp/my-algorithm-course/my-result/annotated.mkv
```

应得到12/16/8/2基线，alarm.png可打开，results.jsonl在sequence=4和8含事件。运行`python3 scripts/workshop.py compare --dest /tmp/my-algorithm-course/chain.py`，用行为验证自己版本；若中途无法继续，可用workshop.py solution恢复指定阶段，但应在笔记标明参考答案恢复。

图像编码的真实AVRS入口为codec.rs::IEncI::encode。不要因为这里输出了视频，就宣称AVRS包装器提供同样的视频编码API；应继续查实际MPP/vendor实现。

## 已实际生成的基线产物

下面是本书实验生成的报警截图，绿色边框来自原图坐标，红色矩形来自合成输入。它只是编码和坐标的验证素材，不是真实业务检测效果。

![CPU链路生成的报警截图](../assets/full-chain/alarm.png)

- [逐帧JSONL](../assets/full-chain/results.jsonl)
- [前处理Tensor和transform](../assets/full-chain/tensor.json)
- [计数摘要](../assets/full-chain/summary.json)
- [画框视频Matroska/FFV1](../assets/full-chain/annotated.mkv)（可下载后用支持FFV1的播放器查看）

## 故意做错一次

先跑健康版本再跑无报警版本，若alarm.png还存在，可能是旧产物。

## 修复与验收

run明确unlink旧截图。对真实输出排查要同时看当前request/stream身份、产生时间与文件内容。

## 对照真实源码与继续阅读

- [深入阅读第41章](../chapters/part6/41-test-media-and-per-card-acceptance.md)
- [深入阅读第42章](../chapters/part6/42-delivery-evidence-and-handover.md)
- [深入阅读第45章](../chapters/part7/45-mpp-ffi-and-backends.md)
- [深入阅读第46章](../chapters/part7/46-mmcv-and-avrs.md)
- [深入阅读第55章](../chapters/part8/55-visualization-and-result-artifacts.md)
