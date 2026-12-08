# 附录 O 全代码学习范围与23个核心模块任务

本清单自动索引仓内代码/构建/契约候选，已知厂商载荷和缓存目录按规则排除。
未逐个确认来源的复制代码仍需归属复核；清单不是作者或读者已精读的声明。
实际文件列表和SHA256见 meta/source-study-inventory.json，任务映射见 core-maintenance-curriculum.json。

## O.1 范围统计

| 仓库 | 层级 | 索引文件数 | 读者进度 |
| --- | --- | --- | --- |
| academy_of_railway_sciences | application | 108 | 未登记 |
| aissdk | support | 34 | 未登记 |
| avrs | support | 36 | 未登记 |
| glider-service | core | 92 | 未登记 |
| megflow | core | 434 | 未登记 |
| megflow-alarm-std | application | 1507 | 未登记 |
| megflow-building-std | application | 138 | 未登记 |
| megflow-city-std | application | 882 | 未登记 |
| megflow-goods-std | application | 185 | 未登记 |
| megflow-headcount-std | application | 144 | 未登记 |
| megflow-mclz | application | 372 | 未登记 |
| megflow-minor-std | application | 23 | 未登记 |
| megflow-safety-std | application | 811 | 未登记 |
| megsdk-mpp | support | 3353 | 未登记 |
| mmcv | core | 60 | 未登记 |
| mpp-dev | support | 363 | 未登记 |
| pplcore-rs | core | 216 | 未登记 |
| pplcore-rs-std | core | 117 | 未登记 |
| pplcore-template | support | 36 | 未登记 |
| pplinf | support | 38 | 未登记 |
| pplpack | support | 63 | 未登记 |
| safety_production | application | 39 | 未登记 |

合计22个仓、9051个文件；五核心项目共919个文件。数字表示本地快照范围，不是掌握度。

## O.2 每个任务统一提交什么

先预测→定位入口/消费者→画状态/所有权→运行反例→最小补丁→正常与边界回归→证明最终消费。
参考正确方向写在各任务“不变量”中，真正答案必须用你选择的版本和输入复证。
源码完整精读范围包括未列为代表任务的其余文件：按第72章账本逐项推进，不能用23个任务替代其余源码。

## MF01 配置编译与类型系统

项目：`megflow`；已核对代表路径：`flow-rs/src/config/graphviz.rs`、`flow-rs/src/config/insert.rs`、`flow-rs/src/config/interlayer.rs`、`flow-rs/src/config/mod.rs`。完整路径共25项，见机器映射。

**训练**：对比模板渲染、include合并、翻译、优化、类型检查的输入输出；构造三个在不同阶段失败的最小图。

**正确性依据**：优化前后可观察行为不变；诊断保留原始原因。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MF02 过程宏与生成代码

项目：`megflow`；已核对代表路径：`flow-derive/src/actor.rs`、`flow-derive/src/cvt_func.rs`、`flow-derive/src/internal.rs`、`flow-derive/src/lib.rs`。完整路径共13项，见机器映射。

**训练**：分别解释Node、Actor、methods、Parser生成什么；给一个只有Node没有Actor的反例，写完整可编译节点。

**正确性依据**：宏展开与实际注册/端口/生命周期契约一致。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MF03 通道、反压与关闭

项目：`megflow`；已核对代表路径：`flow-rs/src/channel/error.rs`、`flow-rs/src/channel/inner.rs`、`flow-rs/src/channel/mod.rs`、`flow-rs/src/channel/receiver.rs`。完整路径共11项，见机器映射。

**训练**：画满队列、空队列、发送端关闭的等待图；解释cap=0的实际含义，复现一次可取消的阻塞。

**正确性依据**：不丢路由/关闭信号；不得用sleep作为结束协议。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MF04 共享节点与Envelope

项目：`megflow`；已核对代表路径：`flow-rs/src/envelope/any_envelope.rs`、`flow-rs/src/envelope/envelope.rs`、`flow-rs/src/envelope/mod.rs`、`flow-rs/src/node/shared/mod.rs`。完整路径共6项，见机器映射。

**训练**：两流同frame_id且cloned=2时按transfer_addr追一帧往返；证明Actor数与模型缓存的区别。

**正确性依据**：输出仍回到正确流，结果身份不靠到达顺序。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MF05 图、资源与动态子图

项目：`megflow`；已核对代表路径：`flow-rs/src/graph/channel.rs`、`flow-rs/src/graph/clip.rs`、`flow-rs/src/graph/context.rs`、`flow-rs/src/graph/debug.rs`。完整路径共12项，见机器映射。

