# 第 7 章 视觉任务、跟踪、NMS 与报警语义

> **本章解决什么问题**：同一句“检测到未穿工作服”，在算法链里其实跨了五种任务：人体检测、关键点、局部裁剪、属性分类、业务报警。把它们混为一谈，就会在错误的层调阈值。本章建立“模型输出 → 业务报警”的语义分层。

> **前置知识**：第 6 章。  
> **完成后你能**：区分检测、分类、关键点、跟踪、NMS、PF 与报警规则，并指出一张卡片实际用了哪几层。

## 7.1 五类视觉任务

### 检测（detection）

输出一组框，每个框有类别、分数、坐标：

```text
body    0.92  [x1,y1,x2,y2]
vehicle 0.88  [x1,y1,x2,y2]
fire    0.81  [x1,y1,x2,y2]
```

BW10 人体检测模型 `hvc_det` 的类别是 `body`、`cycle`、`vehicle`；火焰模型输出 `fire`。检测是“在哪里、是什么”。

### 分类（classification）

输入通常是一个裁剪区域，输出类别概率：

```text
clean.no       0.12
clean.yes      0.88
```

皮肤模型输出 `skin.covered` / `skin.uncovered`；车辆清洗模型输出 `clean.no` / `clean.yes`。分类是“这个区域属于哪类”。

### 关键点（keypoint）

输出人体关节坐标与置信度。BW10 骨骼模型输出 30 个点（`l_elbow`、`r_wrist`、`l_knee` 等），用于裁剪四肢局部：

```text
l_elbow (x,y,score)
l_wrist (x,y,score)
...
```

关键点不是“框”，不能直接当检测结果用。

### 跟踪（tracking）

给跨帧目标分配 `track_id`，维护状态：

```text
New → Update → Miss → Die
```

视频卡片的时长、冷却、进出线、清洗计时都依赖 `track_id`。图片没有跟踪，因此没有“持续 3 秒”这种语义。

### 分割（segmentation）

输出像素级掩码或语义图。MC40 的裸土未苫盖使用分割后处理；BW10 没有该卡。分割结果通常转换成区域/框后再进入报警链。

## 7.2 NMS：去掉重复框

检测模型会在同一目标周围产生多个框。NMS（Non-Maximum Suppression）按分数排序，保留高分框，抑制与它 IoU 过高的框。

`param.json` 里：

```json
"postprocesses": [
  {"class_name": "body", "nms_iou_threshold": {"number": 0.3}, "score_threshold": {"number": 0.3}}
]
```

- `score_threshold`：低于它的候选直接丢弃。
- `nms_iou_threshold`：两个框交并比超过它，保留分数高的。

**模型前置阈值与报警阈值是两层。** 前置阈值太低会放进大量候选，拖慢后处理；太高会漏掉正例，后面再调报警阈值也救不回来。

## 7.3 置信度的三种含义

同一个 `score` 字段，在不同层可能是：

1. **检测分数**：这个框有多像目标。
2. **分类概率**：这个裁剪属于某类的概率。
3. **PF/质量分**：人脸质量、可见度、清晰度等回归分。

报警过滤器读取的字段不同：

```rust
item.rect.score                  // 检测分数
item.classified_results["skin"]  // 分类结果
item.regressed_results["pf"]     // 回归/PF 分数
```

> **证据（源码已证实）**：`src/filters/multicrop_threshold_filter.rs` 读取 `item.metas["multi_crop_part_result"]` 中的 `classname/score`；`configs/v3.0.0/bw10/video/uncleaned_car.json` 的 `itemresult_filter` 读取 `classified_results.clean.class_name`。

**不要把检测分数、分类概率、PF 分混成一个阈值。** 第 24 章给出三层阈值的完整追踪。

## 7.4 报警语义：从“看到”到“该报”

一张卡片通常包含：

