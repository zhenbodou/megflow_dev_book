# 第28课 故障排查带练：未知故障、最小复现与回归

本节成品：生成一份未知故障材料，提交自己的根因说明。

前置与起点：第25—27课；先独立观察，再看答案。

## 先理解这一层

排查报告依次写：症状和范围、最后正常版本、实际输入/配置/镜像、第一异常层、候选原因、能区分候选的观测、最小修复、边界回归、剩余风险。不要只写“调了阈值后有报警”。

本书提供13类随机故障的离线靶场和复合案例。它检查固定输入下是否定位教学故障，答案键是公开的，所以不是安全考试，也不能衡量真实线上经验。必须补充自己解释为什么排除其他层，以及真实代码下一跳。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 labs/diagnosis-range/range.py --help
```

按照帮助运行new→run，先不reveal。保存病例输出、画一条输入到输出的证据链；在每个边界写入“已证正常/已证异常/尚未观测”。选择一次最便宜的观测缩小范围。提交后再grade和reveal比较。

第一轮带练先用第25课color/threshold：共同症状无报警；第一步看raw_count，raw=0指向前处理/推理/输入，raw>0而detections=0指向后处理阈值/类别等。查看tensor红蓝值后，color可定位通道互换；查候选score=.95而threshold=.99则解释过滤。修复后必须恢复12/16/8/2，而非仅alarm>0。

第二轮独立练两流同frame_id、stale image、callback closed和batch mismatch；第三轮选复合病例，修一个问题后继续核对整条基线，避免第二个问题被第一个遮住。

## 故意做错一次

知道答案后只提交一个故障名，无法证明能实际定位或维护。

## 修复与验收

用可重放输入、观测、修复diff和回归证明每个结论；公开答案只用于反馈，不代替证据。


## 真实排障示范：case-01 的 ROI

```bash
python3 labs/diagnosis-range/range.py new labs/.work/diag-demo --seed 37
python3 labs/diagnosis-range/range.py run labs/.work/diag-demo/case-01/fixture.json
```

观察 `score=0.3775 > 0.3`、`attribute=0.8`，但 `inside=false`；把 `rule.roi` 从 `[40,40,90,90]` 改成 `[0.4,0.4,0.9,0.9]`，重跑得到两条 events。`grade` 显示 `case-01 behavior matches`；健康基线/负例仍 matches。完整推理见第 79 章。

## 对照真实源码与继续阅读

- [深入阅读第49章](../chapters/part8/49-evidence-driven-debugging.md)
- [深入阅读第50章](../chapters/part8/50-launcher-vs-runner.md)
- [深入阅读第51章](../chapters/part8/51-model-load-dynamic-library.md)
- [深入阅读第52章](../chapters/part8/52-config-deserialization.md)
- [深入阅读第53章](../chapters/part8/53-no-alarm-vs-failure.md)
- [深入阅读第54章](../chapters/part8/54-inference-artifact-dump.md)
- [深入阅读第79章](../chapters/part11/79-diagnostic-apprenticeship.md)
