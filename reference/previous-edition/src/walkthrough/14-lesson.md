# 第14课 异步、锁、取消和资源：读懂Send错误

本节成品：运行一组应成功/应失败的Rust编译实验。

前置与起点：第13课；先完成Rust基础中的Future/await。

## 先理解这一层

Future表示尚未完成的计算，await允许把执行权交还调度器。一个Future会保存跨await仍需使用的变量；如果这些变量包含不可Send的guard，Future也可能不可Send。不能只在错误行加Arc或unsafe impl Send。

锁保护共享状态，但不要持锁等待一个需要同一把锁才能完成的任务。取消也不是任意时间销毁资源就安全：模型session、buffer、回调等要遵守先停止接受、再排空或取消、再释放的协议。教学Rust运行时通过drop sender和join建立完成条件；真实异步runtime需要追任务句柄、channel close和finalize。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 -m unittest discover -s labs/framework-rust -v
cat labs/framework-rust/send_bad.rs
cat labs/framework-rust/send_good.rs
```

先读bad，标出guard跨await的词法范围，再看good如何用独立作用域让guard在await之前释放。测试中的负例编译失败属于预期；如果你把bad改到能编译，测试反而应报告期待的错误消失。

## 故意做错一次

把测试程序的输出当应用运行错误；实际上这里的验证目标是编译器拒绝不满足Send的Future。

## 修复与验收

分别记录编译退出码和测试退出码。真实修复还需测试锁外使用的数据是否快照一致，而不是只追求编译通过。

## 对照真实源码与继续阅读

- [深入阅读第4章](../chapters/part1/04-rust-foundations.md)
- [深入阅读第43章](../chapters/part7/43-megflow-runtime-deep.md)
- [深入阅读第73章](../chapters/part11/73-megflow-maintainer.md)
