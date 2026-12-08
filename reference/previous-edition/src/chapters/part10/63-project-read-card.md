# 项目一 阅读并解释一张真实算法卡片

> **项目目标**：在不改任何文件的前提下，产出一份“皮肤裸露”卡片的完整档案：从平台事件到模型输出、过滤链、阈值、素材与未验证项。

## 项目需求

为 BW10 视频卡 `UNCOVERED_SKIN` 写一份可交接的卡片说明，要求：

1. 指出每个行为的源码/配置来源；
2. 画出从输入到报警的链路；
3. 列出四层阈值与键名；
4. 说明图片/视频差异；
5. 标注证据等级与未验证项。

## 设计依据

选择该卡是因为它覆盖：

- 共享人体检测；
- 跟踪；
- 关键点；
- 局部裁剪；
- 分类属性；
- 自定义过滤器；
- 自定义后处理；
- 图片/视频两套配置。

## 改动范围

**无。** 只读。

## 实施步骤

### 1. 平台契约

```bash
rg -n 'UNCOVERED_SKIN' specs/v3.0.0/bw10 configs/v3.0.0/bw10 sample/bw10 tests
```

记录：

```text
event_type: UNCOVERED_SKIN
target_type: PERSON
category: body
domain/class: skin / skin.uncovered
threshold keys: UNCOVERED_SKIN（短键）
schema: specs/.../assets/{image,video}/inputs/uncovered_skin_in.schema.json
```

### 2. 图

`ppls/v3.0.0/building_bw10.graph.py`：

```text
human = Detector(hvc_det)
person = tracked(human, body)
kps = KeyPointDetector(skeleton_skin)
person = DetectorTrackerAttribute(person, kps)
skin = Attribute(skin, CropSkeletonPartByKps)
skin = CropKeypointAttributeStd(...)
AlertGraph(uncovered_skin, skin, configs/.../uncovered_skin.json)
```

生成 TOML：

```bash
rg -n -C 6 'building_skin|building_skeleton|uncovered_skin_alert' \
  ppls/v3.0.0/bw10/building_all.toml
```

记录节点 `ty`、`cloned`、`image_process`、`model_params`、`event_config_path`。

### 3. 模型

```bash
python3 examples/model_audit/audit_model.py models/bw10/hvc_det
python3 examples/model_audit/audit_model.py models/bw10/skeleton_skin
python3 examples/model_audit/audit_model.py models/bw10/skin
```

记录：

```text
hvc_det: DetectorAnchorBase, NCHW 8×3×768×1280, body/cycle/vehicle
skeleton: KeypointsDetectorHeatmap, NCHW 32×3×384×384, 30 点
skin: Classifier, NCHW 32×3×128×128, skin.covered/uncovered
```

### 4. 过滤链

`configs/v3.0.0/bw10/video/uncovered_skin.json`：

```text
itemresult_filter(category==body)
rect_size_filter
mask_filter
multicrop_threshold_filter(attr_domain=skin, class=skin.uncovered, default_thr=0.5)
roi_filter
window_duration_filter(with_track=true)
cooldown_filter(with_track=true)
```

图片配置移除后两个。

### 5. 阈值

记录：

```text
skin param postprocess: 0.3
skeleton param postprocess: 0.2
gen skeleton_point_thr: 0.5
multicrop default_thr: 0.5
rule.threshold.UNCOVERED_SKIN: 0.5
attr_exclude_scores: 0.9
```

### 6. 后处理

`src/postprocess/uncovered_skin_postprocess.rs`：

- 读 `multi_crop_reduced_score` 作为 `targetScore`；
- 输出 `points/trackId/targetType/custom.multi_crop_part_result`；
- 支持 V1/V2 schema。

### 7. 素材与测试

```text
sample/bw10/video/uncovered_skin.json
sample/bw10/media/coverage.json（皮肤：合成场景已有触发，代表性标注数据效果未评估）
tests/pplinf.bw10.video.yaml
```

## 证据

```text
[ ] 图生成器路径与符号
[ ] 生成 TOML 节点/字段
[ ] 三个模型 param.json 摘要
[ ] 报警配置过滤链
[ ] 四层阈值表
[ ] 后处理读取字段
[ ] 素材覆盖缺口
[ ] 测试 YAML tag（注意旧 tag）
```

## 验收标准

- 能不看代码复述完整链路；
- 每个结论有相对路径/符号；
- 能指出图片/视频差异；
- 能区分“源码已证实/文档记录/推断/未验证”；
- 不声称该卡已在设备上通过。

## 回归检查

本项目不改代码，无回归。但需确认：

```bash
git status --short   # 不应因本项目产生改动
```

## 复盘问题

1. 哪一层最容易把 `body` 与 `skin.uncovered` 混淆？
2. 如果皮肤不报警，你先查哪三层？
3. `multi_crop_reduced_score` 被哪些消费者读取？
4. 为什么图片卡不能复用视频的时长/冷却？
5. 当前测试 YAML 的旧 tag 会如何影响你的结论？

## 交付物

`card-dossier-uncovered-skin.md`（可放在本书 `labs/` 或团队知识库），包含上述证据与链路图。
