# 第 60 章 MC 平台 batch1/4/8 的原子契约

> **本章解决什么问题**：MC40 的皮肤模型目录里有 bs1/bs2/bs4/convert_net 四个文件，`param.json` 声明 batch 8，生成 TOML 的 `model_path` 是数组。删掉一个 batch 文件、只改 `param.json`、或只改图，都会留下“声明支持但文件不存在”的假契约。

> **前置知识**：第 17、20、26、57 章。  
> **完成后你能**：安全地增删 batch 变体，并验证模型/图/软链/repacker 一致。

## 60.1 本仓真实例子

`models/mc40/skin_20251024/param.json`：

```json
"files": [
  {"name": ".../skin_20251024_mc40_bs1.neu", "batch_size": 1},
  {"name": ".../skin_20251024_mc40_bs2.neu", "batch_size": 2},
  {"name": ".../skin_20251024_mc40_bs4.neu", "batch_size": 4},
  {"name": ".../convert_net.neu", "batch_size": 8}
],
"inputs": [{
  "tensor_shape": [8, 192, 128, 1],
  "batch_size": 8,
  "image_format": "NHWC"
}]
```

生成 TOML：

```toml
[nodes.params]
batch_size = 8

[[nodes.params.model_params.model_path]]
path = ".../skin_20251024_mc40_bs1.neu"
batch_size = 1

[[nodes.params.model_params.model_path]]
path = ".../skin_20251024_mc40_bs2.neu"
batch_size = 2

[[nodes.params.model_params.model_path]]
path = ".../skin_20251024_mc40_bs4.neu"
batch_size = 4

[[nodes.params.model_params.model_path]]
path = ".../convert_net.neu"
batch_size = 8
```

生成器：

```python
Attribute(..., use_multi_model_path=True, ...)
```

四个位置必须一致：

```text
文件存在
param.json files[] 声明
node batch_size（容量）
generated model_path[] 数组
```

> **证据（源码已证实）**：`models/mc40/skin_20251024/param.json`；`ppls/v3.0.0/mc40/building_video_all.toml`；`ppls/v3.0.0/building_video_all.graph.py` 的 `use_multi_model_path=True`。

## 60.2 增加 batch 变体

```text
1. 验证每个二进制/元数据/anchor/MD5
2. 在 param.json files[] 增加 {name, batch_size}
3. inputs[0].batch_size 设为最大容量（仅在模板用它作容量时）
4. 生成器/模板启用 multi-model-path（如未启用）
5. repacker 源与 lock 更新
6. 重新生成所有图变体
7. 软链/模型收集遍历所有 model_path，不只第一个
8. 打包，检查镜像/包内四个文件都在
```

## 60.3 删除 batch 变体

```text
1. 盘点哪些目录/文件仍存在
2. 只从 param.json 删除已删路径
3. 若 base 二进制是固定 batch1，恢复 inputs shape/batch_size=1
4. 删除不再需要 multi-batch 标志/类（确认无消费者）
5. 删除 repacker 源/lock 条目
6. 重新生成所有 image/video/glider TOML
7. 全仓 grep 旧目录名
```

**删了文件但留着 `batch_size=8`，等于声明了一个不存在的契约。**

## 60.4 原子性检查

```bash
# 文件
find models/mc40/<model> -name '*.neu' -o -name '*.mxr'

# param 声明
python3 - <<'PY'
import json
p=json.load(open('models/mc40/<model>/param.json'))
for f in p['files']: print(f)
print(p['inputs'][0])
PY

# 生成图
rg -n 'model_path|batch_size' ppls/v3.0.0/mc40/*.toml

# repacker
rg -n '<model>' repacker.toml repacker.lock

# 旧路径
rg -n 'bs4|bs8|<old-file>' --glob '!dist/**' --glob '!target/**'
```

## 60.5 延迟 vs 吞吐

- batch 增大提高吞吐，但单流 E2E 延迟可能上升（等批/超时）。
- 60–70ms 变 300–500ms，可能是攒批/超时/排队；先用节点计时/队列深度证明。
- `parallelism`/`cloned` 增加实例，不一定提高 NPU 利用率；可能增加内存/调度竞争。
- 多流低利用率，先查输入 FPS、skip、batch 填充率、CPU 后处理、队列。

## 60.6 监控/NPU 核心

- `device="AX650N"` 选后端，不是物理 `npu0`。
- `cloned` 是实例，不是核心绑定。
- `subgraph_npu_0` 是逻辑子图，不是物理核心 0。
- 只有 `npu-core0` 活动，可能是 MPP/AX SDK 调度，不代表仓库显式绑定。

**需要 `npu_id/core_id/affinity/VNPU` 证据，才能说“绑核”。**

## 60.7 性能验收

```text
[ ] 相同工作负载（流数/分辨率/FPS/目标密度）
[ ] 预热后
[ ] 进程重启后
[ ] 报告 E2E/节点推理/后处理/FPS/队列/NPU 利用率
[ ] 不把其他硬件数据写成本平台
```

## 本章检查清单

- [ ] 能说出 batch 契约的四个位置。
- [ ] 能安全增删变体。
- [ ] 知道删文件要改 param/图/repacker。
- [ ] 能区分延迟与吞吐。
- [ ] 不把 cloned 当核心绑定。

## 练习

1. **概念题**：为什么删了 bs4 文件但保留 `batch_size=8` 是假契约？
2. **源码追踪题**：在 MC40 生成 TOML 中找到皮肤的 `model_path` 数组。
3. **实操题**：为一个模型写 batch 变体清单（文件/param/图/repacker）。
4. **故障诊断题**：打包后运行时找不到 bs4 模型，列出四条一致性检查。

## 与下一章的关系

batch 是性能的一部分。下一章系统讲 FPS、并发、吞吐、延迟、队列与资源利用率。
