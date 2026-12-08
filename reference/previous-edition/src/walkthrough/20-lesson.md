# 第20课 Glider源码带读：proto、选图、复用、重建与监控

本节成品：把一个服务请求画成跨项目调用链。

前置与起点：第12、14、16课。

## 先理解这一层

Glider的gRPC接口与monitor HTTP是不同入口；能打开监控页不能证明gRPC管线可用，反过来也不成立。service create_stream可能立即构建，也可能登记lazy stream；image路径会用global_stream复用，不能假设每次图片请求都新建模型。

MegFlow插件build_graph会在某些未知图名情况下WARN并回退默认图。本书HTTP教学服务选择了严格拒绝，行为不同。维护时必须明确契约再改，不能用教学接口的期望裁决生产实现。动态重建涉及停止、完成通知、通道切换和序号重置，AtomicPtr操作本身不构成完整生命周期证明。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 scripts/source_walk.py glider-service
```

按顺序读glider-proto/proto/megsdk_service.proto的RPC→megsdk.proto请求字段→service.rs处理器→stream/{map,global_stream,image_stream,video_stream}.rs→MegFlow flow-plugins/src/glider/pipeline.rs的AlgoPipelineBuilder与send/recv。对照第12课，分别标出协议差异、身份差异、错误行为和资源复用。

动手更改教学服务：添加`revision`正整数请求字段，响应必须原样带回；缺失/小于1返回400。先改service测试，再改analyze，最后通过HTTP请求确认。参考答案见改动答案。真实服务如果需要同类字段，必须同步proto、生成物、服务/客户端和兼容策略，不能只改Rust handler。

监控维护继续读glider-monitor的config/register/inference_dump和frontend。最终应用中monitor必须解析到同一有效crate实例，依赖库自己声明的patch不能替代最终应用根的依赖解析。

## 故意做错一次

请求图名错了却正常返回：检查是否走了fallback默认图。看到监控数据不刷新：检查HTTP实例、有效crate来源和环境传播。

## 修复与验收

保存实际选图日志与请求字段，再对照图注册名。不要以RPC成功证明执行了期望图。


## 真实维护实验：严格 Pipeline 选择

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand ./labs/glider-pipeline/run_lab.sh
```

起始 `2 passed, 2 failed`，完成 `4 passed`。代码在 `labs/glider-pipeline/{start,solution}/pipeline_selection.rs`；它真实编译 `glider-service`，把 helper 接进 `create_stream`，默认保持旧 fallback，严格模式拒绝未知名称。它不启动 gRPC/真实流。

## 对照真实源码与继续阅读

- [深入阅读第47章](../chapters/part7/47-glider-service-and-monitor.md)
- [深入阅读第48章](../chapters/part7/48-cargo-resolution-and-shipping.md)
- [深入阅读第56章](../chapters/part8/56-glider-gallery-and-monitor-performance.md)
- [深入阅读第77章](../chapters/part11/77-glider-maintainer.md)
