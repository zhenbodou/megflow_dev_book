# 第18课 pplcore-std源码带读：模型、Session、批次与Filler

本节成品：跟踪一次item如何进入batch又回到正确frame。

前置与起点：第6—8课；知道模型输入与输出的所有权。

## 先理解这一层

标准推理节点负责接收帧/目标、预处理、凑batch、借用输入、执行模型、解析输出并回填。它与业务过滤不同。ModelFile持有模型及相关字节，ModelSession与输入buffer生命周期相连，mempool减少重复分配，但仍必须证明异步任务没有引用已回收内存。

sync_inference::exec会处理跳过、空items和超时flush。批次未满时不能永久等待；每个样本都需要item/frame/env身份关联，不能仅按回包下标随意填回。实际batch文件、max batch、shape、padding策略均由Model配置决定。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 scripts/source_walk.py pplcore-rs-std
python3 -m unittest discover -s labs/performance -v
```

1. 在src/nodes/sync_inference.rs找exec，分别画skipped、无items、正常入队、timeout四条路线。
2. 在src/models/model/mod.rs找Model::new、borrow_input、exec及ModelSession，画ModelFile/Session/config/input的持有关系。
3. 读batch_input.rs和data_cache.rs，追一个crop的身份直到Filler写回；再读src/utils/parse/model.rs确定param.json哪些键转成哪些参数。
4. 读src/core/registry.rs的注册宏与src/models/mod.rs的FillerRegistry，不要把model_type等同于某个未经核对的Rust名。
5. 对照src/models/detector的一个具体Filler，列出输出tensor名/shape、类别顺序、归一化、坐标和NMS；只选择一个模型逐项证明，不泛化。

动手：把教学infer移到一个带infer方法的ColorBackend对象，传入pipeline，而不是在run里写死；先用原有10个测试证明行为不变。再加入一个返回空候选的NullBackend，证明负样本不再调用画框/截图。参考答案见本课之后的改动答案页。

## 故意做错一次

两个样本输出的框看似合理却绑定到了别的frame：优先查batch identity和crop mapping，不要调坐标参数掩盖。

## 修复与验收

固定两帧不同颜色/位置与不同stream，强制输出乱序，再按显式身份回填。原型不具备真实MPP batching，本课源码练习需要真实依赖进一步编译。


## 真实维护实验：Filler 注册与结果域

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand ./labs/pplcore-std-filler/run_lab.sh
```

起始 `1 passed, 1 failed`，完成 `2 passed`。代码在 `labs/pplcore-std-filler/{start,solution}/lab_score_filler.rs`；它真实编译 `pplcore-std`，验证 `FillerRegistry` 键、`fill_item` 与 `regressed_results` 域。另跑 `cargo test -p pplcore-std --lib --offline batching` 预期 3 passed，理解容量/有效样本。

## 对照真实源码与继续阅读

- [深入阅读第20章](../chapters/part4/20-param-json-contract.md)
- [深入阅读第22章](../chapters/part4/22-detector-postprocess-contracts.md)
- [深入阅读第23章](../chapters/part4/23-attribute-classification-keypoints.md)
- [深入阅读第44章](../chapters/part7/44-pplcore-std-rs-deep.md)
- [深入阅读第54章](../chapters/part8/54-inference-artifact-dump.md)
- [深入阅读第61章](../chapters/part9/61-performance-metrics-and-tuning.md)
- [深入阅读第75章](../chapters/part11/75-pplcore-std-maintainer.md)
