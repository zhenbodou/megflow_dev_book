# 附录 F 习题答案与评分标准

> 前 62 章有 248 道编号练习，另有 8 个综合项目及复盘题。本附录给出**关键答案与证据路径**，以及评分标准；源码追踪题请按当前版本重新核对，不要求与书中行号一致。

完整逐题答案见[附录 L](exercise-solutions.md)，包括原稿省略的源码题与实操题。

## F.0 通用答题模板

### 概念题

```text
结论（一句话）
→ 为什么（设计原因/边界）
→ 反例（如果反过来会怎样）
→ 证据（仓库/相对路径/符号或实验）
```

### 源码追踪题

```text
入口（命令/节点/配置）
→ 消费者（谁读这个字段）
→ 实现（仓库/相对路径/符号）
→ 生成物/运行时证据（生成 TOML/日志/describe）
→ 版本（锁文件/镜像日志）
```

### 实操题

```text
工作目录/前置条件
→ 命令
→ 预期输出（区分真实/示意）
→ 失败时首查层
→ 副作用/回滚
```

### 故障诊断题

```text
精确命令/环境
→ 首个因果错误（不是 broken pipe）
→ 产物链五节点
→ 实际依赖版本
→ 最小修复
→ 原命令回归
→ 业务验收
```

## F.1 评分标准

| 维度 | 0 分 | 1 分 | 2 分 |
| --- | --- | --- | --- |
| 结论 | 无依据/猜测 | 有结论但证据不足 | 结论明确、证据可复核 |
| 分层 | 混淆层 | 大致分层 | 准确指出层与消费者 |
| 源码 | 未引用 | 引用但未核对 | 仓库+相对路径+符号 |
| 验证 | 未验证 | 只静态 | 静态+运行/实验 |
| 边界 | 把模拟当真实 | 部分标注 | 明确未验证/缺口 |

满分 10 分；8 分以上表示本题回答达到要求，6—7 分需补证据，5 分以下重做。理论或模拟题得分不等于已经具备独立设备交付能力；该能力还需完成真实综合项目验收。

## F.2 第一篇

### 第 1 章

**1. 为什么已启动进程看不到新 export？**  
环境变量在进程启动时复制到 `environ`；后 export 只影响新进程。证据：`/proc/<pid>/environ`；`app/server.py` 在启动时读 `os.environ`。

**3. `readelf -d`/`ldd` 记录什么？**  
`NEEDED`/`RPATH`/`RUNPATH` 与依赖闭包；架构/ABI 用 `file`/`readelf -h`。运行中实际加载看 `/proc/<pid>/maps`。

### 第 2 章

**1. 为什么生成 TOML 更新不等于镜像更新？**  
TOML 是构建输入；镜像由 `pplpack pack` 生成，测试 YAML 还需指向新 tag。证据：`project.toml` 的 `definition/path`；`dist/.../image/` tag；`tests/pplinf.*.yaml`。

**3. 记录未提交文件。**  
`git diff --stat` + `git hash-object`；当前两个文件是 `building_bw10.graph.py` 与 `building_all.toml`。

### 第 3 章

**1. 为什么可能导入另一个目录？**  
`sys.path` 顺序、已安装包、`PYTHONPATH`、虚拟环境、容器镜像。用 `sys.executable` 与模块 `__file__` 证明。

**4. `Unknown device BW10` 四条证据。**  
解释器、模板 `__file__`、安装版本、模板中的 BW10 映射；再加 `megflow_compile` 是否同环境。

### 第 4 章

**1. `model_type` 为什么必须等于结构体名？**  
`register!` 用 `stringify!(T)` 作键；`FillerRegistry::get(model_type)` 精确查找。证据：`pplcore-std/src/models/mod.rs`、`core/registry.rs`。

**4. `process_name not found` 检查。**  
注册字符串、`mod.rs`、配置字符串、镜像版本、是否用了另一 registry。

### 第 5 章

**1. 为什么生成 TOML 不能直接解析？**  
含 `{{WORKSPACE}}`/`{{PORT}}` 等模板；需 `app/server.py` 的 `dynamic_str` 或 Jinja 渲染。

