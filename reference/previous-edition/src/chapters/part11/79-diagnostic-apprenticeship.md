# 第 79 章 未知故障训练：从观察到最小修复

> **这一章要做出的具体结果**：先完整示范一个“零报警”故障：观察 → 竞争假设 → 探针 → 证据 → 排除 → 最小修复 → 原命令回归；然后在 15 个匿名场景中独立重复。你会看到 `case-01` 从 `events=[]` 变成两条事件，并理解为什么修复点不是阈值。
>
> **前置**：第 49—56、69 章，以及 73—77 章的核心实验。
>
> **边界**：靶场是教学模拟，不是 MegFlow/MPP 真实执行；它训练假设与证据选择，不证明设备排障能力。

## 79.1 先建立“信息增益”意识

看到“零报警”，不要立刻调阈值。先列竞争解释：

```text
没有帧 / 解码失败
候选被前置阈值删除
属性域/类别不匹配
ROI/坐标不匹配
时序未到/冷却中
event^^target 不匹配
输出/回调丢失
```

第一个探针应能把候选分组，例如“同一候选在检测/AlarmV2 入口/过滤后各有多少”。直接全量 dump Tensor 成本高，未必先回答问题。

每次探针写清：

```text
预期看到什么
哪种假设因此被排除
下一步是什么
```

## 79.2 完整示范：case-01 的 ROI 坐标

### 1. 创建靶场

```bash
cd <book-root>
python3 labs/diagnosis-range/range.py new labs/.work/diag-demo --seed 37
```

输出：`Created 15 teaching cases; record hypotheses before opening the answer key.`

先不要 `reveal`。打开 `case-01/fixture.json`，记录输入：

```text
rule.roi = [40, 40, 90, 90]
samples[0].point = [0.5, 0.5]
rule.thresholds.EVENT__TARGET = 0.3
raw_score = -0.5
attributes = [0.8, 0.2]
```

### 2. 先运行，保存基线

```bash
python3 labs/diagnosis-range/range.py run labs/.work/diag-demo/case-01/fixture.json
```

**真实关键输出**：

```json
{"stage":"candidate","stream":"A","score":0.3775,"threshold":0.3,
 "attribute":0.8,"inside":false,"cooling":false,"passed":false}
...
"events": []
```

### 3. 竞争假设

| 假设 | 如果为真，应看到 |
| --- | --- |
| 分数不够 | `score < threshold` |
| 属性不够 | `attribute < 0.7` |
| ROI 不匹配 | `inside=false` |
| 冷却 | `cooling=true` |
| 规则/输出 | 候选通过但 `events` 空 |

### 4. 选择探针

基线日志已经同时打印 `score/threshold/attribute/inside/cooling/passed`。这比“先调低阈值”更有判别力：

```text
score 0.3775 >= 0.3      → 分数假设排除
attribute 0.8 >= 0.7     → 属性假设排除
inside=false             → ROI 假设保留
cooling=false            → 冷却排除
```

### 5. 根因

`rule.roi` 是 `[40,40,90,90]`，而样点 `[0.5,0.5]` 是归一化坐标；ROI 被当成像素坐标，目标永远在外面。

### 6. 最小修复

只改 ROI，不改阈值：

```bash
python3 - <<'PY'
import json
p='labs/.work/diag-demo/case-01/fixture.json'
d=json.load(open(p)); d['rule']['roi']=[0.4,0.4,0.9,0.9]
open(p,'w').write(json.dumps(d,indent=2)+'\n')
PY
python3 labs/diagnosis-range/range.py run labs/.work/diag-demo/case-01/fixture.json
```

**真实结果**：

```text
"inside": true, "passed": true
"events": [{"stream":"A",...},{"stream":"B",...}]
```

### 7. 回归与排除替代解释

```bash
python3 labs/diagnosis-range/range.py grade labs/.work/diag-demo
```

**真实结果**：

```text
case-01 behavior matches
case-11 behavior matches（健康基线）
case-12 behavior matches（正确负例）
其余 still differs
```

说明：

- `case-01` 修好了；
- 健康基线和正确负例没有被误改；
- 其他 case 本来就有别的故障，不能因为 `case-01` 通过就宣布全部完成。

### 8. 为什么不是“把阈值改到 0”

- 分数 0.3775 已经过 0.3；
- 改阈值不会让 `inside=false` 变 true；
- 会把负例/健康基线改成误报。

