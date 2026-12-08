# 第 6 章 图像、视频、像素格式与 Tensor

> **本章解决什么问题**：模型看到的不是“图片”，而是一块有宽度、高度、通道、stride、dtype 和布局的内存。黑图、错色、花屏、batch 错位，十有八九是这些属性中有一个对不上。本章建立从摄像头码流到模型输入的完整数据观。

> **前置知识**：第 1、5 章。  
> **完成后你能**：读懂 `Image`、`Tensor`、`NCHW/NHWC/NCM`、`stride`、`NV12`、`batch`、量化，并判断一个预处理配置是否自洽。

## 6.1 图像的三层表示

同一帧画面可能有三层：

1. **压缩码流**：H.264/H.265/JPEG 字节，体积小，不能直接喂模型。
2. **解码后的原始帧**：YUV/RGB 像素矩阵，可能在设备内存。
3. **模型输入 Tensor**：经过 resize、颜色转换、归一化、布局转换后的浮点/整型块。

三层分辨率可以不同：

```text
摄像头 400 万像素 (2560×1440)
  → 解码输出 1280×720（app/server.py 默认 WIDTH/HEIGHT）
    → 检测模型输入 1280×768（hvc_det param.json）
      → 关键点模型输入 384×384
        → 局部皮肤分类输入 128×128
```

**不要用“400W”反推模型输入尺寸，也不要用模型输入尺寸反推解码分辨率。** 见第 25 章。

## 6.2 像素格式：RGB、BGR、NV12、NV21

- **RGB/BGR**：三通道交错，每像素 3 字节；通道顺序相反会导致红蓝互换。
- **NV12**：Y 平面 + UV 交错平面（`YUV420SP`），总大小约 `w*h*3/2`。
- **NV21**：与 NV12 类似，但 V/U 顺序相反。
- **Gray**：单通道。

```text
NV12 内存布局（w=4, h=2）：
Y00 Y01 Y02 Y03
Y10 Y11 Y12 Y13
U00 V00 U01 V01
```

NV12/NV21 不能当三通道 NHWC 处理。dump 出黑图时，先查格式与 stride，而不是先怀疑模型。

> **证据（文档记录）**：技能参考 `inference-artifact-dumping.md` 明确要求校验 Y 平面、UV 平面、stride、可见高度与 `height*3/2` 的关系、NV12/NV21 顺序与色彩范围。

## 6.3 stride：一行不一定只有 width 个像素

硬件对齐会让每行有填充：

```text
逻辑宽度 width = 1280
物理 stride = 1280 或 1280+padding
```

如果按 `width * channels` 逐行读取，遇到 stride > width 就会错位，表现为斜切、花屏或颜色错乱。读 dump/预处理代码时，看到 `stride`、`pitch`、`alignment` 都要停下来确认。

## 6.4 Tensor：shape、dtype、layout

一个 Tensor 由这些属性定义：

```text
shape: [N, C, H, W]   # NCHW
dtype: UINT8 / FLOAT32
layout: NCHW / NHWC / NCM
```

- **N**：batch，一次推理的样本数。
- **C**：通道数（RGB=3，分类特征可能更多）。
- **H/W**：高/宽。
- **NCHW**：通道在前，常见于 CUDA/部分 NPU。
- **NHWC**：通道在后，常见于 TensorFlow/部分移动端。
- **NCM**：把 H×W 展平成 M，常见于嵌入式检测输出。

### 从 `param.json` 读输入契约

以 BW10 人体检测为例：

```json
"inputs": [{
  "tensor_name": "data",
  "tensor_shape": [8, 3, 768, 1280],
  "batch_size": 8,
  "image_format": "NCHW"
}]
```

含义：一次最多 8 个样本，3 通道，768×1280，NCHW，UINT8（由 `tensor_dtype` 或默认推断）。`batch_size` 是模型容量，不是“必须凑满 8 个”；运行时可能用部分 batch。

皮肤分类：

```json
"inputs": [{"tensor_shape": [32, 3, 128, 128], "batch_size": 32, "image_format": "NCHW"}]
```

关键点模型：

```json
"inputs": [{"tensor_shape": [32, 3, 384, 384], "batch_size": 32, "image_format": "NCHW"}]
```

