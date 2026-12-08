# 第 25 章 输入流、解码输出与模型输入尺寸

> **本章解决什么问题**：“接入 400 万像素流，是不是自动变成 1080p/720p？”答案取决于三个独立尺寸：摄像头码流、解码器输出、模型预处理输入。混为一谈，就会错误估算带宽、算力和检测效果。

> **前置知识**：第 6、20 章。  
> **完成后你能**：分别核查三种尺寸，并指出每一层由谁决定。

## 25.1 三种尺寸

```text
1. 原始码流
   摄像头编码分辨率、编码格式、帧率、GOP
        │
        ▼ 解复用 + 解码（AVRS/MAVC）
2. 解码输出
   target_size（分析画面宽高）
        │
        ▼ 预处理（CropResize 等）
3. 模型输入
   param.json 的 resolution / tensor_shape
```

例子（BW10）：

```text
码流：可能是 400W（如 2560×1440），由摄像头决定
解码：app/server.py 默认 WIDTH=1280, HEIGHT=720
人体检测：1280×768
关键点：384×384
皮肤局部：128×128
```

**“400W 资源档位”不是解码分辨率，也不是模型输入尺寸。**

## 25.2 第一层：码流

由摄像头/平台决定：

- 编码：H.264/H.265。
- 分辨率：如 1920×1080、2560×1440。
- 帧率：25/30 fps。
- 码率/GOP。

算法仓通常不改变码流。缩小解码输出不会减少摄像头到平台的网络带宽。

## 25.3 第二层：解码输出

`app/server.py`：

```python
config = {
  "WIDTH": 1280,
  "HEIGHT": 720,
  ...
}
```

生成 TOML：

```toml
video_option = dict(dev_id=Template('GPU_ID'), width=Template('WIDTH'),
                    height=Template('HEIGHT'), ...)
```

运行时：

```text
GliderServer video_option.width/height
  → AVRS VDecOpt.target_size
    → 解码器输出 1280×720
```

要点：

- 这是**分析画面**尺寸，不是摄像头必须发送的尺寸。
- 可以改成 1920×1080，但要看后端能力与算力。
- 解码输出与模型输入之间还有一次 resize。

> **证据（源码已证实）**：`app/server.py` 的 `config`；`building_bw10.graph.py` 的 `video_option`；参考栈 `flow-plugins/src/glider/mod.rs` 把 `video_option.width/height` 传入 AVRS；`avrs` 的 `VDecOpt.target_size`。

## 25.4 第三层：模型输入

`param.json`：

```json
"preprocess": {"resolution": {"recommend": {"width": 1280, "height": 768}}}
```

生成器：

```toml
[nodes.params.image_process]
width = 1280
height = 768
op_type = "CropResize"
```

即使解码输出是 1280×720，模型输入仍是 1280×768。为什么？

- 模型训练输入是 1280×768。
- 预处理会 resize/pad 到该尺寸。
- 宽高比可能改变（`Distortion`）或保持（`KeepRatio`）。

**模型输入尺寸是模型契约的一部分，不能随意改。** 改了会改变精度与坐标映射。

## 25.5 图片与视频的尺寸

- 图片：原图尺寸 → 预处理 → 模型输入。
- 视频：码流 → 解码目标尺寸 → 预处理 → 模型输入。

图片没有“解码目标尺寸”这一层（或有 JPEG 解码尺寸）。不要把视频的 `WIDTH/HEIGHT` 套到图片。

## 25.6 `Frame` 的多个宽高

AVRS 的 `FrameI`：

```text
origin_width / origin_height    原始码流尺寸
display_width / display_height  显示尺寸
width / height                  stride（按源码注释，不是可见宽高）
```

这是最容易错的地方：`width()`/`height()` 可能是 stride，不是显示尺寸。读 dump/预处理代码时，必须确认用的是哪一组。

> **证据（源码已证实）**：`avrs / src/frame.rs :: FrameI` 的字段与注释；技能参考 `inference-artifact-dumping.md` 强调 stride 与可见高度的区别。

## 25.7 一个版本相关的解码缺陷

技能参考记录了 `megcodec` 后端的一处：

```rust
MGC_Resize { width: target_size.0, height: target_size.0 }
```

高度误用了宽度的第一个分量，忽略了 `target_size.1`。这是**特定版本/后端**的已发现缺陷，不应推广到所有平台。

教学价值：

1. 解码输出的 `target_size` 是否真正生效，要看后端实现。
2. 不能只看配置就断言“输出是 720p”。
3. 用实际 frame 的 `display_width/display_height` 与日志验证。

## 25.8 MC40 的 NV12 打包

MC40 人体检测：

```json
"inputs": [{"tensor_shape": [1, 1152, 1280, 1], "batch_size": 1, "image_format": "NHWC"}]
```

`1152 = 768 × 1.5`。这不是 1152 行可见像素，而是 NV12 的 Y+UV 打包高度。模型看到的是一块 NV12 缓冲，不是 RGB 图像。

MC40 皮肤/清洗分类：

```json
"tensor_shape": [8, 192, 128, 1]
```

`192 = 128 × 1.5`，同样是 NV12 打包。

**看到 `height × 1.5`，先检查 NV12。** 不要用 RGB 的 `H×W×3` 去算。

## 25.9 核查命令

```bash
# 1) 配置默认值
rg -n 'WIDTH|HEIGHT|width|height' app/server.py ppls/v3.0.0/building_bw10.graph.py

# 2) 生成 TOML 的实际值
rg -n 'video_option|width|height|target_size' ppls/v3.0.0/bw10/building_all.toml

# 3) 模型契约
python3 - <<'PY'
import json,glob
for p in glob.glob('models/bw10/*/param.json'):
    d=json.load(open(p))
    print(p, d['preprocess']['resolution']['recommend'], d['inputs'][0]['tensor_shape'])
PY

# 4) 运行时日志/帧尺寸（需要真实运行）
# 看 server log 的解码配置与 frame display/stride
```

## 25.10 回答“400W 是否自动变 720p”

正确回答结构：

1. 摄像头码流分辨率是多少？（平台/流配置）
2. 解码 target_size 是多少？（`app/server.py`/启动命令）
3. 各模型输入是多少？（`param.json`）
4. 实际运行日志/帧尺寸是多少？（设备验证）

**不能只说“会”或“不会”。** 三层可以独立配置，且实际后端可能覆盖。

## 本章检查清单

- [ ] 能说出三种尺寸及各自决定者。
- [ ] 知道 `WIDTH/HEIGHT` 是解码分析尺寸，不是码流尺寸。
- [ ] 能解释 1280×720 解码 → 1280×768 模型输入。
- [ ] 能识别 NV12 的 `height×1.5` 形状。
- [ ] 知道 `Frame.width()` 可能是 stride。

## 练习

1. **概念题**：为什么缩小解码输出不会减少摄像头到平台的带宽？
2. **源码追踪题**：追踪 `WIDTH/HEIGHT` 从 `app/server.py` 到生成 TOML 再到 AVRS 的路径。
3. **实操题**：列出三张 BW10 卡每一级的尺寸。
4. **故障诊断题**：模型输入尺寸正确但画面被拉伸，优先检查哪个预处理参数？

## 与下一章的关系

尺寸、阈值、后处理都讲完，下一章把它们合成一个可执行的“模型替换验证”流程。
