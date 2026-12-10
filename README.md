# 从MegFlow源码到算法仓输出：一条执行链逐步复写

## 新增：手把手实现 MegFlow 框架核心

从[核心实战篇](src/runtime-core/index.md)开始：11章详细讲解，8个可运行示例，同一份完整Rust参考工程。覆盖线程流水线、消息信封、异步节点、TOML建图、DAG校验、分支合流、共享资源、流式重排、错误取消和注册扩展。代码直接嵌入mdBook，含练习与答案，并标明与真实MegFlow的差异。

```bash
python3 scripts/verify_runtime_core.py
mdbook serve --hostname 127.0.0.1 --port 3000
```

配套实现位于 `labs/runtime-core`，本篇可独立学习。原有40章继续保留完整算法服务主线。


本版已按你的顺序重写为40章，只有一条主线、同一份逐章补全的Rust工程。原版资料归档在reference/previous-edition，不再拼在正文后面。

从[读前约定](src/index.md)进入[第1章MegFlow Actor](src/chain/01.md)，按[目录](src/SUMMARY.md)一路读下去：

MegFlow源码/图→Glider请求与送编码数据→AVRS解码→FrameResult入图→std前处理/batch/Model/MPP/Filler→跟踪→pplcore-rs过滤/报警→ToAlgoResultV2元数据→std Encode→Glider响应。

每章在需要时解释术语/Rust语法，给实际源码节选、逐段解释、同一工程增量、精确中间值、错误和修复；完整文件与测试在同书附录核对。

本轮逐章补齐40章的前置知识、同一数据的具体推导、关键记号解读、常见误解与带答案自检；第1章给完整首个函数及测试，第6/20/31章用实际配套crate核对消息排空、像素布局和报警时间。详见[本轮改进与验证](meta/beginner-depth-review.md)。

## 开始自己复写

```bash
python3 scripts/road.py start --dest /tmp/my-road
```

它创建五个空crate，不复制参考实现。按正文逐步填写，只编译当前已经完成的模块。`road.py source 1 --full`可定位真实文件全文；`road.py reveal --crate mini-flow --dest /tmp/my-road`为明确的参考答案恢复，会保留你的旧代码。

## 运行完整参考与验证

需要Python3.10+、Rust/Cargo、FFmpeg/FFprobe、C编译器、mdBook。参考工程只依赖标准库和相邻crate，可离线编译。

```bash
cargo test --offline --manifest-path labs/one-road/Cargo.toml
cargo run --offline --manifest-path labs/one-road/Cargo.toml -p mini-warehouse -- /tmp/one-road-output
python3 scripts/verify_course.py --group all
```

12个编码PNG请求经过真实解码再入图，预期12帧、16候选、8检测、2报警；产出results.jsonl、summary.json、alarm-4.png和alarm-8.png。源码测试、产物/URI/身份检查、错误图、C回调实验、源码hash、书构建及HTML链接检查有记录。

## 预览

```bash
cd /data/algorithm_warehouse/megflow-framework-from-scratch-book
mdbook serve --hostname 127.0.0.1 --port 3000
```

浏览器打开http://127.0.0.1:3000。完整[提示词](AUTHORING_PROMPT.md)也已改成单链路写作要求。

教学模型是颜色规则，服务为进程内类型化入口，runtime为线性图；真实项目的DAG、gRPC、设备模型与发布集成沿对应源码继续验证。不要把复写小型参考实现等同全量复刻五个生产项目；独立维护能力要用自己的改动、排障和目标环境结果证明。