**4. `UNCOVERED_SKINN` 会在哪层暴露？**  
Schema/平台可能允许提交；生成图 `alert_kind` 与布控 `eventType` 不匹配 → AlarmV2 规则不执行 → 零报警。用 `rg` 找所有出现。

### 第 6 章

**1. shape/batch 含义。**  
`[8,3,768,1280]` 是 NCHW 容量；`batch_size=8` 是模型容量，不是每帧真实样本数。

**4. 整体偏移/斜切优先怀疑。**  
stride、layout、颜色/坐标变换；再加 anchor/offset。

### 第 7 章

**1. 检测到 body ≠ 未穿工作服。**  
body 只是人体；还需关键点、局部裁剪、皮肤分类、阈值、过滤链。

**4. 零报警六层。**  
素材/检测/属性/过滤/规则匹配/输出；每层给日志/describe/计数证据。

### 第 8 章

**1. 为什么模板源码改动可能不影响镜像？**  
镜像从已安装包/构建解析；checkout 不会自动覆盖。检查 `__file__`、版本、镜像内包。

**4. `libmpp.so not found` 先查。**  
镜像/路径/环境/架构；`MPP_LIB_PATH`、`LD_LIBRARY_PATH`、`/proc/maps`。

## F.3 第二篇

### 第 9 章

**1. 图片为什么不需要 window_duration？**  
没有跨帧时间/跟踪；单图没有“持续”语义。

**4. 视频有检测无报警五层。**  
跟踪/属性/过滤/规则匹配/输出。

### 第 10 章

**1. 模型顶层、报警子图。**  
模型重、需共享；报警/状态每流独立。

**3. 子图嵌套。**  
`Glider → building_video_all → video → AlarmV2`；`ty="video"` 复用子图。

### 第 11 章

**1. 为什么第 0 帧不启动时长？**  
属性阈值先丢弃，`window_duration_filter` 没看到候选；第 1 帧才首次记录。

**3. duration=2/cooldown=4 预测。**  
按时长从首次通过算、冷却按 `(event,track)`；用模拟器验证并记录实际帧。

### 第 12 章

**1. 为什么模拟器用列表、真实用 HashMap？**  
真实帧需要按全局 `item_id` 随机访问/修改/绑定；列表只适合顺序教学。

**4. 模拟报警、真实不报警五条。**  
规则匹配、动态布控、track、属性域、并发/过滤顺序。

## F.4 第三篇

### 第 13 章

**1. 生成 TOML 与配置 JSON 都是配置，为什么改法不同？**  
TOML 是派生生成物，改源 `graph.py`；JSON 是运行配置，可直接改但需重新打包/布控。

**4. 手改 TOML 后打包复现。**  
生成器覆盖；应改 `graph.py` 再生成。

### 第 14 章

**1. `device` 不一致。**  
`package.device` 是打包元数据；`param.json.device` 进入模型/图分支，更影响图。以生成 TOML 为准。

**4. 改 param.json 不重编图。**  
生成 TOML 仍旧 → 运行时用旧 `model_type/path`；镜像也不会变。

### 第 15 章

**1. 为什么不直接改 param.json 的 model_type？**  
要保留原始 AIS 契约；生成器覆盖；注册名必须匹配；重编图/打包才生效。

**4. 新 Detector 路径失败检查。**  
`models_path`、目录、`param.json`、`files[].name`、生成 TOML、镜像。

### 第 16 章

**1. 为什么 `ty="video"` 能当节点？**  
`ty` 先查节点 registry，再查子图 registry；`video` 是子图名。

**4. `FacePostFilter` 未注册。**  
生成 TOML 用了旧/外部 model_type；当前仓 FillerRegistry 没有；需改 param/生成器或补注册/升级镜像。

### 第 17 章

**1. 为什么 device 可以不同？**  
包元数据 vs 模型契约；图生成/MPP 消费 `param.json`，打包消费 `project.toml`。

**4. `dist/whl/*.pkg` 缺失。**  
先看 wheel/cross/GLIBC/架构；这是后果。