```text
事件类型 event_type：业务上是什么事（UNCOVERED_SKIN）
目标类型 target_type：报给平台的对象（PERSON / CAR / FIRE）
模型类别 category：模型输出的类（body / vehicle / fire）
属性域/类别：skin.uncovered / clean.no
阈值键：UNCOVERED_SKIN 或 UNCLEANED_CAR__CLEAN__CLEAN.NO
过滤链：大小、ROI、mask、时长、冷却、去重、关系、属性
输出类型：item（有框）或 frame（无框/缺失）
```

报警不是“模型输出了就报”。以皮肤卡为例：

```text
人体检测 body
  → 关键点
    → 按四肢裁剪 4 个局部
      → 皮肤分类 skin.uncovered
        → 取 4 个局部最高分
          → multicrop_threshold_filter 比较阈值
            → ROI / 时长 / 冷却
              → 输出 PERSON 报警
```

> **证据（源码已证实）**：`ppls/v3.0.0/building_bw10.graph.py :: build()` 组装 `Detector → DetectorTracker → KeyPointDetector → CropKeypointAttributeStd → AlertGraph`；`configs/v3.0.0/bw10/video/uncovered_skin.json` 的过滤链依次是 `rect_size → mask → multicrop_threshold → roi → window_duration → cooldown`。

## 7.5 训练、转换、推理、后处理、报警的边界

| 阶段 | 输入 | 输出 | 本仓是否有 |
| --- | --- | --- | --- |
| 训练 | 数据集、标注 | 训练权重 | 否（外部） |
| 转换 | 训练权重、目标平台 | `convert_net.mxr/.neu/.mge` | 部分产物在 `models/` |
| 推理 | 预处理 Tensor | 原始输出张量 | 是（运行时） |
| 后处理 | 原始张量 | `ItemResult`/`FrameResult` | 是（Filler） |
| 业务报警 | 帧结果 + 规则 | 报警 JSON | 是（AlarmV2） |

**训练准确率不等于转换后精度，转换后精度不等于报警通过率。** 本书只讨论后三个阶段的工程契约；训练与转换只在模型来源章节说明边界。

## 7.6 跟踪状态与业务状态的区别

`TrackState` 是跟踪器状态，不是业务状态：

- `New`：新目标。
- `Update`：已存在并更新。
- `Miss`：本帧未匹配。
- `Die`：轨迹结束。

业务状态（是否已报警、冷却到什么时候、累计清洗多久）由过滤器自己维护。不要把 `TrackState::Update` 当成“已经持续足够久”。

## 7.7 一个常见误解：零报警

“服务启动成功、推理完成、报警数为 0”是三种不同结果：

- 启动成功：进程活着。
- 推理完成：帧被处理。
- 报警为 0：算法/规则/素材的结果。

零报警可能是：

1. 正例没有出现。
2. 模型没检出。
3. 前置阈值过滤掉了。
4. 类别/属性键不匹配。
5. ROI/时长/冷却/去重过滤掉了。
6. 事件/目标类型没匹配布控规则。

逐层排查见第 53 章。

## 本章检查清单

- [ ] 能区分检测、分类、关键点、跟踪、分割。
- [ ] 能说出 NMS 的两个阈值及其作用层。
- [ ] 能区分检测分数、分类概率、PF 分。
- [ ] 能画出皮肤卡的完整语义链。
- [ ] 知道零报警不等于运行失败。

## 练习

1. **概念题**：为什么“检测到 body”不等于“未穿工作服”？
2. **源码追踪题**：在 `configs/v3.0.0/bw10/video/uncovered_skin.json` 中按顺序列出所有过滤器，并说明每个过滤器消费什么字段。
3. **实操题**：为 `uncleaned_car` 视频卡画一张从 `vehicle` 检测到 `UNCLEANED_CAR` 报警的语义图。
4. **故障诊断题**：正例视频零报警，列出至少六层可能原因，并给出每层的检查证据。

## 与下一章的关系

单个任务讲清了，下一章把它们放回整个生态：哪些仓、哪些 crate、哪些工具负责哪一层。