> **证据（源码已证实）**：`megflow-building-std / models/bw10/{hvc_det,skin,skeleton_skin}/param.json`；生成 TOML 的 `[nodes.params] batch_size` 与 `model_params.axes_order` 进一步确认实际图参数。

## 6.5 batch：容量、真实 batch 与 padding

三个概念要分开：

1. **模型容量**：`batch_size=32`，模型一次能算 32 个。
2. **真实 batch**：这一帧实际有多少个目标需要分类。
3. **padding**：为了凑满固定 batch，尾部填充的无效样本。

固定 batch 的模型可能要求补零到 32；如果 dump 或后处理把 padding 当真实样本，就会看到重复/黑图。`SyncInference` 的 `Batching` 与 `TimeoutScaler` 负责攒批与超时；真实 batch 由输入 item 数决定。

> **证据（源码已证实）**：`src/nodes/crop_skeleton_attr_inference.rs` 使用 `Batching::new(batch_size)`、`TimeoutScaler`，并在 `exec()` 中按 `batch.iter()` 统计真实数量；日志会警告 `waste of inference`。

## 6.6 量化与数值域

模型可能是：

- **FP32**：浮点，数值范围通常 0—1 或归一化后的范围。
- **UINT8**：整型，需按 scale/zero-point 还原。
- **量化感知训练**：输出仍是浮点，但权重/激活被量化。

读 `param.json` 时关注：

```json
"score_norm": "SIGMOID",
"offset_norm": "RELU",
"offset_multiplier": 1.0,
"output_format": "NCHW"
```

- `score_norm`：logits 如何变概率。
- `offset_norm`：框偏移如何约束。
- `output_format`：输出张量布局。

**阈值比较必须在正确的数值域。** 如果模型输出 logits，阈值 0.3 直接比较 logit，等价概率约 0.574；这与“概率 0.3”完全不同。第 22、24 章会展开。

## 6.7 视频：帧、FPS、时间戳与关键帧

视频不是“很多图片的简单拼接”：

- **帧率 FPS**：每秒多少帧；算法可以降采样（如 `fps: 2`）。
- **PTS**：显示时间戳；时长/冷却计算依赖它。
- **关键帧**：只解关键帧可降低开销，但会丢失运动细节。
- **GOP**：关键帧间隔；影响随机访问与解码成本。
- **编码格式**：H.264/H.265；封装可能是 MP4/TS/裸流 `.264`。

图片流水线没有跟踪状态，视频流水线有 `track_id` 与 `TrackState`。同一张卡片在两种模式下可能有不同过滤链（第 30 章）。

## 6.8 一个自检清单

看到一个预处理配置，逐项问：

```text
输入图像：宽、高、stride、pixel_format
裁剪方式：CropResize / CropResizeAlign / CropSkeletonPartByKps
目标尺寸：width × height
颜色顺序：BGR / RGB
数值归一化：mean/std/scale
布局：NCHW / NHWC
dtype：UINT8 / FLOAT32
batch：容量 / 真实 / padding
输出布局：NCHW / NHWC / NCM
```

任何一项对不上，都可能表现为“模型能跑但结果不对”。

## 本章检查清单

- [ ] 能解释 RGB/BGR、NV12/NV21 的区别与常见错误。
- [ ] 能读懂 `param.json` 的 `tensor_shape`、`batch_size`、`image_format`。
- [ ] 能区分模型容量、真实 batch 与 padding。
- [ ] 知道 stride 可能导致行错位。
- [ ] 能说出 logits 与概率阈值不能混用。

## 练习

1. **概念题**：`tensor_shape=[8,3,768,1280]` 与 `batch_size=8` 分别意味着什么？
2. **源码追踪题**：在 `models/bw10/skin/param.json` 中找到输入尺寸、`output_format`、`score_norm`，并写出完整的预处理契约。
3. **实操题**：用 Python 计算一张 1280×720 NV12 帧的字节数，并解释与 RGB 的差异。
4. **故障诊断题**：模型结果整体偏移、画面斜切，优先怀疑哪三个属性？

## 与下一章的关系

知道了数据长什么样，下一章讲业务要它做什么：检测、分类、关键点、跟踪、NMS 与报警规则。
