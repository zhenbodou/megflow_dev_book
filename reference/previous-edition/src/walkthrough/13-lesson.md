# 第13课 从头写最小Rust运行时：注册、图、有界通道与关闭

本节成品：编译并运行三线程消息图，验证背压和错误传播。

前置与起点：第2课；回看Rust trait/Result基础。

## 先理解这一层

先把业务计算抽象成Node函数，再用注册表将配置中的名字解析成函数。先校验整张图再起线程，可以避免配置到一半出错却留下活动任务。通道容量1限制边上待处理消息，但不能代表整个系统内存恒定：source输入Vec和output结果Vec仍占内存。

每个阶段用recv迭代取消息，发送端全部释放后，接收端排空再结束。持有一个多余sender就可能永不结束。错误作为Result消息沿下游传播；消费者继续排空，最后join所有线程，避免遇到首个错误就退出导致其他线程阻塞。

这是线性有向图原型，没有MegFlow的宏、动态端口、资源、环路、异步执行和图优化；它用最少代码揭示运行协议。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

新建runtime.rs，先实现Message/double/increment，再实现run的注册校验；接着接通source和单节点，最后加入循环和join。下面是完整参考实现，用它逐段核对。
```rust
{{#include ../../labs/runtime-rust/runtime.rs}}
```

```bash
rustc --edition=2021 labs/runtime-rust/runtime.rs -o /tmp/my-algorithm-course/runtime
/tmp/my-algorithm-course/runtime double,increment
rustc --edition=2021 --test labs/runtime-rust/runtime.rs -o /tmp/my-algorithm-course/runtime-tests
/tmp/my-algorithm-course/runtime-tests
```

输出stream=7、seq=0..3、value=1,3,5,7；6个测试验证消息身份、注册、溢出、空图输入、容量与关闭。把graph改为increment,double，预测2,4,6,8后验证。这证明图配置会改变行为。

## 故意做错一次

传double,missing应在启动worker前拒绝；i64::MAX乘2应返回overflow而不是静默溢出。

## 修复与验收

按注册名定位，再查配置来源；不要把unknown node当模型失败。真实MegFlow cap=0可能代表无界，本原型显式拒绝0，不能混淆。

## 对照真实源码与继续阅读

- [深入阅读第10章](../chapters/part2/10-megflow-graph-messages.md)
- [深入阅读第43章](../chapters/part7/43-megflow-runtime-deep.md)
- [深入阅读第73章](../chapters/part11/73-megflow-maintainer.md)
