# 附录 E 故障检索表

> 先按症状找到层，再进入章节。不要从“调低阈值/加 clone/删缓存”开始。

## E.1 启动/环境

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| `pplinf: command not found` | 本地环境 | 40 |
| `ModuleNotFoundError: megflow_compile` | Python 环境 | 3、40 |
| `Unknown device BW10` | 图模板版本 | 3、59 |
| `cargo: not found` | PATH | 3、38 |
| `PermissionError: socket` | 沙箱/网络 | 1、40 |

## E.2 图/配置

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| TOML 解析失败 | 模板未渲染/语法 | 5、16、52 |
| `unexpected node type` | `ty` 注册/子图 | 10、43、52 |
| `unexpected key in registry` | model_type/镜像版本 | 44、51 |
| `missing field` | JSON/反序列化 | 20、52 |
| `invalid type` | 字段类型 | 52 |
| `unknown variant` | 枚举版本 | 52 |
| `process_name not found` | 过滤器注册 | 28、29 |
| 生成图没有 `bind_relations` | 用了通用 Detector | 21、26 |
| 字段改了没生效 | 生成物/镜像/布控 | 14、19、42 |

## E.3 模型/动态库

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| `libmpp.so not found` | 镜像/加载路径 | 45、51 |
| `undefined symbol` | ABI/版本 | 45、48 |
| `GLIBC_2.25` | 构建缓存 | 58 |
| `wrong ELF class` | 架构混用 | 45、58 |
| `anchor not found` | 后处理/anchor | 22、51 |
| 模型打开后 panic | Filler/输出契约 | 22、51 |
| 检测框全错 | 布局/anchor/offset/score_norm | 22 |
| 有检测无属性 | 裁剪/domain | 23 |
| 有属性无报警 | 阈值/ROI/时长/规则 | 24、53 |

## E.4 推理/报警

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| 命令 exit 0 但零报警 | 业务/配置 | 7、53 |
| 正例零报警 | 分层排查 | 53 |
| 误报多 | 阈值/冷却/静态误检 | 24、28、30 |
| 时长不生效 | 过滤器顺序/track | 28、30 |
| 冷却不释放 | 状态键/清理 | 30 |
| 当前 FIRE 被人体抑制 | 排查是否误接明厨亮灶旧规则 | 29、53 |
| 车辆不报警 | 入口/出口/喷淋 | 23、41 |
| 绑定关系消失 | 通用 Detector | 21、26 |
| 帧级报警不触发 | alarm_flag/输出类型 | 32 |

## E.5 运行/日志

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| `server run failed` | 服务日志首个错误 | 49、50 |
| broken pipe/transport | 服务已退出 | 49、50 |
| exit 134 | panic/abort | 1、49 |
| exit 137 | OOM/被杀 | 1、50 |
| 容器 Pending | 调度/配额/镜像 | 50 |
| 服务起来后请求即崩 | 懒加载/模型 | 49、51 |
| 测试结果不变 | 旧 tag | 42、69 |

## E.6 dump/可视化

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| dump 目录没有 | 开关/选择器/采样 | 54 |
| 黑图 | 同步/内存/stride/颜色 | 54、55 |
| 错色 | BGR/RGB/NV12/NV21 | 6、55 |
| 斜切/花屏 | stride/layout | 6、55 |
| batch 重复/缺失 | 配对/padding | 54、55 |
| 有 preprocess 无 result | 后处理配对 | 54 |
| 框偏移 | 坐标变换/ROI | 55 |

## E.7 监控/画廊

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| 监控连不上 | HTTP/端口/进程 | 47、56 |
| gRPC 连不上 | 端口/网络命名空间 | 47 |
| 有目录无数据 | 注册/扫描/共享状态 | 56 |
| 重复模型行 | 实例/注册/图 | 56 |
| 同帧多图 | item/crop/batch | 56 |
| 画廊慢 | 扫描/锁/JSON/DOM | 56 |
| 清理删错 | 路径/根/样本契约 | 56 |

## E.8 平台/性能

| 症状 | 首查层 | 章节 |
| --- | --- | --- |
| ARM 镜像 RUN 失败 | binfmt/buildx | 58 |
| CLBIC 缓存错误 | target 缓存 | 58 |
| BW10 黑图 | 解码/内存/stride | 59 |
| BW10 clone 不符 | 生成器/TOML | 59 |
| MC batch 文件缺失 | param/图/repacker | 60 |
| 单流延迟高 | 批处理/排队 | 61 |
| NPU 利用率低 | 输入/批/后处理/队列 | 61 |
| 优化无效 | 实际 Filler/分支 | 62 |