### 第 18 章

**1. 图片为什么移除而不是设 0？**  
没有时序语义；保留字段会误导平台/用户；Schema 应表达能力边界。

**4. 表单能提交但零报警。**  
event/target 匹配、threshold 键、category、ROI、过滤器、镜像 tag。

### 第 19 章

**1. 生成 TOML 有 model_type 仍不保证。**  
registry/镜像版本/`mod.rs`/结构体名可能不匹配。

**4. 改配置跑旧镜像。**  
配置在镜像内；旧 tag 未更新；需重新打包/更新 YAML。

## F.5 第四篇

### 第 20 章

**1. `[1,1152,1280,1]` 不是 1152 可见行。**  
`1152=768×1.5`，NV12 打包高度。

**4. 框全错六字段。**  
输入布局、anchor、offset_norm/reverse、score_norm、输出映射、类别顺序。

### 第 21 章

**1. 为什么保留 MD5 与 SHA256？**  
MD5 是仓内自校验；SHA256 是交付 provenance；两者用途不同。

**4. 结果没变五断点。**  
镜像 tag、生成图、模型路径、参数文件、测试输入/布控。

### 第 22 章

**1. 框分支无 score_norm 不能比较概率阈值。**  
阈值域不同；应使用分数分支的归一化/反 sigmoid。

**4. 框偏移 100 像素四字段。**  
anchor、offset_norm、offset_reverse、坐标投影/输入尺寸。

### 第 23 章

**1. 域键读不到会静默不报。**  
过滤器默认“无结果”分支；需日志/describe。

**4. 皮肤有输出零报警五断点。**  
`multi_crop_part_result`、阈值、ROI、时长/冷却、event/target。

### 第 24 章

**1. 为什么降报警阈值救不回前置删除？**  
候选已不在 ItemList；前置层不可逆。

**4. 0.4 分候选没进过滤器。**  
模型后处理阈值/归一化、生成图阈值、category、规则匹配。

### 第 25 章

**1. 为什么缩小解码不减少带宽？**  
码流由摄像头决定；解码缩放只影响分析链路。

**4. 输入尺寸对但拉伸。**  
`pad_mode`/KeepRatio/Distortion、宽高比、ROI 坐标。

### 第 26 章

**1. 只换 models 文件不够。**  
param/repacker/生成图/镜像/test tag 都要更新。

**4. 结果完全一致六断点。**  
tag、生成图、model_path、param、输入、缓存/旧进程。

## F.6 第五篇

### 第 27 章

**1. 为什么一份配置服务多条流？**  
配置是模板；`AlarmRule` 是每流实例（ROI/阈值/时长）。

**4. 检测/属性通过但零报警五层。**  
event^^target、ROI、过滤链、postprocess、输出。

### 第 28 章

**1. 先时长后阈值的问题。**  
不达标候选也启动计时；顺序改变语义。

**4. 如何证明 filter 未注册。**  
`rg 'register_filter_v2!'` 全仓 + 共享 crate；配置名逐字比对；运行时日志。

### 第 29 章

**1. 为什么写 item_metas？**  
后处理/describe/输出 targetScore 需要；跨过滤器传递。

**4. `process_name not found` 四条。**  
注册名、mod.rs、namespace 前缀、镜像版本。

### 第 30 章

**1. 图片保留 cooldown 的影响。**  
若请求复用同一有状态实例且键冲突，前图状态可能影响后图；独立实例不会因此互相冷却。先核对生命周期。

**4. A 流冷却挡 B 流。**  
状态键缺少 stream/roi 维度；共享实例。

### 第 31 章

**1. 为什么业务时间不能放 threshold？**  
`threshold_filter` 当分数比较；语义/类型错。

**4. 填 0.3 实际 0.5 四条。**  
键路径、大小写、事件/固定组、镜像/布控覆盖。

### 第 32 章

**1. `retain` 为什么不能表达缺失？**  
空列表时没有 item 可 retain；必须写 `alarm_flag`。

**4. 帧报警不触发五层。**  
output_type、alarm_flag、过滤器、cooldown、postprocess/Frame。