**修在错误层，症状可能暂时变化，但根因仍在。**

## 79.3 15 个匿名场景

```bash
python3 labs/diagnosis-range/range.py new <dir> --seed <n>
python3 labs/diagnosis-range/range.py run <dir>/case-XX/fixture.json
python3 labs/diagnosis-range/range.py grade <dir>
# 写完 RCA 后才看答案：
python3 labs/diagnosis-range/range.py reveal <dir>
```

题库包含 13 个故障（1 个复合）、1 个正确负例、1 个健康基线。覆盖：

```text
图节点类型、模型字段/注册、旧产物、logits、类别顺序、
阈值键、ROI、状态作用域、回调生命周期、batch 配对、启动开关
```

规则：

1. 先记录至少两个假设；
2. 选一个能排除假设的探针；
3. 在 fixture 副本做最小修复；
4. 重跑原命令；
5. 不删除样本/不把所有阈值改 0；
6. `grade` 只检查行为/身份，不证明补丁最小或可迁移。

## 79.4 六个真实源码迁移作业（逐步）

### 作业 1：未知节点

1. 从生成 TOML 找 `ty`；
2. 在 `flow-rs/src/config/mod.rs::translate_node` 看 `node::inputs/outputs`；
3. 在 `flow-rs/src/node/mod.rs::load_static` 看构造；
4. 检查 `node_register!`/`mod.rs`/feature/有效 crate；
5. 写一个“未知 ty”反例和一个合法节点回归。

### 作业 2：参数失效

1. 从 Schema 找字段；
2. 跟到布控 `extendParams`；
3. 跟到 `AlarmRule.threshold/extra_rule`；
4. 找实际过滤器读取键；
5. 用 describe/日志证明值；
6. 先写“键拼错”反例，再修。

### 作业 3：batch 重复

1. 给每个 slot 独特内容/身份；
2. 在预处理、推理输出、写回、dump 四处记录；
3. 判断是真实结果错还是仅 dump 错；
4. 修对应路径；
5. 保留不足批/跨流同 frame_id 回归。

### 作业 4：关流无输出

1. 在 `pipeline.recv` 与 `callback.call` 之间加计数；
2. 区分算法路径与交付路径；
3. 画 `send→queue→flush→callback→release` 等待图；
4. 修 drain/close；
5. 跑零帧/慢回调/重复 flush。

### 作业 5：监控空表

1. `cargo tree -i glider-monitor` 确认有效实例；
2. 找推理写入点与 HTTP 读取点；
3. 确认是否同一个 static/进程；
4. 需要时加显式桥接；
5. 用最终应用跑一个真实节点验证。

### 作业 6：改规则卡住

1. 观察旧输入是否 close；
2. 看结束事件是否到达；
3. 看 `build_graph` 是否进入；
4. 看重建锁是否释放；
5. 看回调是否仍持旧 pipeline；
6. 修监听/close/await/端口替换顺序。

## 79.5 怎样衡量“快”

记录四个时间点：

```text
首次正确定位到子系统
首次找到因果证据
首次最小修复
最终验证
```

另记：

```text
无依据修改次数
错误层探针数
被排除的假设
复发率
```

前几次不要强设 15 分钟结论；同类难度比较训练前后。**快来自更少无效修改和更强探针，不来自跳过验证。**

## 79.6 练习与完整答案

### 练习 1：case-02 复合故障

先运行，记录 `score/inside/passed`；再分别检查 `output.score_norm` 与 `rule.thresholds`。答案：两个独立错误，必须都修；只修一个仍不会产生正确事件。修完 `grade` 应显示 behavior matches。

### 练习 2：case-11 健康基线

不要修改。答案：没有故障时“修”会引入错误；grade 显示 matches，正确做法是记录“健康”并停止。

### 练习 3：case-12 正确负例

零报警是正确的。答案：区分“运行成功、业务正确”与“故障”；不要为了有事件而调低阈值。

## 79.7 迁移任务

1. 选一个真实故障，按 79.2 的 8 步写 RCA；
2. 至少排除两个替代解释；
3. 证明最小修复没有改无关层；
4. 用原命令回归；
5. 把新故障加入自己的回归用例。

下一章把五次核心维护、复杂仓切片和未知诊断组合成独立考核。