**训练**：追一次创建/更新/关流的资源引用和任务；说明何时释放、谁等待谁、异常中途退出如何清理。

**正确性依据**：实例作用域和资源生命周期与需求一致。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MF06 Python与CFFI加载

项目：`megflow`；已核对代表路径：`flow-cffi/src/error.rs`、`flow-cffi/src/graph.rs`、`flow-cffi/src/lib.rs`、`flow-cffi/src/message.rs`。完整路径共21项，见机器映射。

**训练**：追模块/插件加载到注册，给出旁边checkout未被消费的反例，设计跨语言错误传播验证。

**正确性依据**：模块来源、ABI和有效registry可证明。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## RS01 动态规则与字段血缘

项目：`pplcore-rs`；已核对代表路径：`src/core/alarm.rs`、`src/nodes/alarm_v2.rs`、`src/utils/dynamic_options.rs`。完整路径共3项，见机器映射。

**训练**：任选threshold与custom字段，追schema/布控到AlarmRule及run；列默认/显式覆盖和schema_version分支。

**正确性依据**：字段键、类型、单位、默认优先级一致。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## RS02 GeneralAlarm与候选映射

项目：`pplcore-rs`；已核对代表路径：`src/general_alarm_v2/v2/alarm_info.rs`、`src/general_alarm_v2/v2/general_alarm.rs`。完整路径共2项，见机器映射。

**训练**：逐行记录一帧preprocess、event/target匹配、ROI、filter与postprocess的候选和状态变化。

**正确性依据**：候选来源和frame/item输出语义明确。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## RS03 有状态与无状态过滤器

项目：`pplcore-rs`；已核对代表路径：`src/general_alarm_v2/v2/filters/mod.rs`、`src/general_alarm_v2/v2/filters/with_status/cooldown_filter.rs`、`src/general_alarm_v2/v2/filters/with_status/mod.rs`、`src/general_alarm_v2/v2/filters/with_status/model_relation_filter.rs`。完整路径共22项，见机器映射。

**训练**：分类每个过滤器的状态键/比较式/清理点；选时长、冷却、best_attr各写边界和多流反例。

**正确性依据**：重复/乱序/多ROI/结束不泄漏状态，describe保留丢弃证据。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## RS04 旧推理与兼容边界

项目：`pplcore-rs`；已核对代表路径：`src/models/agegender.rs`、`src/models/attr.rs`、`src/models/batching.rs`、`src/models/detector.rs`。完整路径共24项，见机器映射。

**训练**：找一条旧InferenceV2路径，对照标准SyncInference；解释PF写入位置和下游属性读取为何可能不兼容。

**正确性依据**：不能把不同registry同名类型当同一实现。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## ST01 模型参数解析

项目：`pplcore-rs-std`；已核对代表路径：`src/utils/parse/mod.rs`、`src/utils/parse/model.rs`。完整路径共2项，见机器映射。

**训练**：追param到image_process/model_params；证明batch/文件/绑定关系如何展开，并让未知类型反例先失败。

**正确性依据**：原契约与生成有效参数一致，新类型不破坏旧类型。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## ST02 批处理与会话生命周期

项目：`pplcore-rs-std`；已核对代表路径：`src/models/model/batch_input.rs`、`src/models/model/data_cache.rs`、`src/models/model/inference_dump_bridge.rs`、`src/models/model/mod.rs`。完整路径共8项，见机器映射。

**训练**：按sample身份画凑批、选session、补齐/分块、借入buffer与写回；演练不足批和跨流同frame_id。

**正确性依据**：有效样本与容量分开；资源在异步最后使用之前不释放。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## ST03 Filler与具体后处理

项目：`pplcore-rs-std`；已核对代表路径：`src/models/binding.rs`、`src/models/binding_old.rs`、`src/models/classifier_with_reg.rs`、`src/models/detector/detector_with_anchor_file.rs`。完整路径共15项，见机器映射。

**训练**：核对注册键、分数域、类别映射、anchor和NMS；实现一个独立opt-in变化并逐项对比数值。

**正确性依据**：输出语义与身份不变，旧model_type仍可解析。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## ST04 ImageOp、资源与内存域

项目：`pplcore-rs-std`；已核对代表路径：`src/core/algo_base_ext.rs`、`src/core/matrix.rs`、`src/core/mod.rs`、`src/core/mpp_ext.rs`。完整路径共15项，见机器映射。

**训练**：追裁剪/缩放/颜色/归一化到MPP，画stride和坐标投影；构造错色与框偏移的可区分反例。

**正确性依据**：内存域、dtype/layout、可见尺寸和坐标系明确。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## ST05 可选诊断与监控成本

