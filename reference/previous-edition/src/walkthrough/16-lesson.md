# 第16课 MegFlow源码带读：把配置变成运行中的节点

本节成品：按具体符号建立Parser→Graph→Actor→Channel调用链。

前置与起点：第13课；需要本地MegFlow源码。

## 先理解这一层

原型通过HashMap注册函数，MegFlow通过节点/图注册、端口定义和derive宏构成更通用的运行时。先看配置如何被解析，再看翻译和检查，最后看节点构造与启动。不要从一个exec函数推断所有节点的生命周期。

读flow-rs/src/node/mod.rs的load_static：先找NodeSlice，再尝试GraphSlice，按cloned创建多个Actor。shared/runner.rs又会调用load_static；因此shared不能直接推出只建一个模型Session。Channel容量还需读storage.rs：当前实现cap>0为有界、0为无界，和教学实现的约定不同。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 scripts/source_walk.py megflow
```

按输出顺序逐文件打开：

1. config/parser.rs读Parser::from_str，列出静态模板和dynamic参数从哪里进入。
2. config/mod.rs搜索translate_node、translate_conn、type_infer和conn_check；记录某个错注册名是在解析、检查还是装载时被拒绝。
3. node/mod.rs跟load_static的两个注册分支，画出cloned对Actor数量的影响。
4. node/shared/runner.rs查nodes.len、transfer_addr与共享通道；画模型、Actor与资源三张独立关系图。
5. channel/storage.rs查容量；再打开Envelope定义，记录from_addr/partial_id等身份字段。

受控改动：先在自己的runtime副本新增square节点并注册，给i64溢出边界测试；再对照真实Node derive宏展开需要的构造、端口和Actor行为。真实框架新增节点前，先复制本仓已有节点的注册/导出模式到隔离练习仓，不能把教学函数直接贴入运行时。

## 故意做错一次

未知节点的诊断路线：配置ty拼写→注册导出是否链接→实际crate/版本→部署产物。源码里存在结构体不代表registry里已经可找到它。

## 修复与验收

保留一份配置、有效registry名、实际crate来源和完整错误信息；再修 owning source。高级维护题及验收见深入阅读73章。


## 真实维护实验：节点参数与 Envelope 元数据

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand ./labs/megflow-node/run_lab.sh
```

起始 `2 failed`，完成 `2 passed`。代码在 `labs/megflow-node/{start,solution}/lab_probe.rs`；它真实编译 `flow-rs`，验证 `tag` 参数、`from_addr/skipped/partial_id` 保留、空消息与关流。它不证明该节点进入算法仓镜像或共享多流路由。

## 对照真实源码与继续阅读

- [深入阅读第43章](../chapters/part7/43-megflow-runtime-deep.md)
- [深入阅读第48章](../chapters/part7/48-cargo-resolution-and-shipping.md)
- [深入阅读第73章](../chapters/part11/73-megflow-maintainer.md)
