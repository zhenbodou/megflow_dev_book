# 第 54 章 推理输入输出 dump

> **本章解决什么问题**：模型“跑了但结果不对”，需要看真实输入/输出。dump 能保存预处理图、结果图、JSON，但它有编译开关、环境变量、选择器、采样和 batch 配对。任何一道门没开，目录就不会出现。

> **前置知识**：第 6、25、44 章。  
> **完成后你能**：证明 dump 是否启用、为什么没有目录、黑图/错色/重复样本如何排查。

## 54.1 dump 在哪里

两个 crate 都有：

```text
pplcore-rs  src/utils/inference_dump.rs
pplcore-std src/utils/inference_dump.rs
```

它们共享变量前缀 `PPLCORE_STD_DUMP_*`（pplcore-rs 也使用这个前缀，历史上如此）。

## 54.2 环境变量

```text
PPLCORE_STD_DUMP_MODELS       总开关/选择器
  all | pf | family | model_type | node 名

PPLCORE_STD_DUMP_DIR          输出目录（fallback ALGO_OUTPUT_PATH/inference_images）
PPLCORE_STD_DUMP_RUN_ID       运行标识
PPLCORE_STD_DUMP_MAX_SAMPLES  最大样本
PPLCORE_STD_DUMP_EVERY_N      每 N 个采样
PPLCORE_STD_DUMP_TOPK         默认 3
PPLCORE_STD_DUMP_JPEG_QUALITY 默认 90
```

另有 legacy：

```text
PPLCORE_STD_INFERENCE_DUMP_IMAGE
```

只在 `debug_mode` + `image_rs` feature 下生效。

**变量名必须逐字匹配。** 不同 crate 的 `PPLCORE_RS_*` 不通用。

> **证据（源码已证实）**：`pplcore-rs-std / src/utils/inference_dump.rs` 的 `DumpConfig::from_env`；`pplcore-rs / src/utils/inference_dump.rs` 同名前缀。

## 54.3 激活链

```text
1. 代码通过 feature 编译
2. 部署的是新 .so/镜像
3. 环境变量在模型构造前可达
4. 选择器匹配节点/model_type
5. 管线执行该节点
6. 有非空真实 batch
7. 采样/上限接受
8. 目录可写
9. 转换/编码成功
```

任何一步失败，目录可能不出现。

## 54.4 没有目录的诊断顺序

```text
没开变量/选择器不匹配
  → 没有 dumper
  → 没目录

开了但 batch 未被采样
  → 没设备拷贝
  → 没目录

设备拷贝/Tensor 校验失败
  → 样本被移除
  → 没目录

像素转换失败（在 save_preprocessed 之前）
  → 没目录

转换成功但路径不可写
  → create/encode 警告

预处理成功但后处理配对失败
  → preprocess 有，result 缺失
```

**先找 `create_dir_all` 的位置。** 如果它在转换之后，早期失败就不会建目录。

## 54.5 黑图/错色

| 现象 | 首查 |
| --- | --- |
| 黑图但推理结果变化 | 同步/内存域/stride/布局/颜色，不是模型输入黑 |
| 颜色错 | BGR/RGB、NV12/NV21、limited/full range |
| 斜切/花屏 | stride pitch、可见高度 |
| 上下颠倒 | 坐标原点/翻转 |
| 只有部分样本对 | batch 切片/偏移 |

嵌入式的 NV12/NV21：

- Y 平面、UV 平面；
- stride/alignment；
- shape 是可见高度还是 `h*1.5`；
- NV12 vs NV21；
- 色彩范围。

**不要把 NV12 当三通道 NHWC。**

## 54.6 batch 配对

一次推理的真实 batch 是原子单位：

```text
batch_index 0..real_batch_size-1
frame/item/track 与 batch_index 绑定
排除 padding
每个样本按物理 stride 取
```

常见错误：

- 用固定 batch 容量当真实数量；
- 只读 batch slot 0；
- padding 被当样本；
- 多分支/多 ROI 导致重复帧；
- 自定义预处理改变顺序但没有映射。

**问题不在编码器，可能在配对。**

## 54.7 四层验证

```text
源码：
  单元测试选择器/关闭/颜色/布局/batch/坐标

二进制：
  cargo tree -e features -i pplcore-std
  strings lib.so | rg 'DUMP_MODELS|preprocessed.jpg'

包：
  解包，确认新库/新图/新模型

运行时：
  /proc/<pid>/environ
  首个 dump 警告
  样本目录内容
```

## 54.8 关闭时零开销

禁用路径必须：

- 不重新解析环境；
- 不 clone 图像/Tensor；
- 不同步设备；
- 不分配 host 缓冲；
- 不建目录/编码/写文件；
- 不收集额外元数据。

保留一个 `Option` 分支是允许的；**不要声称“零指令”**，要证明“无分配/同步/拷贝/IO”。

## 54.9 常见错误

| 错误 | 后果 |
| --- | --- |
| 变量名写成 `PPLCORE_RS_DUMP_*` | 不生效 |
| 只改 shell，没进容器 | 不生效 |
| 选择器不匹配节点名 | 不生效 |
| 用旧镜像 | 看不到新 dump 代码 |
| 把 dump 图当模型输入 | 误判 |
| 用原图重建 crop 代替真实输入 | 证据无效 |

## 本章检查清单

- [ ] 能说出 dump 变量。
- [ ] 能按激活链排查无目录。
- [ ] 能区分黑图的同步/stride/颜色原因。
- [ ] 知道 batch 配对是原子单位。
- [ ] 知道禁用路径应无额外开销。

## 练习

1. **概念题**：为什么“目录没出现”不能证明 dump 未编译？
2. **源码追踪题**：在 `inference_dump.rs` 中找到 `from_env` 与 `create_dir_all`。
3. **实操题**：用 `strings` 检查一个库是否含 dump 字符串。
4. **故障诊断题**：dump 有 preprocess 无 result，列出三条配对检查。

## 与下一章的关系

dump 出来了，还要正确可视化和解读。下一章讲黑图、布局、量化、batch 与结果绘制。
