# 项目五 复用多仓卡片组装定制仓

> **项目目标**：从城管、明厨亮灶、安监、工地四个仓复用卡片，组装一个视频-only 的 BW10 定制仓 `demo_bw10_video`，并保持每张卡的事件/目标/模型类别/阈值键契约。

## 项目需求

- 视频-only（不注册图片能力）；
- 三张卡：
  1. 无人看管火焰（来源：明厨亮灶参考仓；当前工地 FIRE 为另一业务）；
  2. 皮肤裸露（来源：工地）；
  3. 一个安监人体属性卡（来源：安监仓，具体事件以实际配置为准）；
- 包名/pipeline/cabin 命名统一；
- 复用模型与 libs，记录来源/哈希；
- 生成/打包/测试流程完整。

## 设计依据

- 城管仓提供通用目录与 BW10 libs。
- 工地仓提供皮肤链与火焰链。
- 明厨亮灶提供火焰过滤器 `[megflow-mclz]flame_wo_human_filter`。
- 安监仓提供人体属性链（需按实际 config 核对事件/类别）。
- 定制仓必须区分 package/pipeline/event/target/category/threshold。

## 改动范围

```text
新目录 demo_bw10_video/
  app/ nodes/ Cargo.toml
  ppls/v1.0.0/demo_video.graph.py
  configs/v1.0.0/bw10/video/
  specs/v1.0.0/bw10/
  models/bw10/
  libs/bw10/
  src/{filters,models,nodes,image_ops,postprocess,utils}/
  tests/ sample/
```

命名表：

```text
package: demo_bw10_video
pipeline: demo_video_all
event: <MCLZ_EVENT_FROM_CONFIG> / UNCOVERED_SKIN / <SAFETY_EVENT>
target: FIRE / PERSON / <SAFETY_TARGET>
category: fire / body / <safety_category>
threshold: EVENT__...
```

## 实施步骤

### 1. 契约清单

为每张卡记录：

```text
来源仓/路径
图 stem
模型目录/param/model_type
报警配置
事件/目标/类别/阈值键
Schema/defaults/sample
平台/模式
```

### 2. 选基座

复制城管/工地的平台无关基础设施：

```text
app/server.py
.cargo/config.toml
Cross.toml
scripts/
requirements.dev.txt
nodes/__init__.py
.gitignore
```

### 3. Rust crate

```text
Cargo.toml: demo-bw10-video
src/lib.rs::export:
  pplcore_rs::export
  pplcore_std::export
```

移植所需过滤器/Filler/节点，全部写进 `mod.rs`。

### 4. 模型/库

复制兼容模型目录，记录 SHA256；`repacker.toml` 写来源。
`libs/bw10` 从城管仓复用，保留平台/ABI。

### 5. 图

把三张卡的 stem 接到 `AlertGraph`，生成 `demo_video_all`。
注意：

- 共享检测器；
- 跟踪只在视频；
- 火焰需要 body→fire 绑定；
- 皮肤需要关键点/局部裁剪。

### 6. 配置/规格

- `configs/.../video/<event>.json`；
- `specs/.../defaults.json`；
- Schema 模板/生成脚本；
- `project.toml`/`algo.yaml`；
- `tests/pplinf.demo.yaml`。

### 7. 验证

```bash
make graph-demo
python3 scripts/check_demo.py
cargo fmt --check
cargo test --locked --lib
make pack-demo
```

### 8. 测试

60 秒联合视频 + 逐卡布控；视频-only 不生成图片任务。

## 证据

```text
[ ] 每卡来源路径/版本/哈希
[ ] 每卡完整契约表
[ ] 复用模型契约核对
[ ] 复用 libs ABI/哈希
[ ] 生成图节点/事件/alert_kind
[ ] 命名 token grep（无旧仓名）
[ ] 视频-only 未注册 image
[ ] 打包 tag
[ ] 逐卡测试/缺口
```

## 验收标准

- 三张卡都能在图里找到 `AlarmV2` 与对应 stem；
- event^^target 与布控一致；
- 模型/库来源可追溯；
- 视频-only 没有 IMAGE ability/PPLNAME_IMAGE；
- 打包成功（若执行）；
- 逐卡正例/未测如实报告。

## 回归检查

```text
[ ] 未把源仓的业务名/包名残留到新仓
[ ] 未把图片配置/能力带入
[ ] 未混用平台 libs
[ ] 未把复用模型宣称为新训练模型
[ ] 生成物与源一致
```

## 复盘问题

1. 哪张卡的契约最容易被名字误导？
2. 为什么不能直接全局替换包名？
3. 视频-only 的四个“不”是什么？
4. 复用模型时哪些字段必须逐项核对？
5. 如果安监卡的事件/类别与预期不同，如何验证？

## 交付物

- 新仓目录；
- 契约清单；
- 生成图/打包 tag；
- 逐卡测试表；
- 来源/哈希记录；
- 未验证项。
