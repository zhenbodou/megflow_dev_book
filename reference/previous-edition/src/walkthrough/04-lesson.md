# 第4课 亲手实现Frame：显示尺寸、stride与身份

本节成品：写出Frame数据类并让带padding的像素测试通过。

前置与起点：第3课；知道Python dataclass是自动生成初始化方法的数据类。

## 先理解这一层

一行像素可能有对齐填充。例如显示宽度1的RGB行只需3字节，但stride可能为6；第二行第一个像素的起点是6，不是3。索引公式为y×stride+x×3。Frame在构造时验证buffer长度，能够把错误挡在前处理之前。

身份不是一个全局frame_id就够用。至少区分stream和sequence；媒体PTS用于时间规则，处理耗时要用单调时钟，两者不能相减。跨重启复用stream名时，还需要会话generation。本实验只处理一次有限会话，重新运行会建立新状态。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

先执行`python3 scripts/workshop.py start --dest /tmp/my-algorithm-course/chain.py`，打开该文件，按下面代码实现Frame。后续课程继续在同一个文件添加函数。代码中的冻结数据类限制字段重赋值，但bytes本身不可变，二者一起减少异步改帧的歧义。

```python
{{#include ../../labs/full-chain/chain.py:16:38}}
```

```bash
python3 - <<'PYCODE'
import runpy
Frame=runpy.run_path('/tmp/my-algorithm-course/chain.py')['Frame']
f=Frame(bytes([255,0,0,99,99,99,0,0,255,88,88,88]),1,2,6,0,0)
assert f.rgb(0,1)==(0,0,255)
print(f.rgb(0,1))
PYCODE
```

预期(0,0,255)。padding里的99和88不应成为图像像素。先手工算地址，再看rgb方法。

## 故意做错一次

在练习副本中把y*self.stride改为y*self.width*3，第二行会变成(99,99,99)。

## 修复与验收

恢复stride索引；加测x等于width时抛IndexError、buffer缺1字节时抛ValueError。真实AVRS的width/height有stride语义，应同时查看display_width/display_height。

## 对照真实源码与继续阅读

- [深入阅读第6章](../chapters/part1/06-images-video-tensors.md)
- [深入阅读第25章](../chapters/part4/25-resolution-chain.md)
- [深入阅读第46章](../chapters/part7/46-mmcv-and-avrs.md)
