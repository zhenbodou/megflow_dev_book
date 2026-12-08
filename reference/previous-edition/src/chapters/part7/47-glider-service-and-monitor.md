# 第 47 章 Glider：gRPC、服务与监控

> **本章解决什么问题**：服务端算法仓不是自己监听 HTTP，而是通过 `GliderServer` 节点接入 gRPC 服务：建流、发帧、取结果、删流。监控/画廊又是另一套 HTTP 面。把两者混在一起，就会在错误的端口/进程里找问题。

> **前置知识**：第 43—46 章。  
> **完成后你能**：区分 gRPC 业务面、监控 HTTP 面、dump 画廊，并定位连接/流/版本问题。

## 47.1 workspace 与版本

参考快照（2026-11-18）：

```text
glider-service   1.0.48
glider-interface 1.6.11
glider-proto     1.13.1
glider-monitor   0.1.12
```

`glider-proxy` 不在 workspace 成员中（被注释）。

`[patch.megvii] glider-monitor = path` 只在当前 workspace 根生效，不会自动穿透到上层应用。

## 47.2 gRPC 服务

Proto：

```text
megvii.analyzeengine.v1.AnalyzeEngine
glider-proto/proto/megsdk_service.proto
```

RPC：

```text
CreateStream / DeleteStream / CleanStream
AnalyzeImage
SendAnalyzeStreamFrame（client stream）
GetAnalyzeStreamFrameResult（server stream）
SetStreamConfig / GetStreamConfig
ListStream
InterruptTrack
CheckAlive
Compare（NotSupport）
```

`CreateStream` 根据 `PPLNAME_VIDEO`/`PPLNAME_IMAGE` 选择 pipeline；`AnalyzeImage` 用 `GLOBAL_PIPELINE_INIT` 的全局图片流。

## 47.3 Pipeline trait

```rust
pub trait Pipeline {
    async fn send(&self, id: u64, frame: avrs::Frame,
                  header: &AnalyzeImageRequest) -> bool;
    async fn recv(&self) -> Option<(u64, AnalyzeImageResponse)>;
    fn stop(&self);
}

pub trait PipelineBuilder {
    async fn build(&mut self, req: &StreamInfo)
        -> Result<Arc<dyn Pipeline + Send + Sync>>;
}
```

算法仓不手写这些 trait；`GliderServer` 节点 + `AlgoPipelineBuilder` 负责接线。

## 47.4 环境变量

```text
PPLNAME_VIDEO       视频 pipeline 名
PPLNAME_IMAGE       图片 pipeline 名
PPLNAME_CAPTURE     抓拍 pipeline 名
GLOBAL_PIPELINE_INIT 全局图片流
MONITOR_OPEN        监控
PANIC_ON_TIMEOUT    超时 panic
GLIDER_SERVICE_CHECK_ALIVE  健康检查
```

本仓 `algo.yaml`：

```yaml
env_share:
  - name: PPLNAME_VIDEO
    value: building_video_all
  - name: PPLNAME_IMAGE
    value: building_image_all
env:
  - name: GLOBAL_PIPELINE_INIT
    value: building_image_all
```

**pipeline 名必须与图/pplinf 一致。**

## 47.5 glider-interface

CLI：

```text
glider-interface streams -c config.toml
glider-interface inference -c config.toml
glider-interface check_alive ...
glider-interface image_bench -c config.json
```

作用：客户端，通过 gRPC 驱动服务；`streams` 发视频流，`inference` 发图片。

`image_bench` 是客户端基准工具；**pplinf 没有 `image_bench` 模块**（参考源码 grep 无结果）。

## 47.6 监控

`glider-monitor`：

```text
src/lib.rs        MONITOR_OPEN 门控/create_router/RustEmbed
src/register.rs   inventory 路由/插件注册
src/inference_dump.rs  模型捕获/画廊
src/config.rs     HTTP 默认 :: :8080，APP_SERVER_SETTINGS__PORT 覆盖
```

- HTTP 默认 `::`/8080；gRPC 地址来自仓库/图，不是监控默认。
- `MONITOR_OPEN` 真值：`true/1/yes/on`，默认 false。
- 监控关闭时，dump 控制器返回 `None`，热路径只留廉价分支。

## 47.7 推理 dump 画廊

当前参考头保留：

```text
/inference-dump 页面
/api/inference-dump/{config,models,start,stop,clear,samples}
```

环境：

```text
PPLCORE_STD_DUMP_DIR
ALGO_OUTPUT_PATH
```

历史 web image-test（`/api/algorithm-test/*`）在 2026-11-18 的参考头被移除。**先检查当前代码是否有该功能，再按历史文档操作。**

## 47.8 端口/连通性排查

```text
浏览器 → 监控 HTTP（8080）
监控/CLI → 算法 gRPC（8424 等）
算法 → 解码/推理（MPP/AVRS）
```

常见：

- `Connection refused`：gRPC 未监听/端口不对/网络命名空间不同。
- `Failed to fetch`：HTTP/CORS/代理/服务崩溃。
- 有目录无数据：启动注册/扫描/共享 crate 实例。
- 解码失败：文件 magic/包类型/后端能力。

**localhost 属于发起请求的进程**，不一定是算法容器。

## 47.9 重复模型行/画廊慢

- 同一 `(source,node_name,model_type)` 可能多实例。
- 按实例 ID 控制，不按名字去重。
- 重复帧不等于重复推理；看 batch index/输入。
- 画廊慢：扫描/锁/JSON 大小/DOM；先测量再改。

详见第 54、56 章。

## 47.10 版本边界

- `glider-monitor` 0.1.12 无 `[features]`，不依赖 `glider-proto`。
- 不要添加旧 feature flag。
- 不要重建已删除的 image-test worker。
- 最终应用可能解析到不同 monitor 版本；用 `cargo tree -i glider-monitor` 确认。

## 本章检查清单

- [ ] 能说出 gRPC/监控/dump 三个面。
- [ ] 能列出关键 RPC。
- [ ] 知道 `PPLNAME_*` 与图名一致。
- [ ] 知道 `MONITOR_OPEN` 的门控。
- [ ] 知道 web image-test 已移除的版本边界。

## 练习

1. **概念题**：为什么监控 HTTP 能连上不代表 gRPC 业务可用？
2. **源码追踪题**：在 `glider-service/src/service.rs` 中找到 `CreateStream` 的 pipeline 选择。
3. **实操题**：用 `glider-interface check_alive` 检查一个服务。
4. **故障诊断题**：浏览器 `Failed to fetch`，列出 HTTP/CORS/进程/网络四层检查。

## 与下一章的关系

Glider/PPLCore/MPP 的版本都可能与源码 checkout 不同。下一章系统讲 Cargo 依赖解析与“为什么修改没有进镜像”。