### 第 33 章

**1. 为什么不能合并 event/target/category？**  
外部契约/模型语义/过滤链各自消费；合并会破坏匹配。

**4. 改名后零报警排查。**  
alert_kind、配置、阈值键、Schema、布控、生成图。

### 第 34 章

**1. 为什么 describe 在 retain 前？**  
保留被丢弃候选的证据；retain 后只剩通过者。

**4. 开了变量无输出四条。**  
变量未进容器、进程未重启、选择器不匹配、describe 代码未编译/未实现。

## F.7 第六篇

### 第 35 章

**1. 为什么警界不能按城管读？**  
生成器是平台局部 `gen_*.py`/模板，不是单一 `*.graph.py`。

**4. 复制城管生成器失败五差异。**  
params、路径、平台、事件/目标、模型目录。

### 第 36 章

**1. 复制模型目录的 model_type 风险。**  
目标仓可能没注册该结构体；必须改/注册/升级。

**4. 绑定关系消失。**  
用了通用 Detector；缺 `bind_relations`；改用专用构建器。

### 第 37 章

**1. event/target 为什么不能合并？**  
平台规则键 `event^^target` 与模型类别分层；合并会不匹配。

**4. 新仓零报警排查。**  
包/pipeline 名、event/target、阈值键、Schema、图、布控。

### 第 38 章

**1. graph 成功不等于镜像更新。**  
只生成 TOML；需 pack/image/tag/YAML。

**4. 打包后跑旧代码五断点。**  
tag、YAML、镜像内容、生成图、缓存/进程。

### 第 39 章

**1. 为什么 `unknown input` 不是根因？**  
download_whatever 捕获异常继续尝试；真正错误在对应 client。

**4. Kaniko 失败本地/远端检查。**  
本地：命令/context/权限；远端：任务/日志/镜像/架构。

### 第 40 章

**1. 为什么 `server run failed` 不是根因？**  
服务退出后的包装错误；看 `0.server_log.log` 首错。

**4. 容器立即退出。**  
init_command/入口/架构/环境/模型/图。

### 第 41 章

**1. 单图循环为什么不能验证时序？**  
可做固定候选的计时/冷却烟测，不能覆盖真实运动、轨迹关联和完整业务时序。

**4. 皮肤触发、火焰不触发五原因。**  
素材/有人抑制/阈值/布控/过滤/模型。

### 第 42 章

**1. 为什么启动成功不能写推理通过？**  
A2≠A3；需帧/输出/退出码。

**4. 用旧结果冒充新镜像如何反驳？**  
tag、时间、日志、镜像内容、YAML。

## F.8 第七篇

### 第 43 章

**1. 为什么 `#[derive(Node)]` 不够？**  
还需 `Actor` 实现（`#[methods]`/`#[derive(Actor)]`）才能 spawn。

**4. `unexpected node type` 四级。**  
注册名、mod.rs、子图名、镜像版本。

### 第 44 章

**1. model_type 存在不等于可解析。**  
两套 registry；节点 `ty` 决定查哪个；镜像版本可能没有。

**4. `unexpected key` 检查链。**  
model_type、注册、mod.rs、crate 版本、镜像。

### 第 45 章

**1. 同名 libmpp 不代表 ABI 相同。**  
两个独立实现，头文件/符号/布局可能不同。

**4. `undefined symbol` 五级。**  
库、头文件、crate、bindgen、运行时路径。

### 第 46 章

**1. `Frame.width()` 为什么不是可见宽度？**  
源码注释为 stride；用 display_*。

**4. 嵌入式无输出六检查。**  
流创建、发送、flush、回调、释放、图/模型。

### 第 47 章

**1. 监控 HTTP 通不代表 gRPC 可用。**  
两个面/端口/进程；需 CheckAlive/实际请求。

**4. `Failed to fetch` 四层。**  
HTTP、CORS/代理、进程、网络命名空间。

### 第 48 章

**1. 为什么 `--locked` 通过不等于镜像行为？**  
镜像可能重新解析/不同 lock/不同版本。

