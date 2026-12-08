# 新书验证记录

验证日期：2026-12-08。课程在独立目录生成，未更改业务仓源码，未重新打包或运行设备推理。

## 已实际执行

- 30课新主线、80章深入阅读、15份附录，总计131个目录链接目标。
- Python完整视频链10项行为测试，以及后端、revision、batch身份、配置的4项扩展测试。
- 第4—11课实际include代码逐节执行，从Frame组装到完整视频输出。
- 7个恢复checkpoint编译，基础Frame和完整checkpoint执行。
- Rust有界图6项测试；Rust/C动态库两套实际编译和客户端验证。
- 本机HTTP真实请求：成功响应、5类输入拒绝与未知路由；临时服务测试后关闭。
- 继承实验的64项测试，另做当前模型目录静态审计；这些不代表设备/业务准确率。
- 第16—20课新增五个真实框架维护实验：MegFlow 节点/Envelope、pplcore-rs 过滤器、pplcore-std Filler、MMCV C 回调、Glider 严格选图；均起始失败、完成通过。
- 第29课新增真实算法仓切片：只加配置生成 6 个 AlarmV2 且新卡缺失；补 `AlertGraph` 后 8 个 AlarmV2，共享模型数不变。
- 35个新源码阅读锚点hash与48个深入阅读源码入口检查。
- mdBook构建与全部HTML链接、资源、片段检查，缺失数0。

统一验证入口为`python3 scripts/verify_course.py --group all`；本次 25 项检查全部通过。详细命令、退出码及输出在meta/course-validation-all.json。工具链版本在meta/toolchain-versions.json。沙箱内禁止创建socket，HTTP检查在获准的本机回环测试环境执行。

## 仍需你在真实工程中完成

真实MegFlow完整编译、私有MPP模型和平台SDK集成、Glider gRPC端到端、MMCV设备harness、算法仓打包和pplinf正反素材、跨平台性能与效果评测未由本次教材生成重新执行。课程给出入口与验收条件；不能把这些阶段写成已经完成。

本书提供学习路线、解释、参考实现与回归；候选源码清单不是逐文件讲解完成证据，学习者需要自己积累维护补丁、故障复现和目标环境测试。
