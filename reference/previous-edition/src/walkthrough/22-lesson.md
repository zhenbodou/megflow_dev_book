# 第22课 图生成与配置：亲手追一个参数穿过三层

本节成品：把模型、图、运行期规则的同名参数分开。

前置与起点：第16—18课。

## 先理解这一层

构建期选择平台/库/包；图期决定节点类型、连接、模型路径和资源；运行期规则决定具体阈值、ROI和时间。改错层可能看起来配置更新了，实际消费路径却不变。生成TOML是派生产物，必须修改它的源再重新生成。

当前building图从ppls/v3.0.0/building_bw10.graph.py开始；真实依赖来自Cargo.lock及最终构建，不因同级存在pplcore目录而切换。教学trace脚本只做有限静态追踪，不是图编译器。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 examples/graph_trace/trace_toml.py --help
python3 examples/model_audit/audit_model.py --help
```

按图→节点→param路径逐项记录fire模型类型、parallelism、视频tracker和alarm种类，再查configs/v3.0.0/bw10/video/fire.json；当前卡是FIRE，不带历史“有人就抑制火焰”的逻辑。

选择一个threshold key，沿schema/defaults→运行期请求→AlarmRule.extra_rule或标准阈值→实际filter读取追踪，记录每个字段名与单位。接着修改练习图的节点顺序，从double,increment改为increment,double，用第13课数值证明图配置确实影响执行。

真实图改动先复制工作区到隔离目录，确认私有Python模块、模型和库齐全，再执行project.toml中声明的compile命令；本书不凭空给一个对所有仓通用的生成命令。查看生成图diff，确保 owning source和派生产物一致。

## 故意做错一次

仅改生成TOML，下次构建又恢复旧值；或修改param.json后忘记重新生成，包里仍旧图。

## 修复与验收

找到spec里真实生成入口，把源和产物的对应关系写入笔记；通过最终包内容证明修改被带入。

## 对照真实源码与继续阅读

- [深入阅读第14章](../chapters/part3/14-three-config-planes.md)
- [深入阅读第15章](../chapters/part3/15-graph-generator-bw10.md)
- [深入阅读第16章](../chapters/part3/16-generated-toml-and-glider.md)
- [深入阅读第19章](../chapters/part3/19-config-propagation-and-regeneration.md)
- [深入阅读第48章](../chapters/part7/48-cargo-resolution-and-shipping.md)
