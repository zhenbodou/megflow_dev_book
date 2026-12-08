# 附录 K 零基础实操：从一个阈值程序开始

这份先修工作坊对应第 1—6 章。目标是亲手运行、修改并解释一个程序，
然后再阅读真实工程。所有数据为教学数据，不执行模型推理。

## K.1 准备目录与工具

在本书根目录打开 Bash。`pwd` 显示当前位置，`ls` 列出文件，`cd` 改变位置。
相对路径从当前目录算起；绝对路径从文件系统根开始。
执行下列命令，只读取工具信息：

```bash
pwd
ls book.toml labs/foundations
python3 --version
rustc --version
```

Python 实验需要 3.10+；Rust 需要可用的 rustc。Rust 示例只用标准库，
不需要 Cargo registry、模型或设备。工具缺失时记录“未运行”，继续阅读代码，
不能把阅读当作实操通过。学习完成标准不以固定小时数衡量。

## K.2 Python：变量、类型、列表与字典

变量是给值起名字。`0.5` 是浮点数，`"skin"` 是字符串，`True` 是布尔值。
列表按位置存储一串值，字典按键存储值。JSON 数组/对象分别对应列表/字典。

```python
scores = [0.4, 0.5, 0.8]
rule = {"threshold": 0.5}
print(scores[0])
print(rule["threshold"])
```

预期依次输出 `0.4` 和 `0.5`。列表从 0 编号；不存在的字典键会报 `KeyError`。
`dict.get` 可提供缺失默认值，但默认值应符合契约，不能把字段拼错静默掩盖。

## K.3 条件、循环与函数

`if` 决定是否执行，`for` 逐个访问列表，`def` 定义可复用的函数。
Python 缩进决定语句属于哪个代码块。

```python
def select(scores, threshold):
    kept = []
    for score in scores:
        if score > threshold:
            kept.append(score)
    return kept

print(select([0.4, 0.5, 0.8], 0.5))
```

预期 `[0.8]`。等于 0.5 被丢弃，因为比较是严格 `>`。
把它改成 `>=` 后预期 `[0.5, 0.8]`，这是行为变化，需要相应修改验收标准。
函数参数是输入，`return` 是输出。不要用修改外部全局变量表达每张图的状态。

## K.4 文件、模块与错误

完整程序在 `labs/foundations/threshold.py`：

```python
{{#include ../../labs/foundations/threshold.py}}
```

`import` 引入模块；`json.load` 把文本解析成对象；`with open` 确保文件关闭。
`argparse` 从命令行获取输入路径。`try/except` 把预期的输入错误变成清晰消息和非零退出码。
`if __name__ == "__main__"` 只在直接运行时调用入口，被测试导入时不会启动 CLI。

在本书根目录运行：

```bash
python3 labs/foundations/threshold.py labs/foundations/input.json
```

预期 `{"kept": [0.8], "count": 1}`。命令不写文件，不访问网络。
如果报文件不存在，先核对 `pwd`；如果 JSON 解析失败，检查引号和逗号，
不要在确认格式之前怀疑“算法出错”。

## K.5 把数据契约变成测试

```bash
# 本书根目录；禁用 pyc 写入，测试只处理教学数据。
cd labs/foundations
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_threshold.py
```

预期 3 个测试通过：严格边界、空输入、非法输入。
`NaN` 是非数值的浮点特殊值；不能把 `NaN` 的比较行为当作有效置信度。
JSON 标准本身不允许 NaN，解析器与消费函数仍需按边界验证。

练习：在副本中改成 `>=`，重新运行测试。边界测试应该失败，
说明它检查了真实行为；如果代码错了仍然绿，就需要改进测试。

## K.6 Rust：从相同规则理解类型与借用

```rust
{{#include ../../labs/foundations/threshold.rs}}
```

逐步读法：

1. `&[f64]` 是对浮点数组的借用，函数读取数据，不接管调用者的数组。
2. `Vec<f64>` 是函数新建并返回的可增长数组。
3. `Result<..., &str>` 让失败也成为返回值的一部分。
4. `iter` 借用遍历，`copied` 复制每个小浮点值，`filter` 筛选，`collect` 收集。
5. `match` 分别处理成功和失败。类型签名说明了函数的承诺。

本书根目录执行，唯一写入位置为新临时目录：

```bash
tmpdir=$(mktemp -d)
rustc --edition=2021 labs/foundations/threshold.rs -o "$tmpdir/threshold"
"$tmpdir/threshold"
rustc --edition=2021 --test labs/foundations/threshold.rs -o "$tmpdir/threshold-tests"
"$tmpdir/threshold-tests"
```

预期 `kept=[0.8], count=1`，测试为 `3 passed`。
如果编译报错，先读首个错误与文件位置；运行失败则区分“可执行文件不存在”和“程序返回错误”。
这一步不链接 MegFlow，不证明 `FilterBase` 或 FFI 可用。

## K.7 从规则到工程：三个不能省略的证据

数值规则正确只是第一步。真实仓还要证明：

| 问题 | 证据 |
| --- | --- |
| 参数真的是用户传入的值吗？ | schema/defaults → 布控 → AlarmRule → 实际读取键 |
| 执行的真的是这个实现吗？ | 注册名、有效依赖、生成图、镜像身份 |
| 候选到这里之前被删了吗？ | 模型后处理、过滤顺序、describe 与计数 |

完成后回到第 3—5 章阅读环境、trait、配置生成。第 11 章再把单个函数扩展成多帧流水线。

## K.8 自测与参考答案

- 为什么等于阈值不通过？因为规则显式使用严格 `>`；与 Rust/Python 的语言差异无关。
- 为什么格式正确仍可能出错？JSON 只保证文本结构，不保证 scores 是列表、值有限或字段完整。
- 为什么 Python 测试通过还要测 Rust？它们是不同实现，可能在转换、空值或比较方式上漂移。
- 为什么还需要设备测试？这里没有模型、解码、内存域、动态库、注册与真实配置链。

上述输出是预期值，实际复审运行状态见附录 I。实验源码属于教学实现，不宣称来自 MegFlow 源码。
