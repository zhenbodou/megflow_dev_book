# 带做改动的参考答案

每课“修复与验收”已经给出基础错误的解释。此页回答撤去提示之后的改动题；先在练习副本实现，再对照。代码仍是教学组件，不能直接当成已集成的生产补丁。

## 第16课：新增square节点

在自己的runtime.rs中添加：

```rust
fn square(mut m: Message) -> Packet {
    m.value = m.value.checked_mul(m.value).ok_or("value overflow")?;
    Ok(m)
}
```

向registry加入`("square", square as Node)`。测试输入2，graph为square,increment，应为5；反序increment,square应为9；i64::MAX必须返回Err。保留stream/sequence断言，确认新增节点没有丢消息身份。注册和实现都完成才可能从配置调用到该节点。真实MegFlow还涉及derive、端口与导出，详见深入阅读73章。

## 第18课：可替换推理后端

下面的process建立依赖注入边界：编排只调用backend.infer，不关心底层使用颜色规则还是MPP Session。真实后端还必须管理buffer/session、batch和错误契约。本实现不模仿这些尚未实现的能力。

```python
{{#include ../../labs/extensions/extensions.py}}
```

在练习run的循环里，把`raw=infer(tensor,t,...)`替换为明确传入的backend.infer，并在创建pipeline时传入ColorBackend。保留fault注入可作为backend参数，别让NullBackend绕过结果计数或关闭逻辑。用基线和NullBackend分别验证，后者应12帧、0候选、0报警。

运行参考答案的行为验证：

```bash
python3 -m unittest discover -s labs/extensions -v
```

## 第19课：SDK拒绝重复sequence

给Session加`last_sequence: Option<u64>`，create初始化为None。send在复制前检查：

```rust
if session.last_sequence.is_some_and(|previous| sequence <= previous) {
    return -4;
}
```

只有try_send返回Ok时更新last_sequence；队列Full时输入没有被接收，调用方重试相同sequence应仍可成功。保持“已关闭优先返回-2”的顺序，不能让关闭后的重复发送误报-4。此规则是单handle会话内的协议，不以全局last_sequence隔离多流。

C harness先成功发送42，再发送42和41都应-4，flush之后任何发送应-2。不能把重复release当作错误码测试，那是本教学ABI禁止的悬空handle访问。参考变体在labs/c-abi/sdk_sequence.rs、client_sequence.c，并由verify_course的abi组实际编译运行。

## 第20课：增加revision

extensions.py的analyze_revision在复用基础analyze前验证revision，响应将合法revision原样返回。接入练习HTTP服务时把Handler调用analyze替换成analyze_revision，并确保模块路径正确。先在独立目录复制service和chain再改，避免污染原基线；服务协议变更要新增HTTP测试，而非只测Python函数。真实Glider还要考虑proto兼容和动态重建的生效边界。

## 第21课：乱序batch按身份回填

keyed_batch接受`((stream,sequence,item_id),Frame)`列表，刻意反序完成；返回字典按三元组查找。测试给a流红图、b流黑图，相同sequence和item_id不能串流。重复完整key应拒绝，而不是覆盖。这个例子验证关联原则，没有实现设备批量推理或partial batch。

## 第23课：配置参数化与事件改名

load_rule验证键集合、事件映射、有限数值、ROI范围及bool误输入。将配置绑定到调用处：postprocess使用score；Alarm构造使用duration/cooldown；update使用roi；输出使用event。读取后打印一份有效规则快照。模型class仍是red-object，修改外部事件不要求重训或改模型类别。

改名RED_OBJECT→RED_REGION时，同时更新验证白名单、默认配置、输出schema、API示例、日志与测试期望。target=object和class=red-object不随之自动更名。保存迁移前后兼容策略；若支持旧调用方，明确映射并测试，禁止静默混用。

## 第25课：增加耗时

```python
from time import perf_counter
start = perf_counter()
tensor, transform = preprocess(frame)
preprocess_ms = (perf_counter() - start) * 1000
```

按相同方式分别测infer/postprocess/alarm/encode；累计与分位数分开。不要把frame.pts作为进程耗时时钟。真实设备异步调用返回时可能尚未完成，需按设备同步语义计时；添加同步可能改变性能，也要记录。

## 第28—30课：没有唯一数值答案的工程题

未知故障参考解释由靶场reveal给出。你仍须提供证据链、补丁和回归，单个故障名不能通过人工维护验收。毕业工程与源码熟练度必须依据你自己的实际代码/设备结果判断，不能由书作者填成完成。
