# 第1课 先学会在终端里完成一次实验

本节成品：创建自己的练习目录，运行Python和测试，不修改业务仓。

前置与起点：零基础；先读深入阅读的Linux、Python章节。

## 先理解这一层

终端中的命令由程序名和参数组成。`pwd`显示当前目录；`cd`改变目录；相对路径以当前目录为起点。书里的“书根目录”是包含book.toml的目录。`python3 file.py`是启动进程执行文件；退出码0表示程序完成，不能直接推出算法正确。`/tmp`适合本教程的可删除实验产物，不用于保存唯一的学习笔记。

Python的变量是对象的名字；list保存有序数据，dict按键取值，def定义函数，class把数据与方法组织起来。先运行下面短程序，再读输出。`assert`在条件不成立时抛出异常，是本教程的小型验收。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
pwd
python3 --version
python3 - <<'PYCODE'
pixels = [255, 0, 0]
frame = {'width': 1, 'rgb': pixels}
def red_value(frame):
    return frame['rgb'][0] / 255.0
assert red_value(frame) == 1.0
print(frame['width'], red_value(frame))
PYCODE
mkdir -p /tmp/my-algorithm-course
python3 -m unittest discover -s labs/foundations -v
```

应看到`1 1.0`和测试结果。把pixels[0]改为128，先手算128/255，再运行；不要把答案写死在函数里。然后用`python3 -c 'import sys; print(sys.executable)'`定位解释器，避免把两个Python环境混用。

## 故意做错一次

从错误目录执行测试会找不到labs；先用pwd确认，再回到书根目录。把字典width写成widht，观察KeyError，按异常最后一行定位访问点。

## 修复与验收

恢复width拼写，重新跑同一条命令。你应能够解释“路径错误”和“程序访问不存在字段”为什么是两个不同层的问题。

## 对照真实源码与继续阅读

- [深入阅读第1章](../chapters/part1/01-linux-foundations.md)
- [深入阅读第3章](../chapters/part1/03-python-foundations.md)
- [深入阅读第5章](../chapters/part1/05-data-formats-and-templates.md)
