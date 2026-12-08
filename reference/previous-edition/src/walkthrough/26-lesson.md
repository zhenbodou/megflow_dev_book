# 第26课 跨平台、MPP与AVRS：找准ABI和设备边界

本节成品：为一个目标平台建立模型/动态库/编译架构契约。

前置与起点：第15、24课。

## 先理解这一层

x86_64/ARM、CPU/GPU/NPU/DCU、解码设备和推理设备是不同维度。模型文件和libmpp.so要匹配平台与ABI；Rust binding源码存在不能证明打包的C++库由该目录构建。旧mpp-dev和新megsdk-mpp要按实际库来源区分。

stride、device copy和同步经常把内存问题伪装成模型问题。NV12有Y/UV平面和stride约束，不是RGB三个通道；编码器和模型输入也可能接受不同格式。量化模型的scale/zero point与Float32归一化同样不能混用。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

先在当前spec/repacker中找到平台libs来源，再用`file`与`readelf -h/-d`只读查看实际.so的架构和依赖；对于不可信或跨架构库，优先readelf而非执行加载。查工具链的target triple与GLIBC要求，再看模型framework/device字段。

读AVRS registry.rs的backend初始化和各backend try_load逻辑，确认AVRS_BACKEND如何起作用。读MPP Rust→C ABI→vendor的调用链；要修某平台时先确认实际生产库版本，禁止因为目录更新就替换所有仓库。

带做迁移表：把原平台和目标平台并排记录Rust target、系统ABI、模型、MPP库、解码库、mempool、像素格式、batch、图名字、包spec和测试runner。每一行标来源与待验证，任何空白都不能被“编译通过”覆盖。

## 故意做错一次

服务在加载.so之前就报Unknown device，与模型执行后结果错误的排查层次不同。

## 修复与验收

先定位设备枚举/配置来源；动态库错误继续查架构、DT_NEEDED、搜索路径、ABI。私有依赖和目标设备未运行的项保持待验证。

## 对照真实源码与继续阅读

- [深入阅读第45章](../chapters/part7/45-mpp-ffi-and-backends.md)
- [深入阅读第46章](../chapters/part7/46-mmcv-and-avrs.md)
- [深入阅读第51章](../chapters/part8/51-model-load-dynamic-library.md)
- [深入阅读第57章](../chapters/part9/57-platform-landscape.md)
- [深入阅读第58章](../chapters/part9/58-atlas-arm-cross-build.md)
- [深入阅读第59章](../chapters/part9/59-bw10-adaptation.md)
- [深入阅读第60章](../chapters/part9/60-mc-batch-lifecycle.md)
