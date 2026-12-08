# 一步一步开发算法仓与核心框架

本书在当前项目的父目录独立新建。先给可复用提示词，再按30课亲手写CPU视频链、Rust运行时和C/Rust接口，并进入MegFlow、pplcore-rs、pplcore-rs-std、MMCV、Glider的真实源码维护。原有80章与15份附录保留作为深入阅读。

从[导读](src/course-intro.md)开始，按[目录](src/SUMMARY.md)进入第1课。第4课创建自己的练习文件，第5—11课逐段添加实现；没有要求你一开始自行写整个系统。

完整提示词：[AUTHORING_PROMPT.md](AUTHORING_PROMPT.md)。用户提到pplcore-rs-td，这里按本地存在的pplcore-rs-std核实。

## 预览

```bash
cd /data/algorithm_warehouse/megflow-framework-from-scratch-book
mdbook build
mdbook serve --hostname 127.0.0.1 --port 3000
```

浏览器打开http://127.0.0.1:3000，Ctrl-C结束预览。

## 第一次运行完整实验

```bash
python3 labs/full-chain/chain.py --out /tmp/my-algorithm-course/baseline
```

预期12帧、16个候选、8个检测、2次报警。目录中有input.mkv、annotated.mkv、alarm.png、tensor.json、results.jsonl、summary.json。颜色检测器是可解释教学后端，没有神经网络权重，不证明真实业务精度。

第12课提供loopback HTTP服务，第13课提供Rust有界通道图，第15课真正编译Rust动态库与C客户端；第16—20课另有五个真实框架维护实验（起始失败、完成通过），第29课有真实算法仓编图切片。全部都有实际代码、预期和边界说明。

## 验证

需要Python3.10+、ffmpeg、ffprobe、rustc、cc、mdbook；本机实验不下载依赖。

```bash
bash scripts/build_and_check.sh
```

若要让第29课的真实算法仓切片也参与验证，先指定源码与编图 Python：

```bash
export MEGFLOW_BUILDING_ROOT=<path-to>/megflow-building-std
export MEGFLOW_STAND_ROOT=<path-to>/megflow_stand
export BOOK_PYTHON=<python-with-pplpack-pplcore_template-megflow_compile>
python3 scripts/verify_course.py --group all
```

未设置 `BOOK_PYTHON` 时，编图切片会明确跳过，不计为通过。本次 `verify_course.py --group all` 为 25 项检查全部通过，结果写入meta/course-validation-all.json。包含CPU视频行为、checkpoint恢复、后端/版本/批次身份变更答案、Rust图测试、C/Rust ABI与关闭、原有64项测试、源码路径hash、书构建、HTML链接/片段检查。没有把检查章节标题当作正确性测试；导航检查只验证文档结构。

scripts/check_book.py是原深入阅读材料的历史审查器；本书统一入口是verify_course.py。meta中旧review/expert-training报告是继承材料的历史记录，不能当本次验证结果。最新报告以course-validation-*为准。

## 学习与验证边界

30课提供连续带做和真实源码下一跳；80章深读覆盖模型、配置、运行时、交付、排障、平台和维护。源码清单覆盖候选文件，不等于每个文件已有逐行讲解，个人熟练度也不由自动测试决定。

真实模型/MPP私有依赖、MegFlow完整工作区、目标平台SDK、Glider gRPC、算法仓打包、设备pplinf与性能没有因本书实验而重新验证。已有building设备证据单列于旧附录；它不能替代正样本覆盖或新书的新设备验收。课程给出了这些阶段的文件入口、操作次序与验收条件。完成真实毕业工程之后，才能将相应模块记为已验证。

教学视频解码固定64×48 CFR4fps并把全部帧读入内存；不支持生产RTSP/VFR；关联器没有遮挡预测；教学SDK禁止并发控制、回调重入控制和重复release；HTTP示例只用于本机小输入。这些限制在对应课程中给出，不应原样用于生产。