项目：`pplcore-rs-std`；已核对代表路径：`src/models/model/inference_dump_bridge.rs`、`src/nodes/monitor.rs`、`src/nodes/monitor_handler.rs`、`src/utils/inference_dump.rs`。完整路径共4项，见机器映射。

**训练**：证明关闭时不触发昂贵工作；定位开启后预处理与结果配对，分离Filler耗时和磁盘IO。

**正确性依据**：观测不改变推理语义；关闭路径无新增昂贵工作。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MC01 C ABI与转换

项目：`mmcv`；已核对代表路径：`mmcv-common/include/common_struct.h`、`mmcv-common/include/interface.h`、`mmcv-core/src/convert.rs`、`mmcv-core/src/lib.rs`。完整路径共11项，见机器映射。

**训练**：从C声明追Rust导出和结果，制作字段/指针/长度/释放对照，设计非法参数测试。

**正确性依据**：ABI、返回码、所有权和释放责任相符。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MC02 流与dispatcher

项目：`mmcv`；已核对代表路径：`mmcv-core/src/dispatcher.rs`、`mmcv-core/src/pipeline/mod.rs`、`mmcv-core/src/pipeline/rust.rs`、`mmcv-core/src/stream.rs`。完整路径共4项，见机器映射。

**训练**：画send/recv/try_recv、超时、flush与关流等待；定位PTS单位和fps输入约束。

**正确性依据**：不因时间/队列/生命周期引入丢帧、死锁或错误结果关联。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MC03 回调与结果释放

项目：`mmcv`；已核对代表路径：`mmcv-core/src/callback.rs`、`mmcv-core/src/cvt_func.rs`、`mmcv-sample/src/capi.rs`、`mmcv-sample/src/config.rs`。完整路径共19项，见机器映射。

**训练**：编写C调用方harness：慢回调、两流同frame_id、用户数据、flush/release；证明release语义。

**正确性依据**：回调数据有效，user_data不串，结果不重复释放。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## MC04 线程优先级与嵌入式集成

项目：`mmcv`；已核对代表路径：`Cargo.toml`、`mmcv-core/src/monitor.rs`、`mmcv-core/src/monitor_handler.rs`、`mmcv-core/src/thread_priority.rs`。完整路径共4项，见机器映射。

**训练**：解释依赖patch和优先级改变对运行影响；设计低吞吐时区分调度饥饿、模型瓶颈和监控成本的探针。

**正确性依据**：构建依赖和目标设备调度行为可证明。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## GL01 协议、错误与客户端

项目：`glider-service`；已核对代表路径：`glider-interface/src/check_alive.rs`、`glider-interface/src/config.rs`、`glider-interface/src/image_bench.rs`、`glider-interface/src/main.rs`。完整路径共10项，见机器映射。

**训练**：从proto字段到服务与客户端，提出向后兼容的扩展，测试旧请求/新请求/缺字段/错误码。

**正确性依据**：不直接手改生成代码，不破坏旧客户端语义。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## GL02 RPC与pipeline选择

项目：`glider-service`；已核对代表路径：`glider-service/src/pipeline.rs`、`glider-service/src/service.rs`。完整路径共2项，见机器映射。

**训练**：追创建流、图片请求和pipeline选择，解释lazy/eager与fallback，维护一个显式严格模式需求。

**正确性依据**：RPC成功不等于选图正确，响应身份与请求一致。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## GL03 global/图片/视频流

项目：`glider-service`；已核对代表路径：`glider-service/src/stream/dispatch.rs`、`glider-service/src/stream/global_stream.rs`、`glider-service/src/stream/image_stream.rs`、`glider-service/src/stream/map.rs`。完整路径共8项，见机器映射。

**训练**：画复用、错误重启、并发请求与取消/关流；对照MegFlow插件的监听-close-await-重建序列。

**正确性依据**：不丢完成通知，不在锁上形成等待环。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。

## GL04 监控注册、状态和HTTP

项目：`glider-service`；已核对代表路径：`glider-monitor/frontend/src/App.css`、`glider-monitor/frontend/src/App.tsx`、`glider-monitor/frontend/src/components/DynamicUI.css`、`glider-monitor/frontend/src/components/DynamicUI.tsx`。完整路径共32项，见机器映射。

**训练**：追推理写入到HTTP handler和前端筛选；证明有效crate实例一致，定位重复模型与历史图像延迟。

**正确性依据**：采集、查询与UI有同一身份/状态契约。

**过关**：提交自己解释、调用链、改前失败/改后通过证据和兼容回归；缺真实编译/消费验证时保持相应项目未验证。
