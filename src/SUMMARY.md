# 从零实现 MegFlow 框架核心（新增实战篇）

- [实战篇：学习方式与环境](runtime-core/index.md)
- [01 框架分工与真实源码地图](runtime-core/01-architecture.md)
- [02 第一条流水线：队列、线程和背压](runtime-core/02-pipeline.md)
- [03 信封与消息身份](runtime-core/03-envelope.md)
- [04 异步节点、工厂和注册表](runtime-core/04-node.md)
- [05 TOML 配置与图校验](runtime-core/05-config.md)
- [06 异步运行器与第一张图](runtime-core/06-runtime.md)
- [07 分支合流与共享资源](runtime-core/07-branch-resource.md)
- [08 增量重排与缺号协议](runtime-core/08-reorder.md)
- [09 错误、取消和收尾](runtime-core/09-lifecycle.md)
- [10 自定义节点与注册宏](runtime-core/10-extension.md)
- [11 契约测试与真实源码对照](runtime-core/11-verification.md)
- [本次交付记录](runtime-core/delivery.md)

# 一条执行链，从源码走到结果

- [读前约定与同一份工程](index.md)
- [提示词：单链路教材要求](prompt.md)


# 01 从MegFlow的Actor开始，学会读第一段Rust

- [第1章 从MegFlow的Actor开始，学会读第一段Rust](chain/01.md)
- [第2章 信封与数据：一条消息为什么不只是一个Frame](chain/02.md)
- [第3章 端口与注册表：图中的类型名如何找到代码](chain/03.md)
- [第4章 derive、methods与生命周期：宏到底帮你写了什么](chain/04.md)
- [第5章 有界通道、背压与线程：让第一张图真正跑起来](chain/05.md)
- [第6章 资源、错误与结束：能跑起来之后怎样正确退出](chain/06.md)

# 07 图的第一步：模板、动态参数与解析

- [第7章 图的第一步：模板、动态参数与解析](chain/07.md)
- [第8章 图的第二步：端口连接、类型检查与实例化](chain/08.md)
- [第9章 从生成器构建真实算法图：沿building主线接模块](chain/09.md)
- [第10章 启动真实图：从server.py回到MegFlow和Glider节点](chain/10.md)

# 11 Glider入口：proto把“送帧”拆成哪些字段

- [第11章 Glider入口：proto把“送帧”拆成哪些字段](chain/11.md)
- [第12章 创建流与选图：一次请求怎样获得一条管线](chain/12.md)
- [第13章 请求与结果配对：Dispatcher为何必须先登记](chain/13.md)
- [第14章 视频送帧：编码packet、限流、无效帧和真正的入图点](chain/14.md)

# 15 解码器抽象：从AVRS接口到真实CPU解码

- [第15章 解码器抽象：从AVRS接口到真实CPU解码](chain/15.md)
- [第16章 图片解码与送入管线：实现Ingress::submit](chain/16.md)
- [第17章 入图包装：Frame、BlobProxy与ArcFrameResult怎样连接](chain/17.md)
- [第18章 像素与内存：亲手算stride、BGR、NV12和NCHW](chain/18.md)

# 19 标准推理节点的构造：配置怎样变成ImageOp和Model

- [第19章 标准推理节点的构造：配置怎样变成ImageOp和Model](chain/19.md)
- [第20章 模型前处理：逐像素实现letterbox和NCHW](chain/20.md)
- [第21章 裁剪、批次与身份：一个人为什么可能有多个模型样本](chain/21.md)
- [第22章 推理执行：Model、Session、MPP与可替换后端](chain/22.md)
- [第23章 输出Tensor到Filler：类别、分数和模型家族契约](chain/23.md)
- [第24章 检测后处理：还原坐标、阈值与NMS一行行推导](chain/24.md)

# 25 跟踪与顺序：同一个目标怎样跨帧进入规则

- [第25章 跟踪与顺序：同一个目标怎样跨帧进入规则](chain/25.md)

# 26 进入AlarmV2：规则不是模型的最后一个层

- [第26章 进入AlarmV2：规则不是模型的最后一个层](chain/26.md)
- [第27章 事件、target、ROI与配置：规则为什么可能根本没运行](chain/27.md)
- [第28章 FilterBase与过滤链：候选集合怎样逐层缩小](chain/28.md)
- [第29章 分数与ROI：用数值解释“有检测却没报警”](chain/29.md)
- [第30章 持续时间：区分连续满足与滑窗投票](chain/30.md)
- [第31章 冷却、配置revision与清理：实现完整Rules状态机](chain/31.md)

# 32 组装报警协议：ToAlgoResultV2为何在编码之前

- [第32章 组装报警协议：ToAlgoResultV2为何在编码之前](chain/32.md)
- [第33章 报警截图编码：Encode节点怎样消费结果并保活图像](chain/33.md)
- [第34章 图返回到Glider：组装响应并完成原请求](chain/34.md)
- [第35章 动态更新与关流：同一条链的生命周期收尾](chain/35.md)

# 36 接同一条图的另一种入口：MMCV与C回调

- [第36章 接同一条图的另一种入口：MMCV与C回调](chain/36.md)
- [第37章 沿刚走过的链排障：定位第一处异常边界](chain/37.md)
- [第38章 平台与交付：把这条代码链放进真正算法仓](chain/38.md)
- [第39章 多模型多卡扩展：沿现有数据契约增加能力](chain/39.md)
- [第40章 从空目录复写与五项目维护：用自己的证据完成学习](chain/40.md)

# 随用附录（不形成第二条学习路线）

- [终端、Rust语法和编译错误速查](appendix/basics.md)
- [同一份工程完整源码与测试](appendix/code.md)
- [复刻验收、改动题与答案](appendix/assessment.md)
- [验证范围与记录](appendix/verification.md)
