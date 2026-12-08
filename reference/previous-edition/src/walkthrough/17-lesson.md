# 第17课 pplcore-rs源码带做：从规则到过滤器证据

本节成品：运行一个自定义规则的Rust测试，读真实FilterBase适配器。

前置与起点：第10课；理解retain会移除候选项。

## 先理解这一层

AlarmV2将业务规则与通用节点分开。FilterBase::run接收候选items、AlarmRule、AlarmIntermediateInfo和RelatedItems。多状态过滤器还要处理跳帧、结束track、配置变化与清理。帧级缺失报警不能依赖“至少一个检测框”来触发。

真实适配器里先对每个候选describe，再retain，才能说明为什么候选消失。仅写最终alarm条数会丢掉最有价值的排查证据。make_filter的注册名来自process_name，找不到可能直接panic，不能把业务配置拼写当编译器能发现的错误。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 scripts/source_walk.py pplcore-rs
rustc --edition=2021 --test examples/custom_filter/multicrop_consistency_logic.rs -o /tmp/my-algorithm-course/filter-tests
/tmp/my-algorithm-course/filter-tests
```

先打开examples/custom_filter/multicrop_consistency_logic.rs，选一个通过和一个拒绝案例手算；再读multicrop_consistency_filter.rs，按new→解析extra_rule→从item_metas取count/maxscore→describe→retain逐段标注。该适配器为源码审查示例，本书未将其链接进设备包，纯规则测试不能证明ABI/注册/业务集成。

然后打开真实filters/mod.rs核对签名与register_filter_v2，读general_alarm.rs中event/target匹配分支。练习仓接入时：新增过滤器模块→mod.rs导出→注册→lib.rs export→config引用process_name→schema/defaults参数→生成图→编译→正反素材验收。每一步保存产物并检查下一层是否消费。

现在把教学持续时间从0.5改成0.75，只改练习副本；预测第一次报警移到sequence=5，再运行完整视频，核对结果。随后回到TemporalRule实现revision和TTL更严格的规则。

## 故意做错一次

若event/target根本没匹配，过滤器run不会发生；这时在过滤器内部改阈值没有作用。

## 修复与验收

先查规则匹配计数，再查每个filter输入/输出和describe。读skip/reset/clear_finished_track_ids的默认行为，明确有状态组件是否实现清理。


## 真实维护实验：可复用过滤器

```bash
MEGFLOW_STAND_ROOT=<path-to>/megflow_stand ./labs/pplcore-rs-filter/run_lab.sh
```

起始 `2 passed, 3 failed`，完成 `5 passed`。代码在 `labs/pplcore-rs-filter/{start,solution}/category_quota_filter.rs`；它真实编译 `pplcore-rs`，验证每类前 N、同分按 `item_id`、`min_score`、缺失/NaN 拒绝。它不证明该过滤器已接入某张卡。

## 对照真实源码与继续阅读

- [深入阅读第27章](../chapters/part5/27-alarmv2-model.md)
- [深入阅读第29章](../chapters/part5/29-custom-filter-development.md)
- [深入阅读第31章](../chapters/part5/31-custom-params-dynamic-rules.md)
- [深入阅读第32章](../chapters/part5/32-frame-level-absence-alarm.md)
- [深入阅读第34章](../chapters/part5/34-describe-filter-evidence.md)
- [深入阅读第74章](../chapters/part11/74-pplcore-rs-maintainer.md)