**4. sibling 修改没进镜像六原因。**  
path/registry、lock、patch 范围、构建重解析、tag、YAML。

## F.9 第八篇

### 第 49 章

**1. 为什么 broken pipe 是后果？**  
服务已退出；先看 server log 首错。

**4. 修改后结果不变排查。**  
命令/环境→日志→产物链→依赖→tag。

### 第 50 章

**1. 为什么 broken pipe 不是网络根因？**  
对端进程退出；传输层只是现象。

**4. 容器 Pending 三条。**  
配额、镜像拉取、调度/webhook。

### 第 51 章

**1. 为什么改 param.json 可能无效？**  
registry/镜像/结构体名；不是 JSON 本身。

**4. 模型打开后 panic 五检查。**  
Filler、输出名/格式、anchor、offset、batch 切片。

### 第 52 章

**1. JSON 合法为何 missing field？**  
结构体要求字段；JSON 没有/嵌套错。

**4. `missing field model_type` 五层。**  
param、生成器、生成 TOML、结构体、镜像版本。

### 第 53 章

**1. 零报警不是运行失败。**  
A1—A3 可成功；A4 还需每张卡业务正负例符合预期。

**4. 检测/属性正常零报警。**  
过滤、event^^target、布控、postprocess、输出。

### 第 54 章

**1. 目录没出现不能证明未编译。**  
激活链/选择器/采样/转换/路径都可能失败。

**4. 有 preprocess 无 result。**  
后处理配对、batch、结果快照/写失败。

### 第 55 章

**1. 黑图不能证明输入黑。**  
同步/内存/stride/颜色可能导致 dump 黑。

**4. 框偏移三类。**  
坐标变换、ROI、stride/布局。

### 第 56 章

**1. 同帧多图原因。**  
多 track/crop/分支/实例；不是编码器重复。

**4. 列表空但推理正常。**  
共享 crate 实例、注册、过滤、采集未启动。

## F.10 第九篇

### 第 57 章

**1. 两个 device 字段为什么并存？**  
包元数据 vs 模型契约；消费者不同。

**4. `Unknown device BW10` 三条。**  
解释器/模板路径/版本；加 `megflow_compile`。

### 第 58 章

**1. 宿主 build script 污染。**  
缓存中的宿主二进制在 ARM 构建镜像里执行，glibc 不匹配。

**4. ARM RUN 失败三条。**  
builder 平台、binfmt/QEMU、基础镜像架构。

### 第 59 章

**1. 为什么 CPU image pool 不等于 CPU 解码？**  
只是额外池；解码设备由 dev_id/后端/挂载决定。

**4. BW10 黑图四检查。**  
解码设备、内存域、stride、颜色/布局。

### 第 60 章

**1. 删 bs4 留 batch=8 为何假？**  
声明容量 8，但文件缺失/图仍引用。

**4. 运行时找不到 bs4 四检查。**  
文件、param、生成图、repacker/镜像。

### 第 61 章

**1. 为什么 batch4 延迟翻倍？**  
等批/超时/排队；不是模型本身变慢。

**4. NPU 利用率低六步。**  
FPS skip、共享检测顺序、batch 填充、后处理、队列、clone。

### 第 62 章

**1. 为什么 permuted_axes 不是瓶颈？**  
只改元数据；`to_owned` 才分配/拷贝。

**4. 优化无效四检查。**  
实际 Filler、output_format、分支、D2H/其他阶段。

## F.11 综合项目

项目的评分按“需求/设计依据/改动范围/实施步骤/证据/验收/回归/复盘”八项，每项 0—1 分，满分 8；另加“未验证项如实标注”1 分。低于 6 分不得宣称交付完成。

关键判断：

- 项目二必须证明阈值到达消费者，而不是只改文件。
- 项目三必须证明四者同步（模型/param/图/镜像）。
- 项目四必须先证明通用组件不满足。
- 项目六必须逐卡、分层（A1—A4）。
- 项目七必须以首个因果错误为准，不以 broken pipe 为根因。
- 项目八必须同负载、重启、数值+性能双验收。
