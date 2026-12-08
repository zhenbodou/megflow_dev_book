# 本书配套实现与真实框架切片

主线始终是one-road五crate工程。其余实验在同一步验证真实接口，不形成另一条学习路线。

| 章节 | 目录 | 作用与边界 |
| --- | --- | --- |
| 1—40 | one-road | 从空crate到实际CPU编码请求/解码/图/规则/输出 |
| 4 | megflow-node | 编译真实flow-rs，验证宏/Builder/信封 |
| 12 | glider-pipeline | 编译真实服务并接入严格选图helper，不启动gRPC |
| 23 | pplcore-std-filler | 编译真实Filler注册和结果域，不执行模型 |
| 28 | pplcore-rs-filter | 编译真实过滤器并测试排序/属性/分组 |
| 36 | c-abi | 实际Rust动态库+C调用方的教学ABI |
| 36 | mmcv-c-harness | 真实头文件+教学stub，不是生产MMCV库 |
| 39 | warehouse-slice | 实际图生成与共享stem切片，不打包/设备推理 |

真实框架实验需要rsync与私有依赖的离线缓存；脚本复制参考源码，修改只发生在临时副本。默认工作目录和target缓存放/tmp，不改参考源码。旧Python/性能/靶场等目录保留为历史配套，主目录与教学次序以src/SUMMARY.md为准。
