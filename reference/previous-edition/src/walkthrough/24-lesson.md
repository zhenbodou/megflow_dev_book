# 第24课 从源码到镜像到pplinf：交付链也是程序的一部分

本节成品：为一张卡建立可复核的包与逐卡测试证据。

前置与起点：第22—23课。

## 先理解这一层

源码目录、Cargo.lock、构建日志、镜像tag和镜像digest分别提供不同证据。修改本地源码没有被最终根依赖消费，代码就不会进包；镜像tag相同也可能重用缓存。启动成功不能证明模型类别、阈值和业务行为正确。

这本书的CPU实验产物不是可交付的算法仓包。真实pplpack与pplinf依赖模型、平台库、私有环境、runner和设备；课程保留带做步骤和已有证据，不把本机实验当设备验收。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

按当前仓Makefile→specs/v3.0.0/bw10/project.toml→repacker→生成Dockerfile逐项查看。将最终图、模型、lib路径和Rust crate来源列成清单。查看tests/pplinf.bw10.verified.yaml，分清launcher、runner、任务pipeline和算法卡。镜像必须指向实际打出来的那一份。

执行顺序由目标平台spec决定：先本地格式/契约检查，再按Makefile指定流程打包，保存镜像引用和digest；用目标镜像生成/运行pplinf任务；核对run返回码、原始检测、过滤原因、alarmEvents、输出媒体。负样本无报警应成功，正样本没有报警则必须逐层解释。

已有building证据包含纯FIRE负样本和skin合成触发，不能证明真实火焰/车辆正例精度。请阅读附录current-case-evidence的限制，用正例、负例、边界、多人/多流/遮挡/结束条件补齐逐卡验收表。

## 故意做错一次

源码已改但设备输出旧行为：先核对构建依赖、镜像digest、任务实际image和启动参数，再查算法逻辑。

## 修复与验收

保存一次可重放的命令、YAML、素材哈希、镜像标识、日志、逐卡结果与未覆盖项；不能用一个return code=0替代全部结果。

## 对照真实源码与继续阅读

- [深入阅读第17章](../chapters/part3/17-specs-repacker-and-package.md)
- [深入阅读第38章](../chapters/part6/38-packaging-chain.md)
- [深入阅读第39章](../chapters/part6/39-ais-sdk-and-provenance.md)
- [深入阅读第40章](../chapters/part6/40-pplinf-and-test-configs.md)
- [深入阅读第41章](../chapters/part6/41-test-media-and-per-card-acceptance.md)
- [深入阅读第42章](../chapters/part6/42-delivery-evidence-and-handover.md)
- [深入阅读第48章](../chapters/part7/48-cargo-resolution-and-shipping.md)
