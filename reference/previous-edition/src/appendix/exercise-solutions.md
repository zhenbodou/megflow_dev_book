# 附录 L 248 道练习逐题参考答案

逐题对应第 1—62 章。下列命令为操作方法，不宣称本次已运行。
当前主线为纯火焰 FIRE；第 11 章模拟与明厨亮灶为跨仓对照。评分见[附录 F](exercise-answers.md)。

## 第 1 章

[返回本章练习](../chapters/part1/01-linux-foundations.md)

### 1.1 **概念题**：为什么 `export MPP_LIB_PATH=...` 对已经启动的服务无效？

环境变量在进程启动时复制到 `environ`；后 export 只影响新进程。证据：`/proc/&lt;pid&gt;/environ`；`app/server.py` 在启动时读 `os.environ`。

### 1.2 **源码追踪题**：在 `app/server.py` 中找到 `WORKSPACE`、`WIDTH`、`HEIGHT` 的来源，说明它们如何进入生成图。

在 building/app/server.py 查 config 字典：WORKSPACE 固定为当前目录，WIDTH/HEIGHT 在此版本写为 1280/720；toml.dumps(config) 形成 dynamic_str，传入 Graph。再到生成图定位同名占位符。记录版本，不把此默认值推广到所有仓。

### 1.3 **实操题**：用 `readelf -d` 和 `ldd` 检查 `libs/bw10/libmpp.so` 的依赖，记录架构与 `NEEDED`。

`NEEDED`/`RPATH`/`RUNPATH` 与依赖闭包；架构/ABI 用 `file`/`readelf -h`。运行中实际加载看 `/proc/&lt;pid&gt;/maps`。

### 1.4 **故障诊断题**：日志只有 `transport error` 和 `broken pipe`，你的下一步是什么？列出至少三条证据。

先保存原命令及真实退出码，再找最新 runner/server 完整日志的首个错误；核对镜像身份、启动命令与模型/库路径。broken pipe 仅说明管道另一端关闭，只有日志时间线能证明具体因果。

## 第 2 章

[返回本章练习](../chapters/part1/02-git-foundations.md)

### 2.1 **概念题**：为什么“生成 TOML 已更新”不能证明“镜像已更新”？

TOML 是构建输入；镜像由 `pplpack pack` 生成，测试 YAML 还需指向新 tag。证据：`project.toml` 的 `definition/path`；`dist/.../image/` tag；`tests/pplinf.*.yaml`。

### 2.2 **源码追踪题**：用 `git log --follow` 找到 `src/filters/multicrop_threshold_filter.rs` 的引入提交，阅读提交说明与差异。

在仓根执行 git log --follow -- src/filters/multicrop_threshold_filter.rs，再对候选提交执行 git show &lt;commit&gt; -- &lt;path&gt;。记录提交号、父版本和实际差异；仓历史不足则说明只能证明现有内容，不能凭文件时间推断作者。

### 2.3 **实操题**：选取当前工作区的两个未提交文件，分别记录 `git diff` 摘要与 `git hash-object`。

选取当前工作区两个确有差异的文件，保存 git diff 摘要与 git hash-object 结果，并注明未跟踪文件要单独检查。初稿两处图差异是历史状态；当前存在更多纯火焰相关变化，不应把其余改动忽略。

### 2.4 **故障诊断题**：同事说“修复没生效”，你如何用 Git 与镜像 tag 证明他跑的是旧产物？

对比测试最终有效 image（含 -a 覆盖）、构建记录提交和 git diff；有 tag 相似还不够，优先 image digest 与运行日志。未提交源码不会自动出现在提交号标签中，补源文件哈希。

## 第 3 章

[返回本章练习](../chapters/part1/03-python-foundations.md)

### 3.1 **概念题**：为什么在仓库根目录运行脚本，仍可能导入另一个目录的 `pplcore_template`？

`sys.path` 顺序、已安装包、`PYTHONPATH`、虚拟环境、容器镜像。用 `sys.executable` 与模块 `__file__` 证明。

### 3.2 **源码追踪题**：阅读 `scripts/generate_bw10_assets.py`，列出它写入的所有路径。

在 generate_bw10_assets.py 搜索 write_text、open 的写入模式、mkdir 与输出路径拼接，再沿 main 的调用收集目标。以脚本当前分支为准，区分 specs 中 defaults/schema/algo、configs 和 sample；不要为找路径直接执行会覆写的生成器。

### 3.3 **实操题**：记录当前环境的 `sys.executable`、`pplcore_template.__file__` 和 `pplcore-template` 版本。

在实际执行环境打印 sys.executable、pplcore_template.__file__，用 importlib.metadata.version('pplcore-template') 取安装分发版本。查找失败应保留错误与解释器信息，不能用旁边 checkout 的 setup.py 代替。

### 3.4 **故障诊断题**：`make graph-bw10` 报 `Unknown device BW10`，但 `python3 -c 'import pplcore_template'` 成功。给出至少四条排查证据。

解释器、模板 `__file__`、安装版本、模板中的 BW10 映射；再加 `megflow_compile` 是否同环境。

## 第 4 章

[返回本章练习](../chapters/part1/04-rust-foundations.md)

### 4.1 **概念题**：为什么 `param.json` 的 `model_type` 必须等于 Filler 的结构体名？

本参考宏使用 stringify!($elem) 注册；对 register!(MyFiller => FillerRegistry)，实际键是 MyFiller，有效 model_type 必须精确匹配。其他注册机制或带路径写法须检查实际键；图生成器可覆盖原始 param 值，最终以生成图和运行 registry 为准。

### 4.2 **源码追踪题**：阅读 `megflow-mclz / src/filters/flame_wo_human_filter.rs`，说明它如何读取 `human_category`，以及为什么它能在没有 `body` 时保留 `fire`。

flame_wo_human_filter 的 new 从 params 读 human_category，run 遍历进入该过滤阶段的候选；若找到该类别就清空，否则不清空。因此无 body 时 fire 可继续后续过滤，仍不保证最终报警。

### 4.3 **实操题**：运行 `cargo fmt --check` 与 `cargo check --locked`，记录结果与耗时。

先记录 git status，再运行 cargo fmt --check、cargo check --locked 并分别记录退出码和时间。私有依赖或设备库不可用要保留首错并标未编译，不能把格式通过替代类型检查，也不要更新 lock 规避错误。

### 4.4 **故障诊断题**：日志报 `process_name not found`，列出至少三条与注册相关的检查。

注册字符串、`mod.rs`、配置字符串、镜像版本、是否用了另一 registry。

## 第 5 章

[返回本章练习](../chapters/part1/05-data-formats-and-templates.md)

### 5.1 **概念题**：为什么不能把生成的 `building_all.toml` 直接当普通 TOML 解析？

含 `{{WORKSPACE}}`/`{{PORT}}` 等模板；需 `app/server.py` 的 `dynamic_str` 或 Jinja 渲染。

### 5.2 **源码追踪题**：找出 `app/server.py` 中所有写入 `dynamic_str` 的键，并说明它们的来源。

沿 app/server.py 的 args/env 与 config 字典逐项列出 WORKSPACE、PORT、GPUS、GPU_ID、MAX_STREAMS、MAX_QUOTA、DECODE_INTERVAL、WIDTH、HEIGHT、KEY_FRAME_ONLY，再核对 Graph(dynamic_str=...)。特别注意同名环境变量并非都被读取。

### 5.3 **实操题**：用 Python 校验 `sample/bw10/video/uncovered_skin.json` 是否符合对应 Schema。

先从 algo.yaml 找该图片/视频卡的 input schema 路径，再用 jsonschema 对 sample 做 validate；同时确认 schema 对应整个任务对象还是内层 rulesParams，选择同层数据。通过只证明 schema，不证明事件消费者或设备行为。

### 5.4 **故障诊断题**：一份报警 JSON 的 `event_type` 拼成 `UNCOVERED_SKINN`，会在哪一层暴露？如何用 grep 找到所有相关位置？

Schema/平台可能允许提交；生成图 `alert_kind` 与布控 `eventType` 不匹配 → AlarmV2 规则不执行 → 零报警。用 `rg` 找所有出现。

## 第 6 章

[返回本章练习](../chapters/part1/06-images-video-tensors.md)

### 6.1 **概念题**：`tensor_shape=[8,3,768,1280]` 与 `batch_size=8` 分别意味着什么？

`[8,3,768,1280]` 是 NCHW 容量；`batch_size=8` 是模型容量，不是每帧真实样本数。

### 6.2 **源码追踪题**：在 `models/bw10/skin/param.json` 中找到输入尺寸、`output_format`、`score_norm`，并写出完整的预处理契约。

打开 skin/param.json 的 inputs、preprocess、outputs，记录 shape=[32,3,128,128]、NCHW、输出 NC 和 SOFTMAX；再核对颜色、缩放和归一化的生成参数。不能由 shape 自行假设 RGB/BGR、均值或量化尺度。

### 6.3 **实操题**：用 Python 计算一张 1280×720 NV12 帧的字节数，并解释与 RGB 的差异。

紧密排列且宽高均为偶数时，NV12 字节数=1280×720×3/2=1382400；RGB8=1280×720×3=2764800。真实缓冲区还可能有行 stride、高度对齐与 plane 偏移，不能用紧密大小覆盖设备内存。

### 6.4 **故障诊断题**：模型结果整体偏移、画面斜切，优先怀疑哪三个属性？

stride、layout、颜色/坐标变换；再加 anchor/offset。

## 第 7 章

[返回本章练习](../chapters/part1/07-cv-tasks-and-alarm-semantics.md)

### 7.1 **概念题**：为什么“检测到 body”不等于“未穿工作服”？

body 只是人体；还需关键点、局部裁剪、皮肤分类、阈值、过滤链。

### 7.2 **源码追踪题**：在 `configs/v3.0.0/bw10/video/uncovered_skin.json` 中按顺序列出所有过滤器，并说明每个过滤器消费什么字段。

从该 JSON 的 alarm_params 逐段读取 before/after mapping 过滤链，按出现顺序记录 process_name、params 和输入字段。把 category/ROI、局部分数、duration、cooldown 等分别指向具体实现；不能只按过滤器名字猜比较式。

### 7.3 **实操题**：为 `uncleaned_car` 视频卡画一张从 `vehicle` 检测到 `UNCLEANED_CAR` 报警的语义图。

画出 vehicle 检测→clean 属性→跟踪/入口出口关系→有效喷淋累计→离开时清洗不足判定→报警后处理。注明视频使用历史状态，图片 clean.no 判断不等同于整段车辆清洗行为。

### 7.4 **故障诊断题**：正例视频零报警，列出至少六层可能原因，并给出每层的检查证据。

素材/检测/属性/过滤/规则匹配/输出；每层给日志/describe/计数证据。

## 第 8 章

[返回本章练习](../chapters/part1/08-ecosystem-map.md)

### 8.1 **概念题**：为什么 `pplcore-template` 的源码改动可能不影响 `pplinf` 跑的镜像？

镜像从已安装包/构建解析；checkout 不会自动覆盖。检查 `__file__`、版本、镜像内包。

### 8.2 **源码追踪题**：在 `Cargo.toml` 与 `Cargo.lock` 中找出 `pplcore-rs`、`pplcore-std` 的声明与锁定版本。

在 Cargo.toml 查版本范围，在 Cargo.lock 查 name/version/source；本地锁定 pplcore-rs 1.7.65、pplcore-std 0.6.30。再查真实构建日志，不能用参考 checkout 的 1.7.103/0.6.63 宣称它们已被当前应用消费。

### 8.3 **实操题**：为 `megflow-building-std` 画一张“仓内文件 → 运行时角色”的映射表。

映射 param→模型契约、graph.py→图源、TOML→运行图、alarm JSON→规则模板、Rust→节点/过滤器、spec→打包、test YAML→启动和输入。每行至少给一个真实路径和消费者，避免仅重复目录名。

### 8.4 **故障诊断题**：`libmpp.so not found` 应该先查哪个项目/哪一层？给出三条证据。

镜像/路径/环境/架构；`MPP_LIB_PATH`、`LD_LIBRARY_PATH`、`/proc/maps`。

## 第 9 章

[返回本章练习](../chapters/part2/09-pipeline-anatomy.md)

### 9.1 **概念题**：为什么图片流水线不需要 `window_duration_filter`？

图片没有同一业务轨迹的跨帧时间，因此不应直接沿用视频 window_duration_filter。图片单次判断依据单帧候选与属性；是否独立建图还需检查请求生命周期，不能凭 track_id 推测。

### 9.2 **源码追踪题**：在 `building_bw10.graph.py` 中找到 `tracked()`，说明它如何根据 `mode` 决定是否建跟踪器。

在 tracked 函数核对 mode 条件：图片分支直接返回输入，视频分支构造跟踪并接线。记录调用处的 category、miss_tolerance 等参数，再检查生成的图片/视频子图，不能只读函数名。

### 9.3 **实操题**：为三张 BW10 卡各画一张阶段图，标出共享节点。

分别为皮肤画检测→关键点→局部裁剪→属性→报警，为车辆画检测→clean→关系/报警，为火焰画独立火焰检测→短时跟踪（视频）→报警。共享性以顶层节点声明及分支引用为准，不能由业务阶段相同推断实例相同。

### 9.4 **故障诊断题**：视频有检测但从未报警，列出从跟踪到输出的五层检查。

按跟踪 ID/状态、属性写回、过滤链、规则匹配、后处理与输出五层检查。每层记录有效候选数和消费字段，先确认候选实际到达，而不是只反复降低最终报警阈值。

## 第 10 章

[返回本章练习](../chapters/part2/10-megflow-graph-messages.md)

### 10.1 **概念题**：为什么模型节点要放顶层，而报警节点放子图？

顶层模型节点可让多个流共享逻辑入口，减少每流重复建图/加载；报警子图通常保存每流独立的 ROI/时序状态。cloned 仍可能创建多 Actor，不能由顶层声明直接推断只有一个模型 session。

### 10.2 **源码追踪题**：在 `building_all.toml` 中找出一个被多个事件共享的节点，列出所有引用它的分支。

先用图追踪脚本列出顶层 nodes，再搜索子图 connections 中引用同名节点的端口。交付节点名、类型、cloned、引用图与边列表；逻辑共享不证明仅一个 Actor 或模型 session，继续追 load_static 与节点缓存。

### 10.3 **实操题**：画出 `Glider → building_video_all → video → AlarmV2` 的子图嵌套关系。

`Glider → building_video_all → video → AlarmV2`；`ty="video"` 复用子图。

### 10.4 **故障诊断题**：多路流下模型只加载一次但内存持续增长，优先怀疑哪类状态？

优先检查按 stream/track/ROI 保存的状态是否在关流、finished_track_ids 或 reset 时清理，再看未关闭通道/回调、dump 缓存和图像引用。用活跃流数、状态条目数、内存曲线相互对照，不能凭共享节点数量判断泄漏。

## 第 11 章

[返回本章练习](../chapters/part2/11-minimal-pipeline-lab.md)

### 11.1 **概念题**：为什么第 0 帧属性 0.40 不会启动时长计时？

属性阈值先丢弃，`window_duration_filter` 没看到候选；第 1 帧才首次记录。

### 11.2 **源码追踪题**：把 `multicrop_threshold_filter` 的模拟实现与 `src/filters/multicrop_threshold_filter.rs` 逐行对照，列出差异。

共同点是按同类局部最大分数做严格比较。差异至少包括 Python 列表与 Rust Dr/ItemList、JSON 错误处理和默认路径、describe/状态收集方式；真实代码还与 alarm_info 的事件及 postprocess 的 item_metas 耦合。列出逐行位置，不能宣称模拟完全等价。

### 11.3 **实操题**：修改 `teaching_skin_rule.json` 的 `duration` 为 2.0、`cooldownDuration` 为 4.0，预测并验证报警帧。

在临时副本改 duration=2.0、cooldownDuration=4.0，先按通过属性门槛的首次时间与后续采样帧逐个手算，再运行 run_lab.py 对照实际输出。若结果不同，检查模拟器 duration 是否按帧累计、缺帧是否重置和冷却键；不要将预测值冒充本次运行结果。

### 11.4 **故障诊断题**：把 `teaching_fire.json` 的 `human_category` 改成 `person`，火焰卡会怎样？为什么？

在临时副本将 human_category 改成 person，而场景仍输出 body，人体存在检查不再命中，原先受抑制的火焰可能继续报警。必须再核对检测阈值和下游过滤，不能把这一修改当作模型检测变强。

## 第 12 章

[返回本章练习](../chapters/part2/12-from-lab-to-real-warehouse.md)

### 12.1 **概念题**：为什么模拟器可以用列表，而真实 `FrameResult` 用 `HashMap`？

真实帧需要按全局 `item_id` 随机访问/修改/绑定；列表只适合顺序教学。

### 12.2 **源码追踪题**：阅读 `megflow-mclz / src/filters/flame_wo_human_filter.rs`，指出它与模拟实现的三个差异。

真实过滤器通过 FilterBase/inventory 接入，使用 Dr&lt;ItemResult&gt; 候选和 Rust 参数反序列化；模拟器通过 Python 类表建立，异常、并发与生命周期不同。两者的人体抑制都只作用于进入该过滤阶段的当前候选，不直接访问整帧全部模型结果。

### 12.3 **实操题**：把模拟器的 `ThresholdFilter` 与 `pplcore-rs` 的 `threshold_filter.rs` 对照，列出真实实现支持的额外键。

在 threshold_filter.rs 读 Params 与 legacy_keys、threshold_type、domain/class 键的实际分支。建立二级 EVENT__CATEGORY、三级 EVENT__DOMAIN__CLASS、缺省阈值和归一化分数的对照；仅列源码确有的键，不根据示例自动增加控件。

### 12.4 **故障诊断题**：模拟器报警、真实仓不报警，列出至少五条“模拟省略项”作为排查方向。

规则匹配、动态布控、track、属性域、并发/过滤顺序。

## 第 13 章

[返回本章练习](../chapters/part3/13-repository-tour.md)

### 13.1 **概念题**：为什么 `ppls/**/*.toml` 与 `configs/**/*.json` 都属于“配置”，但修改方式不同？

TOML 是派生生成物，改源 `graph.py`；JSON 是运行配置，可直接改但需重新打包/布控。

### 13.2 **源码追踪题**：列出 `src/filters/mod.rs` 中所有模块，并找出每个模块注册的过滤器名。

先读 src/filters/mod.rs，再逐个打开声明模块搜索 register_filter_v2!，记录模块→类型→字符串。条件编译模块须附 feature；没有注册的文件不能算可通过 process_name 使用，配置缺少前缀也不是同一个过滤器。

### 13.3 **实操题**：用 `rg --files` 生成一份当前仓的文件清单，按六组分类。

用 rg --files，缺 rg 时用聚焦 find；按图源/派生图、运行配置、Rust 实现、模型和库、包规格、测试文档分类。排除 .git、target、dist 等噪声但保留模型声明，文件存在不代表其进入包。

### 13.4 **故障诊断题**：有人直接改了 `ppls/v3.0.0/bw10/building_all.toml` 修复问题，下次打包后问题复现。解释原因与正确做法。

该 TOML 是图生成器的派生物，下次编图会覆盖手改。应定位 owning graph.py 或模板/config 源，修改后重新生成，再检查 diff 与运行时契约，保留原始复现和本次产物。

## 第 14 章

[返回本章练习](../chapters/part3/14-three-config-planes.md)

### 14.1 **概念题**：为什么 `project.toml` 里 `device="bw10"` 与 `param.json` 里 `device="BW10"` 可能不一致，且哪个更影响图？

`package.device` 是打包元数据；`param.json.device` 进入模型/图分支，更影响图。以生成 TOML 为准。

### 14.2 **源码追踪题**：在 `building_bw10.graph.py` 中找出所有从 `project.toml params` 传入的变量。

从 project.toml 对应 pipeline 的 params 出发，对照 graph.py::main 的参数签名与实际用法；记录 configs_path、models_path、平台和其他确有字段。多余键、默认值和路径前缀应单列，不把别仓参数当当前仓必选字段。

### 14.3 **实操题**：列出一张卡片的阈值在 defaults、Schema、报警配置、sample 中的四个值，比较是否一致。

选择同一事件同一模式，分别记录 defaults、input schema default、filter 默认值与 sample 的显式值。相同是静态一致，sample 明确场景覆盖可不同；继续 trace 动态 AlarmRule，不能见值不同便全部改成一样。

### 14.4 **故障诊断题**：修改 `param.json` 的 `model_type` 后没有重新编图，运行时会发生什么？给出证据链。

生成 TOML 仍旧 → 运行时用旧 `model_type/path`；镜像也不会变。

## 第 15 章

[返回本章练习](../chapters/part3/15-graph-generator-bw10.md)

### 15.1 **概念题**：为什么火焰模型不直接改 `param.json` 的 `model_type`？

要保留原始 AIS 契约；生成器覆盖；注册名必须匹配；重编图/打包才生效。

### 15.2 **源码追踪题**：在生成 TOML 中找到 `building_skin_attr_sync_inf`，列出它的 `ty`、`cloned`、`image_process.op_type`、`inference` 相关参数。

在生成图精确定位 building_skin_attr_sync_inf，逐项抄录 ty/cloned、image_process.op_type 和 inference 参数，并与 graph.py 构造调用比对。若当前文件未包含某字段就记录缺失，不用别节点补数值。

### 15.3 **实操题**：把 `tracked()` 的 `miss_tolerance` 从 25 改成 10，预测并（在副本上）生成 TOML 验证。

在副本改 tracked 的源参数为 10，编图后只应见预期跟踪器参数变化；对比生成图并重跑静态检查。预期失踪容忍缩短可能更快结束轨迹，实际时序效果要用包含遮挡/重现的设备用例验证。

### 15.4 **故障诊断题**：新增 `Detector` 后生成图失败，报 `model path not found`，列出从 `models_path` 到 `param.json` 的检查链。

`models_path`、目录、`param.json`、`files[].name`、生成 TOML、镜像。

## 第 16 章

[返回本章练习](../chapters/part3/16-generated-toml-and-glider.md)

### 16.1 **概念题**：为什么 `ty = "video"` 能作为节点类型？

`ty` 先查节点 registry，再查子图 registry；`video` 是子图名。

### 16.2 **源码追踪题**：找出 `building_all.toml` 中所有 `event_config_path`，逐一确认文件存在。

递归读取各 graph.nodes 的 event_config_path，渲染 WORKSPACE 后检查文件，列出 image/video 对应的三卡路径。未知模板变量应失败，不能用 0 默默填充；文件存在仍不证明 JSON 能反序列化或注册正确。

### 16.3 **实操题**：渲染 TOML 并统计节点数、连接数、共享节点数。

运行 examples/graph_trace/trace_toml.py 并设置正确 workspace，按 graphs 统计局部 nodes/connections，顶层 nodes 单列为共享声明。区分逻辑节点、cloned 实例数与通道边，保留原始 JSON 报告而非混成一个数量。

### 16.4 **故障诊断题**：生成 TOML 中出现 `model_type = "FacePostFilter"`，但本仓没注册该 Filler，说明发生了什么？如何修复？

生成 TOML 用了旧/外部 model_type；当前仓 FillerRegistry 没有；需改 param/生成器或补注册/升级镜像。

## 第 17 章

[返回本章练习](../chapters/part3/17-specs-repacker-and-package.md)

### 17.1 **概念题**：为什么 `project.toml` 的 `device` 与 `param.json` 的 `device` 可以不同？

包元数据 vs 模型契约；图生成/MPP 消费 `param.json`，打包消费 `project.toml`。

### 17.2 **源码追踪题**：列出 BW10 `publish.image.assets` 的每一项，说明镜像内路径。

在 publish.image.assets 逐项记录源路径和目标路径，然后对照生成 Dockerfile 的 COPY。确认图、模型、anchors、libs、报警配置、app 都存在且符合运行前缀；包内 $WORKDIR 与源码根目录不是同一个路径空间。

### 17.3 **实操题**：解读当前 `dist/` 镜像 tag 的每个字段。

从 dist 中读取完整 tag，对照 generate_image_name 的格式解释包版本、发布标识、提交片段和构建时间。不能仅凭短 hash 推导工作区或 digest；不把文中历史 tag 当作新构建结果。

### 17.4 **故障诊断题**：`make pack-bw10` 报 `dist/whl/*.pkg not found`，你的排查顺序是什么？

先看 wheel/cross/GLIBC/架构；这是后果。

## 第 18 章

[返回本章练习](../chapters/part3/18-card-schema-defaults-algo-yaml.md)

### 18.1 **概念题**：为什么图片卡移除了 `cooldownDuration`，而不是默认设为 0？

没有时序语义；保留字段会误导平台/用户；Schema 应表达能力边界。

### 18.2 **源码追踪题**：阅读 `generate_bw10_assets.py`，列出新卡需要改的所有常量与模板。

在 generate_bw10_assets.py 从卡片定义到 schema/defaults/algo/sample 输出逐步追踪，记录事件、目标、阈值和模板源。新增卡需要同步实际消费的表和生成器，生成后 review diff，不能只追加一个 schema 文件。

### 18.3 **实操题**：比较 `defaults.json` 与 `sample/bw10/video/all.json` 中 `UNCLEANED_CAR` 的阈值是否一致。

打开 defaults 的 UNCLEANED_CAR 与 video/all.json 的对应 rule，按完整键对比 threshold、custom 的喷淋时间和模式特定字段。相同才记录相同，不同先区分推荐默认与用例覆盖，不据事件简称合并模型阈值。

### 18.4 **故障诊断题**：平台表单能提交，但运行时零报警；已知 `eventType` 正确，列出至少四条其他排查方向。

event/target 匹配、threshold 键、category、ROI、过滤器、镜像 tag。

## 第 19 章

[返回本章练习](../chapters/part3/19-config-propagation-and-regeneration.md)

### 19.1 **概念题**：为什么“生成 TOML 里有 `model_type`”仍不能保证运行时会用该 Filler？

registry/镜像版本/`mod.rs`/结构体名可能不匹配。

### 19.2 **源码追踪题**：选一个阈值键，追踪它在 4 个文件中的值。

选择如 UNCOVERED_SKIN，在 defaults、schema、alarm filter default、sample 四层记录完整路径和值，再到 multicrop_threshold_filter 查 rule.threshold[event]。如果生成图只引用 alarm JSON 路径，应说明数值不内嵌的边界。

### 19.3 **实操题**：运行两条检查脚本，记录输出与退出码。

在仓根运行 python3 scripts/check_bw10.py 和 python3 scripts/check_layout.py，分别保存完整 stdout/stderr 与退出码。前者检查 BW10 契约，后者检查布局/路径/语法；二者都不能替代实际编图、模型推理和业务效果。

### 19.4 **故障诊断题**：改了 `configs/.../uncovered_skin.json` 的过滤链，直接跑旧镜像测试，结果不变。列出完整证据链说明原因。

配置在镜像内；旧 tag 未更新；需重新打包/更新 YAML。

## 第 20 章

[返回本章练习](../chapters/part4/20-param-json-contract.md)

### 20.1 **概念题**：为什么 `tensor_shape=[1,1152,1280,1]` 不是“1152 行可见像素”？

`1152=768×1.5`，NV12 打包高度。

### 20.2 **源码追踪题**：为 `models/bw10/fire/param.json` 列出 15 个输出的三类分支（score/box/centerness）。

遍历 fire/param.json 的 15 个 outputs，按 output_mapping_table 名称分成 score、box、centerness，再关联 tensor_name、output_format、score_norm 与特征层。不能只依输出编号假定顺序，需与 Filler 配对代码互证。

### 20.3 **实操题**：写一个脚本校验 `param.json` 中声明的文件 MD5（本书 `examples/model_audit` 提供参考实现）。

审计脚本应流式读取声明文件和 anchors，比较 MD5，缺文件、错哈希或空声明必须失败。输出每项状态；缺校验值标未验证。使用本书 audit_model.py 与负例测试，仍须另核二进制元数据及运行时契约。

### 20.4 **故障诊断题**：模型加载成功但检测框全错，列出 `param.json` 中至少六个可疑字段。

输入布局、anchor、offset_norm/reverse、score_norm、输出映射、类别顺序。

## 第 21 章

[返回本章练习](../chapters/part4/21-model-provenance.md)

### 21.1 **概念题**：为什么 `param.json` 的 MD5 与 `provenance.json` 的 SHA256 都要保留？

MD5 是仓内自校验；SHA256 是交付 provenance；两者用途不同。

### 21.2 **源码追踪题**：在 `repacker.toml` 中找出骨骼模型的三个 S3 依赖。

在 BW10 repacker 配置中定位骨骼模型相关依赖，逐项记录远端制品、revision 和本地目标目录；三项以当前实际配置为准。区分直接拷贝来源与模型更深层 ancestry，凭据与签名参数不要进入报告。

### 21.3 **实操题**：运行 `audit_model.py` 审计 `models/bw10/hvc_det`，记录结果。

在书根用 audit_model.py 指向 hvc_det，记录 param 哈希、每个 files/anchor 的校验结果和退出码。STATIC AUDIT OK 只证明列明结构/文件，不证明输出语义、Filler 注册或设备可运行。

### 21.4 **故障诊断题**：替换模型后检测结果完全没变，列出至少五条证据链断点。

镜像 tag、生成图、模型路径、参数文件、测试输入/布控。

## 第 22 章

[返回本章练习](../chapters/part4/22-detector-postprocess-contracts.md)

### 22.1 **概念题**：为什么框分支没有 `score_norm` 时，不能直接拿它比较概率阈值？

框坐标分支不是概率分支，不能拿其归一化元数据推断分类 logits 的阈值域。应从分数分支及 Filler 比较位置确认；概率 0.3 的 sigmoid 前阈值为 log(0.3/0.7)，而不是直接与 logit 0.3 比较。

### 22.2 **源码追踪题**：在 `bw10_fire_detector.rs` 中找到 `score_info.score_norm` 与 `anchor.offset_norm` 的使用位置。

在 bw10_fire_detector.rs 找 score 分支归一化如何参与阈值域转换，再找到 anchor.offset_norm 的框解码。记录二者各自服务分数还是坐标，避免把 box 的 score_norm 当分类 logits 的归一化。

### 22.3 **实操题**：统计 `fire/param.json` 的 15 个输出分别属于 score/box/centerness。

按 output_mapping_table 分类统计，再与实际 Filler 读取的三组列表配对；仅数量一致不够，还需比对每层 H×W、anchor 次序和输出名。不要因出现 centerness 就擅自改成分数乘积。

### 22.4 **故障诊断题**：检测框整体偏移 100 像素，优先检查哪四个字段？

anchor、offset_norm、offset_reverse、坐标投影/输入尺寸。

## 第 23 章

[返回本章练习](../chapters/part4/23-attribute-classification-keypoints.md)

### 23.1 **概念题**：为什么 `classified_results["skin"]` 读不到时，过滤器可能“静默不报”？

过滤器默认“无结果”分支；需日志/describe。

### 23.2 **源码追踪题**：在 `crop_skeleton_attr_inference.rs` 中找到 `attr_exclude_names` 的判断逻辑。

在 crop_skeleton_attr_inference.rs 搜索 attr_exclude_names 的读取及判断，说明排除依据是类别名还是属性值、发生在裁剪前还是结果写回后。记录配置来自哪个节点参数，不把未执行分支当当前行为。

### 23.3 **实操题**：为 `clean` 模型写一份“模型输出→ItemResult→过滤器”的映射表。

映射表应包含 clean 的输出域/类别、SOFTMAX 方式、classified_results 的键，以及过滤器读取的完整阈值键。视频还需把 clean.yes 合格分数转成喷淋累计；图片判断不能直接套视频关系状态。

### 23.4 **故障诊断题**：皮肤模型有输出但报警为零，列出至少五条属性链断点。

`multi_crop_part_result`、阈值、ROI、时长/冷却、event/target。

## 第 24 章

[返回本章练习](../chapters/part4/24-threshold-layers.md)

### 24.1 **概念题**：为什么降低报警阈值不能恢复被模型后处理删掉的候选？

候选在模型后处理阈值处已经被丢弃，后续 AlarmV2 接收到的列表没有它，降低下游阈值不能把已删数据恢复。应先核对分数归一化域、前置比较及实际生成参数，再谈报警阈值。

### 24.2 **源码追踪题**：在 `template_relation_filter.rs` 中找到 `spray_threshold` 与 `wash_time_thr` 的来源。

template_relation_filter 中分别找 rule.threshold 的清洗分数键与 extra_rule 的 wash_time_thres；前者决定单帧喷淋是否有效，后者比较累计时间。记录默认值和单位，二者不能共用一个 score threshold 控件。

### 24.3 **实操题**：为三张 BW10 卡各列一张“四层阈值表”。

三卡分别列模型前置、Filler 后处理、报警默认与动态布控四列；区分类别/属性/时间参数。皮肤还需标严格大于，火焰标 FIRE 的 detection 阈值和无人员抑制，车辆标喷淋累计。用配置与消费者证明，不依据模型全部输出类别自动扩键。

### 24.4 **故障诊断题**：正例分数 0.4，报警阈值 0.5，但日志显示候选根本没进过滤器。最可能在哪层被删？

模型后处理阈值/归一化、生成图阈值、category、规则匹配。

## 第 25 章

[返回本章练习](../chapters/part4/25-resolution-chain.md)

### 25.1 **概念题**：为什么缩小解码输出不会减少摄像头到平台的带宽？

缩小分析输出不会直接修改摄像头编码设置或发送码率；带宽仍由原始压缩流决定。若另行切换子码流/码率，带宽可能改变，这是输入配置变化，需要单独记录。

### 25.2 **源码追踪题**：追踪 `WIDTH/HEIGHT` 从 `app/server.py` 到生成 TOML 再到 AVRS 的路径。

server.py 的 WIDTH/HEIGHT 进入 dynamic_str，渲染 Glider video_option，再到 VDecOpt.target_size 和实际 AVRS backend。最后核对 frame.display_width/display_height 与 stride；某层配置只是请求，实际后端日志才证明输出尺寸。

### 25.3 **实操题**：列出三张 BW10 卡每一级的尺寸。

按原始码流→请求解码→实际显示/stride→各模型预处理列出尺寸。主线 server 默认请求 1280×720，hvc/fire 的 NCHW 输入是 1280×768，skin/clean 裁剪为 128×128；实际码流与设备解码尺寸须从素材/日志读取。

### 25.4 **故障诊断题**：模型输入尺寸正确但画面被拉伸，优先检查哪个预处理参数？

`pad_mode`/KeepRatio/Distortion、宽高比、ROI 坐标。

## 第 26 章

[返回本章练习](../chapters/part4/26-model-replacement-validation.md)

### 26.1 **概念题**：为什么只更新 `models/` 文件不足以完成替换？

param/repacker/生成图/镜像/test tag 都要更新。

### 26.2 **源码追踪题**：为骨骼模型列出从 S3 到生成 TOML 的完整路径。

从 repacker 的骨骼制品/revision 到本地模型目录，再到 param.files、graph.py 的 KeyPointDetector、生成 TOML 的模型路径与 batch，最后到镜像 COPY。每一跳检查文件与哈希，不能只用文件名证明替换。

### 26.3 **实操题**：用审计脚本检查一个模型目录，记录所有 MD5。

用 audit_model.py --json 审计具体目录，保存 errors、summary 和退出码；缺失 checksum 的条目写未验证。随后对照原模型与生成图 diff；只更新声明哈希使审计变绿不证明二进制正确。

### 26.4 **故障诊断题**：替换后结果与旧模型完全一致，按证据链列出至少六个可能断点。

tag、生成图、model_path、param、输入、缓存/旧进程。

## 第 27 章

[返回本章练习](../chapters/part5/27-alarmv2-model.md)

### 27.1 **概念题**：为什么同一份报警配置可以服务多条流？

配置是模板；`AlarmRule` 是每流实例（ROI/阈值/时长）。

### 27.2 **源码追踪题**：在 `general_alarm.rs` 中找到 before-mapping/after-mapping 的执行位置。

在 general_alarm.rs 先找 before_mapping_filter_chain，再跟 mapping 生成目标类型后的 after_mapping_filter_chain，记录候选是何种 category/target。过滤器顺序及看得见的候选决定人体抑制、ROI 和时序语义。

### 27.3 **实操题**：为皮肤卡画出一帧的完整候选路径，标出每步读取的字段。

皮肤帧路径：body→关键点/局部裁剪→multi_crop_part_result→同类分数聚合→阈值→ROI/时序→postprocess 的 targetScore。每一步标明 ItemResult、AlarmRule 或 internal_info 的具体字段，缺任何一跳都不能由检测数推断报警数。

### 27.4 **故障诊断题**：检测到 body、属性也通过，但零报警。列出从 `event^^target` 到 postprocess 的五层检查。

event^^target、ROI、过滤链、postprocess、输出。

## 第 28 章

[返回本章练习](../chapters/part5/28-standard-filter-chain.md)

### 28.1 **概念题**：为什么“先时长后阈值”可能让不达标候选也启动计时？

时长过滤器只根据它看见的候选计时。如果先做时长再做属性阈值，不达标的候选也可能提前启动计时；交换顺序会改变业务语义，应以边界时序用例验证，而非认为过滤器任意交换。

### 28.2 **源码追踪题**：在 `pplcore-rs` 中找到 `roi_filter` 和 `mask_filter` 的注册名与参数结构。

分别打开 roi_filter.rs、mask_filter.rs，读取 Params 结构与 register_filter_v2! 字符串，记录坐标系和保留/剔除规则。不同版本的边界/面积比例行为需实查，不能把中心点命中和面积交集一概视为 ROI。

### 28.3 **实操题**：为三张 BW10 卡列出过滤链，并标注每个过滤器是否通用。

按三张卡的 image/video 分别提取 before/after chain，标注来自 pplcore-rs 还是仓内模块。再核对消费版本是否有该注册名；“通用”表示能复用，不等于当前依赖已提供。

### 28.4 **故障诊断题**：配置引用 `uncovered_skin_filter`，运行时提示找不到，如何证明它未注册？

`rg 'register_filter_v2!'` 全仓 + 共享 crate；配置名逐字比对；运行时日志。

## 第 29 章

[返回本章练习](../chapters/part5/29-custom-filter-development.md)

### 29.1 **概念题**：为什么 `multicrop_threshold_filter` 要把结果写进 `item_metas`？

后处理/describe/输出 targetScore 需要；跨过滤器传递。

### 29.2 **源码追踪题**：在 `template_relation_filter.rs` 中找到 `SprayCounter` 的去重逻辑。

找到 SprayCounter 的 frame_id/最近帧判重和 spray_frames 状态；同一帧重复访问不增加 wash time，下一有效帧才继续。结合 duplicate_roi_visits_do_not_add_wash_time 测试解释多 ROI 访问为什么不能重复计时。

### 29.3 **实操题**：实现一个“只保留每个 category 最高分”的过滤器，并写边界测试。

先查 best_attr_filter 是否满足：它按属性域分组评分，未必等同 rect.score。实现时按 category 保存最大有限 score 与稳定 tie-break 的 item_id，再 retain；测试缺分数、同分、多类别及 NaN，别让 HashMap 顺序决定结果。

### 29.4 **故障诊断题**：自定义过滤器配置后运行时报 `process_name not found`，列出四条检查。

注册名、mod.rs、namespace 前缀、镜像版本。

## 第 30 章

[返回本章练习](../chapters/part5/30-filter-state-and-image-video.md)

### 30.1 **概念题**：为什么图片配置保留 `cooldown_filter` 可能影响第二张图？

只有在两次图片请求确实复用同一个有状态过滤器、且状态键发生冲突时，前图冷却才可能影响后图。请求是否独立建图须核对生命周期；图片 schema 不应暴露没有对应业务能力的时序控件。

### 30.2 **源码追踪题**：在 `template_relation_filter.rs` 中找到所有按 `finished_track_ids` 清理的位置。

在 template_relation_filter 的 run 开头及辅助函数搜索 finished_track_ids，列出 track_infos、clean_map、spray_frames 等实际清理点。reset 清流级状态，skip/轨迹结束清轨迹状态；不能只删除一张表就宣称完整清理。

### 30.3 **实操题**：为“区域停留超过 5 秒”设计状态键与清理策略。

建议按独立流实例保存 (event,roi,track)→首次有效时间；离开 ROI 按需求重置，轨迹结束/关流/配置变化清理。测试两流同 track_id、多 ROI、跳帧、重入和时钟边界，时间单位从 PTS/帧率来源明确。

### 30.4 **故障诊断题**：多路流下 A 流的冷却挡住了 B 流，最可能的状态设计错误是什么？

状态键缺少 stream/roi 维度；共享实例。

## 第 31 章

[返回本章练习](../chapters/part5/31-custom-params-dynamic-rules.md)

### 31.1 **概念题**：为什么业务时间参数不能放进 `extendParams.threshold`？

`threshold_filter` 当分数比较；语义/类型错。

### 31.2 **源码追踪题**：在 `opened_mucktruck_filter.rs` 与 sample 中逐字比较 custom 键。

实现读 uncoveredGround.expectedCoveredRatio，而 sample 的 UNCOVERED_GROUND.tarpaulin_coverage_thres 是另一条路径。先查动态配置是否有显式映射，找不到只能报告静态不一致；不要凭业务名相近认定已生效。

### 31.3 **实操题**：为一个“停留 10 秒”参数设计 Schema/defaults/sample/过滤器读取。

schema 在 extendParams.custom 的约定事件组暴露 durationSeconds，默认值和 sample 写 10；动态转换保留路径，run 从 AlarmRule.extra_rule 读取并校验有限非负秒数。图片不提供此时序控件，测试传 0/10/缺失和错误类型。

### 31.4 **故障诊断题**：平台填了 0.3，日志显示过滤器用 0.5。列出至少四条原因。

检查 custom 键路径/大小写是否被消费、动态转换是否保留字段、是否存在默认值覆盖，以及最终运行镜像和布控是否为本次版本。逐层记录 0.3 的位置与消费者看到的值，不能只看平台输入框。

## 第 32 章

[返回本章练习](../chapters/part5/32-frame-level-absence-alarm.md)

### 32.1 **概念题**：为什么 `retain` 无法表达“没有目标才报警”？

空列表时没有 item 可 retain；必须写 `alarm_flag`。

### 32.2 **源码追踪题**：在 `cooldown_filter.rs` 中找到帧级 `alarm_flag` 分支。

在 cooldown_filter.rs 找 output_type/frame 或 alarm_flag 分支，核对它按 ROI 和事件处理帧级报警及冷却。记录它读取和重写 alarm_flag 的位置；框过滤链清空不等于帧级标志必然清空。

### 32.3 **实操题**：写一个 `absence_filter` 的伪代码与测试用例。

伪代码：按 ROI 收集目标；为空且持续条件满足时置 alarm_flag[roi_id]=true；非空重置缺失计时。测试空帧、存在目标、ROI 外目标、两个 ROI 独立、持续边界和 cooldown。不要用虚构框代替缺失报警。

### 32.4 **故障诊断题**：帧级报警从不触发，列出从 `alarm_flag` 到后处理的五层检查。

output_type、alarm_flag、过滤器、cooldown、postprocess/Frame。

## 第 33 章

[返回本章练习](../chapters/part5/33-event-rename-atomic-change.md)

### 33.1 **概念题**：为什么不能把 event_type、target_type、category 统一成一个名字？

外部契约/模型语义/过滤链各自消费；合并会破坏匹配。

### 33.2 **源码追踪题**：找出火焰卡事件名在配置、defaults、Schema、algo.yaml、sample 中的出现位置。

搜索 FLAME 及实际配置 event_type 值，逐项覆盖 alarm、defaults、schema 枚举/文件名、algo 能力、sample 与图 alert_kind。多 API 事件字典要保留映射；只修改中文卡名不会改变事件契约。

### 33.3 **实操题**：在副本上把 `UNCOVERED_SKIN` 改成 `BARE_SKIN`，列出所有需要改的文件与生成命令。

在副本更新源定义和所有消费者：报警事件、动态阈值查找、defaults、schema、algo、sample/测试与元数据，再运行所属生成器与图编译。全仓搜旧 token，历史日志可保留但记录排除；检查键集与业务目标没有意外改变。

### 33.4 **故障诊断题**：改名后平台能提交、服务正常、零报警。按 `event^^target` 链列出排查顺序。

alert_kind、配置、阈值键、Schema、布控、生成图。

## 第 34 章

[返回本章练习](../chapters/part5/34-describe-filter-evidence.md)

### 34.1 **概念题**：为什么 describe 必须在 `retain` 之前？

保留被丢弃候选的证据；retain 后只剩通过者。

### 34.2 **源码追踪题**：在 `template_relation_filter.rs` 中找到 describe 分支，说明它记录了什么。

describe_filter 将 (name,passed) 追加到 item_filter_status[item_id]；template_relation_filter 还在 item_metas 写业务累计值。二者不是同一个字段，必须在 retain 前为所有候选记录判定，不应只记录通过对象。

### 34.3 **实操题**：给第 29 章的 `MyFilter` 补上 describe。

在 retain 前计算 keep_ids，环境开关启用时逐项调用 describe_filter；最后按同一判定 retain。为阈值以下和以上各造一个候选，断言 PASS/DROP 都存在；MyFilter 应覆盖 name() 以便调试返回配置名。

### 34.4 **故障诊断题**：开了 `PPLCORE_RS_DESCRIBE` 但没有输出，列出至少四条原因。

变量未进容器、进程未重启、选择器不匹配、describe 代码未编译/未实现。

## 第 35 章

[返回本章练习](../chapters/part6/35-warehouse-family-map.md)

### 35.1 **概念题**：为什么警界仓的图生成不能按城管的 `*.graph.py` 方式读？

生成器是平台局部 `gen_*.py`/模板，不是单一 `*.graph.py`。

### 35.2 **源码追踪题**：在 `project-map.md` 中找到三个仓的 `project.toml` 入口差异。

对比 city 的 specs/v*/platform、safety 的 platform/person-or-object/version、alarm 的 platform/业务分包。入口以目标 project.toml definition 和 params 为准，不从目录看起来类似推出相同生成命令。

### 35.3 **实操题**：为一个“MC40 视频-only 物品卡”选择参考仓，列出复用清单。

优先选 goods 仓已有同业务 MC40 视频卡，检查模型/框架/batch、libs ABI、AlarmV2、图生成和 spec。复用清单包括卡片契约、输入 schema、默认/布控、完整模型与平台库、运行验收；不要加入无来源的图片能力。

### 35.4 **故障诊断题**：复制城管生成器后 `compile_graph` 失败，列出至少五条差异检查。

检查目标 project.toml 的 definition 与 params、平台局部模板布局、模型/配置相对路径、设备映射和事件/目标契约。先用原参考仓命令建立基线，再迁移最小差异，不把 city 布局当统一标准。

## 第 36 章

[返回本章练习](../chapters/part6/36-cross-warehouse-reuse.md)

### 36.1 **概念题**：为什么“复制模型目录”可能带来 `model_type` 不匹配？

目录中的 model_type 指向具体 registry 键，目标仓依赖可能没有该实现，或节点 ty 查的是另一套 registry。需要同时核对模型输出契约、Filler 注册/链接、生成图与实际镜像，不能只保证文件存在。

### 36.2 **源码追踪题**：追踪当前 BW10 纯火焰卡的安监来源，并说明为什么不能继续复用明厨亮灶的人员抑制过滤器。

当前纯火焰来源参照安监 megflow-safety-std 的纯 fire 卡配置与 Schema；逐项对照 category=fire、FIRE 事件/目标、0.5fps 和 0.68145。明厨亮灶参考的有人抑制会改变该业务要求，因此当前工地不应复用它；直接来源还需配置 diff/哈希证明。

### 36.3 **实操题**：为一个“BW10 物品遗留”卡写复用清单。

先查 goods 是否有遗留卡，再核对 BW10 模型转换产物、跟踪/关系节点、报警事件、阈值及平台库。若只有其他平台模型，列出转换缺口，不能把可复制配置等同可在 BW10 推理的完整卡片。

### 36.4 **故障诊断题**：复用后服务启动但绑定关系消失，最可能的原因是什么？

如果模型带绑定关系而图用了通用 Detector，可能在模板转换时丢失 bind_relations。核对有效 model_type、专用 BindingDetectorStd 和生成关系；但当前工地 FIRE 本来不要求人体绑定，不能把纯火焰无绑定当故障。

## 第 37 章

[返回本章练习](../chapters/part6/37-custom-warehouse-naming.md)

### 37.1 **概念题**：为什么 `eventType` 与 `targetTypes` 不能合并？

平台规则键 `event^^target` 与模型类别分层；合并会不匹配。

### 37.2 **源码追踪题**：在 `safety_production` 中找到包名、pipeline、事件、目标、阈值键。

在 safety_production 的 project.toml、algo.yaml、图源/生成图和 alarm JSON 分别记录外部 cabin、pipeline、event、target、threshold。068 前缀只用于实际契约，不能把它机械加到所有模型类别。

### 37.3 **实操题**：为一个视频-only Atlas 定制仓写命名表与改动文件清单。

写 package/cabin、Cargo lib、pipeline、图路径、事件、目标、阈值、schema 路径与平台载荷九列。随后列源文件和生成物的对应更新；video-only 仅注册视频能力，并核对 Atlas ARM 与解码/MPP 实际依赖。

### 37.4 **故障诊断题**：新仓平台能创建任务但零报警，按命名契约列出排查顺序。

包/pipeline 名、event/target、阈值键、Schema、图、布控。

## 第 38 章

[返回本章练习](../chapters/part6/38-packaging-chain.md)

### 38.1 **概念题**：为什么 `make graph-bw10` 成功不等于镜像更新？

只生成 TOML；需 pack/image/tag/YAML。

### 38.2 **源码追踪题**：在 `pplpack` 中找到 `generate_image_name` 的 tag 组成。

在 pplpack 源码搜索 generate_image_name，记录实际版本如何拼接 package/release、Git、dirty 信息和时间。保存函数位置与调用者；版本更新可能改变格式，不要靠示例 tag 倒推出通用算法。

### 38.3 **实操题**：核对当前 `dist/` tag 与 `tests/pplinf.*.yaml` 的 `image` 是否一致。

查 tests YAML 默认 image 及命令 -a 的覆盖，再对比 dist 构建记录 tag/digest；两者不一致时判断最终有效 image，而非只比 YAML。修改副本或使用 IMAGE 覆盖后保存生成的有效 pplinf 配置。

### 38.4 **故障诊断题**：打包后测试仍跑旧代码，列出至少五条证据链断点。

依次核对源 diff、生成图、打包实际输入、构建得到的 tag/digest、pplinf 的 -a/YAML 最终 image 及远端进程。每一跳都可能仍指旧产物，修复源码并不自动重建已有镜像。

## 第 39 章

[返回本章练习](../chapters/part6/39-ais-sdk-and-provenance.md)

### 39.1 **概念题**：为什么 `ais download` 的 `unknown input` 不能直接当根因？

download_whatever 捕获异常继续尝试；真正错误在对应 client。

### 39.2 **源码追踪题**：在 `ais/modelhub/client.py` 中找到 `parse_string`/`download_model`。

沿 ais/modelhub/client.py 的 parse_string 解析标识，追 download_model 如何选择 revision/conversion 并落盘。若下载失败，应记录原始异常和制品标识；download_whatever 的泛化错误不能掩盖权限或 revision 不存在。

### 39.3 **实操题**：为一个模型写 provenance 记录（URL 脱敏）。

provenance 至少包括模型逻辑名、来源仓/制品与 revision、转换设备/框架、文件路径与 SHA256/MD5、param diff、直接来源和上游 ancestry。URL 去掉签名/凭据；未能证明的来源标推断，不写成已核实。

### 39.4 **故障诊断题**：Kaniko 任务失败，列出本地/远端各三条检查。

本地：命令/context/权限；远端：任务/日志/镜像/架构。

## 第 40 章

[返回本章练习](../chapters/part6/40-pplinf-and-test-configs.md)

### 40.1 **概念题**：为什么 `server run failed` 不是根因？

服务退出后的包装错误；看 `0.server_log.log` 首错。

### 40.2 **源码追踪题**：在 `pplinf/config.py` 中找到 `runner` 字段的拆分。

在 Config.__init__/load_config 找 runner 从总字典取出的步骤，以及 type 对 backend 的分派；继续追 environments、init_command 和资源规格如何传给 runner。不能以 YAML 有字段证明远端收到，应检查最终 spec/日志。

### 40.3 **实操题**：为一张新卡写一个最小 `testcases`。

为真实已支持卡片写 tasks[].cfg.ppl_type、is_image 和 testcases 的 name/config_path/input_path；引用存在的布控与素材，设置精确镜像。资源和启动命令沿用匹配平台的已核验模板，不能用省略号当可执行配置。

### 40.4 **故障诊断题**：任务提交成功但容器立即退出，列出本地/远端检查。

init_command/入口/架构/环境/模型/图。

## 第 41 章

[返回本章练习](../chapters/part6/41-test-media-and-per-card-acceptance.md)

### 41.1 **概念题**：为什么“一张图循环 60 秒”不能验证时长/冷却？

单图循环可用于固定候选下的计时/冷却烟测，但不能证明真实运动、轨迹关联、出入场、遮挡恢复和动作语义。要验证视频卡，应使用有预期时序的动态素材，并分别检查 duration、cooldown 与业务关系；不能笼统说循环图完全不能触发计时。

### 41.2 **源码追踪题**：阅读 `prepare_bw10_tests.py`，列出每段素材来源。

在 prepare_bw10_tests.py 查皮肤、车辆和火焰各段来源及 ffmpeg 处理，再与 coverage.json 对比。当前火焰是黑色占位、皮肤合成、车辆缺动作标注；来源存在不等于正例效果已证实。

### 41.3 **实操题**：用 ffprobe 校验 `joint.mp4` 的元数据。

在仓根运行 ffprobe 的 JSON 元数据命令，保存 duration、分辨率、帧率、帧数、编码和像素格式。目标 60 秒/1280×768/25fps；容器未给 nb_frames 时可解码计数，不能把缺字段当作零帧。

### 41.4 **故障诊断题**：联合视频里皮肤触发、火焰不触发，列出至少五条原因（含素材/布控/过滤）。

检查火焰段是否黑色占位、是否误接人员抑制旧规则（当前 FIRE 不应使用）、ROI/事件目标是否匹配、检测前置与报警阈值是否合适、模型路径/Filler 是否正确及是否跑旧镜像。没有真实正例时该卡效果只能记未验证。

## 第 42 章

[返回本章练习](../chapters/part6/42-delivery-evidence-and-handover.md)

### 42.1 **概念题**：为什么“服务启动成功”不能写成“推理通过”？

服务启动仅达到 A2，可能尚未接收到任何帧。A3 还需输入/输出帧数、任务完成和真实退出码；A4 要逐卡正负例符合预期，不能把这些结论合成一个“成功”。

### 42.2 **源码追踪题**：核对当前 `dist/` tag 与 `tests/pplinf.*.yaml` 的 `image`。

对比 dist 的完整构建 tag/digest、YAML 默认 image 和 -a 最终覆盖，再查本次 runner spec。说明历史两个 tag 的提交片段不同；不把单纯文件时间当作镜像内容证明。

### 42.3 **实操题**：为一次未执行的打包写一份交付记录（明确未执行）。

记录 status=not_run、命令计划、所需平台、缺失条件、source revision/dirty 哈希、预期输出和下一步，image/digest/result 保持空。不能编造 tag 或写 exit=0；本书 delivery 模板给出可校验结构。

### 42.4 **故障诊断题**：同事拿旧测试结果宣称新镜像通过，你如何用 tag/日志反驳？

核对旧结果中的 image、digest、任务时间、输入/配置哈希及 runner spec，再与新镜像构建记录比较。只有同一最终镜像和本次用例的结果才能验收新交付，文件名相同或 tag 相似不足以证明。

## 第 43 章

[返回本章练习](../chapters/part7/43-megflow-runtime-deep.md)

### 43.1 **概念题**：为什么 `#[derive(Node)]` 单独不足以让节点跑起来？

还需 `Actor` 实现（`#[methods]`/`#[derive(Actor)]`）才能 spawn。

### 43.2 **源码追踪题**：在 `flow-rs/src/config/mod.rs` 中找到 `translate_node`/`translate_conn`。

在 config/mod.rs 搜 translate_node、translate_conn 并沿调用进入 node::inputs/outputs 与端口解析；前者解析类型/节点注册，后者组装端口连线。之后仍有优化、类型检查和运行加载，各阶段错误要分别定位。

### 43.3 **实操题**：为一个自定义节点写出端口/宏/注册的最小骨架。

完整节点需 imports、端口宏、struct、new、async exec、#[methods] 或 Actor 实现和 node_register。exec 必须正确 recv/send，处理空消息/关流。正文骨架中的省略号仅供阅读，实际编译需消费仓版本和完整 Cargo 依赖。

### 43.4 **故障诊断题**：日志 `unexpected node type [X]`，列出四级检查。

核对配置 ty 与注册字符串、模块是否声明/feature 是否编译、该名称是否其实应为子图名、最终应用和镜像是否含该版本。沿 translate_node 与 load_static 的两级查找定位，不能仅靠文件名推断注册。

## 第 44 章

[返回本章练习](../chapters/part7/44-pplcore-std-rs-deep.md)

### 44.1 **概念题**：为什么 `model_type` 存在不等于 Filler 会被解析？

两套 registry；节点 `ty` 决定查哪个；镜像版本可能没有。

### 44.2 **源码追踪题**：在 `pplcore-std` 中找到 `param_json_to_args` 的 batch 计算。

在 utils/parse/model.rs 查输入 batch、各 files batch 和 max 的计算，再找如何构建 model_path 数组与节点 batch_size。声明容量不等于每帧实际样本数，补批/切片逻辑仍需追 Model::exec。

### 44.3 **实操题**：用 `cargo tree` 查看本仓实际解析的两个 crate 版本。

在仓根运行 cargo tree --locked -i pplcore-rs 和 cargo tree --locked -i pplcore-std，保存版本与来源；需离线时加 --offline。依赖缓存缺失报告未解析，不能退回只读参考仓版本并声称是实际结果。

### 44.4 **故障诊断题**：`unexpected key in registry`，列出从 model_type 到镜像版本的检查链。

model_type、注册、mod.rs、crate 版本、镜像。

## 第 45 章

[返回本章练习](../chapters/part7/45-mpp-ffi-and-backends.md)

### 45.1 **概念题**：为什么 `libmpp.so` 同名不代表 ABI 相同？

同名库可能由不同 C++ 实现或 vendor 构建产生；符号集、枚举值、结构体布局和 GLIBC 需求都可能不同。应将打包来源、bindgen 头文件和运行加载库逐项核对，不能直接互换。

### 45.2 **源码追踪题**：在 `mpp-sys/build.rs` 中找到 `dynamic_library_name`。

mpp-sys/build.rs 的非 static 分支使用 dynamic_library_name 生成动态装载绑定；再查 load/api 的调用与库路径。static feature 路径不同，必须与最终 feature 和包内 .so 一起核对。

### 45.3 **实操题**：用 `readelf`/`strings` 检查本仓 `libmpp.so`。

file/readelf 检查 ELF 位数、Machine、NEEDED/RPATH/RUNPATH，strings 只作为候选线索；有符号需 readelf -Ws 或 nm -D。运行实际库用 /proc/pid/maps 证明，宿主依赖闭包不能直接代表目标设备。

### 45.4 **故障诊断题**：`undefined symbol`，列出从库到 crate 的五级检查。

库、头文件、crate、bindgen、运行时路径。

## 第 46 章

[返回本章练习](../chapters/part7/46-mmcv-and-avrs.md)

### 46.1 **概念题**：为什么 `Frame.width()` 不能直接当可见宽度？

源码注释为 stride；用 display_*。

### 46.2 **源码追踪题**：在 `avrs/src/frame.rs` 中找到 stride 注释。

在 avrs/src/frame.rs 的 FrameI::width/height 与 display_width/display_height 附近读取注释和 backend 实现，区分 stride、可见尺寸和 padding。用真实 plane 行跨度验证，不能只以返回值名字判断。

### 46.3 **实操题**：列出 MMCV 从 init 到 release 的 8 个调用。

按当前 C 头文件整理 init→创建流→提交帧→接收回调→flush→等待结束→释放流→释放全局资源八阶段；确切符号以 interface.h 为准。回调数据有效期、异步结束及释放顺序必须写明，避免编造八个 API 名。

### 46.4 **故障诊断题**：嵌入式算法无输出，列出流/回调/释放各两条检查。

确认 init/创建流成功、帧格式和时间戳满足输入契约；检查回调注册、并发与数据有效期；最后确认 flush 后等待异步完成再释放。另查模型/图首错，不能用强制释放使症状消失就判修复。

## 第 47 章

[返回本章练习](../chapters/part7/47-glider-service-and-monitor.md)

### 47.1 **概念题**：为什么监控 HTTP 能连上不代表 gRPC 业务可用？

两个面/端口/进程；需 CheckAlive/实际请求。

### 47.2 **源码追踪题**：在 `glider-service/src/service.rs` 中找到 `CreateStream` 的 pipeline 选择。

从 CreateStream RPC 沿 service.rs 追请求 pipeline 名如何进入 PipelineBuilder/build 与图选择；同时查看空名/默认名分支。记录实际请求、env 和图名，HTTP 监控连通不能证明这条 gRPC 路径成功。

### 47.3 **实操题**：用 `glider-interface check_alive` 检查一个服务。

先运行 glider-interface --help 与相应子命令 help，按本版本填写服务地址执行 check_alive。无服务时记录连接失败/未验证，不编造 pong；check_alive 成功还需真实 Analyze 请求验证业务。

### 47.4 **故障诊断题**：浏览器 `Failed to fetch`，列出 HTTP/CORS/进程/网络四层检查。

HTTP 层查 URL/状态码与路由，浏览器层查代理/CORS，进程层查端口绑定和首错，网络层查宿主/容器命名空间与可达性。Failed to fetch 本身不足以证明 gRPC 算法服务崩溃。

## 第 48 章

[返回本章练习](../chapters/part7/48-cargo-resolution-and-shipping.md)

### 48.1 **概念题**：为什么 `cargo check --locked` 通过不能证明镜像行为？

--locked 只约束此次本地 Cargo 解析不更新锁文件；镜像构建可能使用不同源码、lock、features、registry 或缓存。还需核对构建日志、镜像内容与最终 runner 使用的产物身份。

### 48.2 **源码追踪题**：在 `Cargo.lock` 中找出本仓实际解析的五个关键 crate 版本。

从 Cargo.lock 提取 flow-rs、flow-message、pplcore-rs、pplcore-std、mpp 的 version/source；与 Cargo.toml 范围和构建日志比对。锁文件是本地解析证据，不代表构建器一定复制并消费了它。

### 48.3 **实操题**：运行 `cargo tree -e features -i pplcore-std`，记录输出。

运行 cargo tree --locked -e features -i pplcore-std 并保存树，观察哪些上游依赖启用哪些 features。若同名多版本有歧义需指定 package@version；缺私有缓存应如实记录，不能声称 feature 已进镜像。

### 48.4 **故障诊断题**：改了 sibling `pplcore-rs` 但镜像没变，列出至少六条原因。

path/registry、lock、patch 范围、构建重解析、tag、YAML。

## 第 49 章

[返回本章练习](../chapters/part8/49-evidence-driven-debugging.md)

### 49.1 **概念题**：为什么 `server run failed` 不是根因？

server run failed 通常是启动器发现服务退出后的包装错误。先按时间找 server/runner 的首个因果错误及上下文，再对照模型、图、库和配置，不把最后的传输症状自动判为网络根因。

### 49.2 **源码追踪题**：在你自己的故障里，找到产物链的五个节点。

至少列 param/alarm 源、graph.py、生成 TOML、project/Dockerfile、镜像和最终 pplinf/runner，记录每一跳路径/哈希。真实故障可停在任一层，但定位结论必须有该层输入/消费者证据。

### 49.3 **实操题**：用 `find/rg` 找最新日志与首个错误。

用 find 按修改时间定位候选日志，结合任务 ID/运行时间确认本次日志，再 rg 首错上下文；保留完整日志避免只截最后 transport error。复现用 PIPESTATUS[0] 保存原命令状态，不能误取 tee 的 0。

### 49.4 **故障诊断题**：修改后结果不变，按产物链列出排查顺序。

按精确命令和环境→当前源码差异→生成图→打包输入/依赖→镜像 tag/digest→最终 pplinf 配置→远端进程排查。证实改动到了实际消费者后，再解释行为没有变化的业务原因。

## 第 50 章

[返回本章练习](../chapters/part8/50-launcher-vs-runner.md)

### 50.1 **概念题**：为什么 broken pipe 通常是后果？

broken pipe 表示向已关闭的管道/连接写入，常由服务更早退出引起。必须看完整时间线和对端日志；也可能是真实传输问题，不能脱离证据一律视为后果或一律归因网络。

### 50.2 **源码追踪题**：在 `pplinf` 中找到 `inference_output` 的日志布局。

在 pplinf config/inference 与 runner adapter 查 inference_output 如何创建和传递，逐级追日志下载及 server 日志文件名。记录 backend 差异，文中路径是布局示意，不能假定每个版本都有完全相同文件名。

### 50.3 **实操题**：对一个失败任务写四层记录。

按 R1 本地配置/文件、R2 调度拉取、R3 容器服务、R4 推理业务各填状态和证据。示例可写 R1/R2 已到、R3 missing field model_type、R4 未到；未到达不能记作失败业务或成功。

### 50.4 **故障诊断题**：容器 Pending，列出三条调度层检查。

在 R2 调度层检查资源/配额与节点约束、镜像拉取/认证、调度事件与 webhook。Pending 尚未进入模型执行阶段，不应修改阈值或 Filler；保存任务 ID 和调度器原因。

## 第 51 章

[返回本章练习](../chapters/part8/51-model-load-dynamic-library.md)

### 51.1 **概念题**：为什么 `unexpected key` 改 `param.json` 可能无效？

registry/镜像/结构体名；不是 JSON 本身。

### 51.2 **源码追踪题**：在 `Model::new` 中找到 `FillerRegistry::get`。

从实际节点 ty 定位相应 Model::new，再找 FillerRegistry::get 使用的最终 model_type。核对 registry 宏、module 与依赖/镜像，不能只改名字让反序列化过关却使用不兼容后处理。

### 51.3 **实操题**：对一个模型目录跑审计脚本。

审计一个完整模型目录，保存错误或通过以及检查范围；对缺文件、错哈希修复来源而非直接改声明值。通过后继续核对输出名称/形状、Filler 与阈值数值域，这些不由文件 MD5 证明。

### 51.4 **故障诊断题**：模型文件能打开但 panic，列出至少五条后处理检查。

Filler、输出名/格式、anchor、offset、batch 切片。

## 第 52 章

[返回本章练习](../chapters/part8/52-config-deserialization.md)

### 52.1 **概念题**：为什么 JSON 合法仍会 `missing field`？

JSON 语法合法只说明对象能解析，不保证字段名称、类型、嵌套与 Rust serde 结构一致。找到报错对应的反序列化结构、rename/default 规则和有效生成参数，再修源配置并重新生成。

### 52.2 **源码追踪题**：找到 `AlarmParamsConfigV2` 的字段定义。

在 pplcore-rs 中定位 AlarmParamsConfigV2 定义，抄录字段类型、serde rename/default 和嵌套结构，再对照失败 JSON 路径。可选字段与有默认值字段不同，不能凭样例推断所有字段都可省略。

### 52.3 **实操题**：渲染生成 TOML 并解析。

用已知明确变量渲染生成图再交 TOML 解析器；未知变量/复杂表达式必须交所属渲染器或失败。使用本书 trace_toml，成功仅说明通用语法和列明路径，仍需 MegFlow 编译器验证图类型。

### 52.4 **故障诊断题**：`missing field model_type`，列出五层检查。

param、生成器、生成 TOML、结构体、镜像版本。

## 第 53 章

[返回本章练习](../chapters/part8/53-no-alarm-vs-failure.md)

### 53.1 **概念题**：为什么零报警不能直接判运行失败？

A1—A3 可成功；A4 还需每张卡业务正负例符合预期。

### 53.2 **源码追踪题**：在 `general_alarm.rs` 中找到规则匹配条件。

在 general_alarm.rs 与动态规则入口找 event^^target 的匹配和过滤器配置选择，核对模型 category→平台 target 的映射。类名相同也可能 rule 未匹配，必须记录有效布控而非只看 schema 默认。

### 53.3 **实操题**：为一个零报警场景写七层检查记录。

按 D0 服务、D1 帧、D2 检测、D3 属性、D4 过滤、D5 规则、D6 输出逐项填证据。假设属性通过却无报警，应继续看 ROI/时序、事件目标、postprocess；未测层写未测，不写 0 成功。

### 53.4 **故障诊断题**：检测/属性都正常但零报警，列出过滤/布控/输出各三条检查。

过滤、event^^target、布控、postprocess、输出。

## 第 54 章

[返回本章练习](../chapters/part8/54-inference-artifact-dump.md)

### 54.1 **概念题**：为什么“目录没出现”不能证明 dump 未编译？

目录可能只在选择器命中、采样触发、数据同步/转图成功后才创建。先证实实际运行二进制含该路径，再查进程环境和初始化时机，最后定位 create_dir_all，不能由无目录断言未编译。

### 54.2 **源码追踪题**：在 `inference_dump.rs` 中找到 `from_env` 与 `create_dir_all`。

在实际消费 crate 的 inference_dump.rs 找 from_env 读取哪些开关及初始化时机，再沿 selector/采样/转换进入 create_dir_all。创建目录发生较晚时，目录不存在不能推导该模块未编译。

### 54.3 **实操题**：用 `strings` 检查一个库是否含 dump 字符串。

strings 搜索 PPLCORE_STD_DUMP 等标识只证明二进制存在相关字符串，可能是未执行分支。还需确认运行进程加载这份库、环境在初始化前生效并有选择器命中；不要把字符串存在写成 dump 已工作。

### 54.4 **故障诊断题**：dump 有 preprocess 无 result，列出三条配对检查。

核对预处理快照与结果是否使用同一帧/track/crop/batch slot 身份、后处理是否完成并生成结果、结果写入是否失败或被采样筛除。日志应关联样本 ID，不能仅按目录时间凑配对。

## 第 55 章

[返回本章练习](../chapters/part8/55-visualization-and-result-artifacts.md)

### 55.1 **概念题**：为什么 dump 黑图不能直接证明模型输入黑？

同步/内存/stride/颜色可能导致 dump 黑。

### 55.2 **源码追踪题**：找到预处理颜色/布局参数的来源。

从 param 的 preprocess/inputs 到生成 image_process 再到实际 ImageOp，记录 RGB/BGR、NCHW/NHWC、dtype、归一化和 NV12/stride。不要仅根据 PNG 颜色倒推模型输入，先核查转图路径本身。

### 55.3 **实操题**：为一张检测结果画框并标注坐标来源。

选择明确声明原图坐标系的框，按预处理缩放、padding、crop offset 做逆变换后画回可见图；核对两角、边界和图像尺寸。示例框若来自合成坐标需标教学；画出框不证明 anchor 解码正确。

### 55.4 **故障诊断题**：框整体偏移，列出坐标变换/ROI/stride 三类检查。

坐标变换查模型缩放与 padding 的逆映射，ROI 查裁剪偏移与归一化坐标，stride/布局查显示图和模型输入是否一致。先确认框来自哪个坐标系，再用已知点或边界用例定位。

## 第 56 章

[返回本章练习](../chapters/part8/56-glider-gallery-and-monitor-performance.md)

### 56.1 **概念题**：为什么同一帧可能有多张 dump 图？

多 track/crop/分支/实例；不是编码器重复。

### 56.2 **源码追踪题**：在 `inference_dump.rs` 中找到样本目录/清理逻辑。

在 inference_dump.rs 查 model/stream/frame/sample 索引、目录命名与清理策略，再核对 monitor 路由调用同一状态实例。按模型/帧有多 crop 是正常可能性，不能仅按文件名相似判断重复。

### 56.3 **实操题**：列出一个画廊慢的测量清单。

记录列表接口耗时、返回字节/条目数、扫描文件数、过滤耗时、缩略图尺寸和浏览器解码/渲染时间。分别测分页、缓存及缩略图，先定位慢在服务端还是前端，不直接加模型并行度解决画廊问题。

### 56.4 **故障诊断题**：监控列表为空但推理正常，列出共享状态/注册/过滤检查。

检查采集开关和模型是否实际执行、注册是否进入当前镜像、监控与推理是否引用同一个有效 crate/状态实例，以及页面筛选条件。推理正常不证明监控状态共享，单纯刷新页面无法修依赖重复实例。

## 第 57 章

[返回本章练习](../chapters/part9/57-platform-landscape.md)

### 57.1 **概念题**：为什么 `package.device="bw10"` 与 `param.json.device="BW10"` 可以同时存在？

package.device 是包工具/平台元数据，param.json.device 是模型与图构建契约，二者可采用不同大小写命名。必须分别追实际消费者和映射，不能为了字符串统一直接修改工作中的设备契约。

### 57.2 **源码追踪题**：在 `pplcore_template/utils.py` 中找到 BW10/MC40 的映射。

在 pplcore_template/utils.py 查 device 映射的输入大小写与后端字符串；同时核对当前解释器导入路径。checkout 有 BW10 分支不证明安装包也有，映射成功也不证明设备库已正确打包。

### 57.3 **实操题**：为本仓 BW10/MC40 各写五项平台事实。

每个平台记录宿主/目标架构、运行入口、模型框架、图生成、MPP/MMCV 库来源五项。BW10 是 x86_64 服务端 Glider 路径，MC40 是 aarch64 嵌入式；其他具体值必须来自当前 spec/param 与加载证据。

### 57.4 **故障诊断题**：`Unknown device BW10`，列出环境/模板/版本三条检查。

解释器/模板路径/版本；加 `megflow_compile`。

## 第 58 章

[返回本章练习](../chapters/part9/58-atlas-arm-cross-build.md)

### 58.1 **概念题**：为什么宿主编译的 build script 会污染 ARM 构建？

缓存中的宿主二进制在 ARM 构建镜像里执行，glibc 不匹配。

### 58.2 **源码追踪题**：在 `Cross.toml`/`.cargo/config.toml` 中找到 target/linker。

读取目标仓的 Cross.toml、.cargo/config.toml 和 spec 中 target/linker/基础镜像；没有文件则明确说明构建选项可能在生成 Dockerfile 中。区分运行在宿主的 build script 与目标库，不把 target 三元组当全部编译环境。

### 58.3 **实操题**：用 `file/readelf` 检查一个 ARM 库。

file 和 readelf -h 确认 AArch64、位数与动态链接信息，再看所需 GLIBC 版本及目标设备可用版本。目标库无法在 x86 宿主 ldd 正常解析不等于库坏，交叉环境需使用适配工具。

### 58.4 **故障诊断题**：ARM 镜像 RUN 失败，列出构建器/binfmt/基础镜像检查。

builder 平台、binfmt/QEMU、基础镜像架构。

## 第 59 章

[返回本章练习](../chapters/part9/59-bw10-adaptation.md)

### 59.1 **概念题**：为什么 `MAVC_INIT_CPU_IMAGE_POOL=1` 不能证明 CPU 解码？

只是额外池；解码设备由 dev_id/后端/挂载决定。

### 59.2 **源码追踪题**：在生成 TOML 中找出所有 `cloned` 与 `device`。

从图递归列出每个节点 cloned 和具体 device 路径，区分 detector/attribute/keypoint 与解码设备。值属于核查时工作区，HEAD 中骨骼 parallelism 可能不同，使用 diff 与哈希保留区别。

### 59.3 **实操题**：列出 BW10 从码流到模型输入的尺寸/布局链。

码流原始尺寸来自 ffprobe/stream info，解码请求来自 WIDTH/HEIGHT 与后端 dev_id，实际帧用 display/stride；模型输入来自各 param/preprocess。分别记录 CPU/DCU 内存和复制点，不能用 CPU image pool 推断 CPU 解码。

### 59.4 **故障诊断题**：BW10 黑图但结果有变化，列出解码/内存/stride/颜色检查。

分别检查实际解码后端/设备、输出内存所在 CPU/DCU 域及同步、可见尺寸与 stride、NV12/RGB/BGR 与 NCHW/NHWC 转图。结果有变化不证明 dump 正确，应把输入推理与观测路径独立核查。

## 第 60 章

[返回本章练习](../chapters/part9/60-mc-batch-lifecycle.md)

### 60.1 **概念题**：为什么删了 bs4 文件但保留 `batch_size=8` 是假契约？

如果生成图或 runtime batch 选择仍引用 bs4，删除该文件会形成缺载荷契约。batch_size=8 本身只表达容量，单独保留它未必错误；是否需要 bs4 由多模型路径与调度策略决定，必须全链核查。

### 60.2 **源码追踪题**：在 MC40 生成 TOML 中找到皮肤的 `model_path` 数组。

在 mc40/building_video_all.toml 查皮肤推理节点的 model_path 数组，列 bs1、bs2、bs4 与 convert_net 的 batch 声明及文件存在性。顶层 batch 是容量，必须保留各变体与 source/lock 的原子一致。

### 60.3 **实操题**：为一个模型写 batch 变体清单（文件/param/图/repacker）。

表中逐 batch 记录二进制路径/哈希、param.files、inputs 容量、模板 use_multi_model_path、生成图、软链接集合和 repacker 源/锁。增删一项需检查所有消费者，未请求的其他模型/调优参数保留。

### 60.4 **故障诊断题**：打包后运行时找不到 bs4 模型，列出四条一致性检查。

文件、param、生成图、repacker/镜像。

## 第 61 章

[返回本章练习](../chapters/part9/61-performance-metrics-and-tuning.md)

### 61.1 **概念题**：为什么 batch4 可能让单流延迟翻倍？

batch4 可能因凑批、超时和排队增加单流等待，即使单位样本推理更快，端到端延迟也会上升。需分开测等待时间、执行时间、吞吐和 p95，不能从 batch 数直接推导固定倍率。

### 61.2 **源码追踪题**：在 `timeout_scaler.rs`/`batching.rs` 中找到超时/批处理。

在 pplcore-rs-std 的 timeout_scaler.rs 和 batching.rs 找超时参数单位、等待触发与满批条件，再追节点传参。单流稀疏输入可能等不满批，吞吐改善不代表单帧延迟下降。

### 61.3 **实操题**：为一个性能问题写基线/测量/复测计划。

固定镜像、设备、输入帧率、并发、目标密度、阈值和 batch，预热后采样 p50/p95、吞吐、各阶段时间和内存。改一个变量、重启/重置累计监控再复测，数值/业务回归同时通过才解释性能收益。

### 61.4 **故障诊断题**：NPU 利用率低，列出六步检查。

FPS skip、共享检测顺序、batch 填充、后处理、队列、clone。

## 第 62 章

[返回本章练习](../chapters/part9/62-ax650n-nchw-postprocess.md)

### 62.1 **概念题**：为什么 `permuted_axes` 本身不是瓶颈？

在此 ndarray 路径中 permuted_axes 通常只修改维度和 stride 元数据，主要分配/拷贝来自后续标准布局物化。它仍会改变访问局部性，实际瓶颈要以分阶段计时确认，而不能只靠代码模式。

### 62.2 **源码追踪题**：在 `bw10_fire_detector.rs` 中找到 `as_standard_layout().to_owned()`。

在 bw10_fire_detector.rs 的 fill 找 layout 转换和 to_owned，确认输入输出格式及调用节点。该位置只证明存在潜在拷贝，必须证明实际 Filler 和分支执行后再说它是当前瓶颈。

### 62.3 **实操题**：为 `[1,3,2,2]` 写出 NMC 行序并写测试。

期望四行 [0,4,8]、[1,5,9]、[2,6,10]、[3,7,11]；测试多 batch、3D、维度错误、源对象共享与物化副本独立。Python 行序测试不能证明 ndarray 指针/stride 或真实性能，设备优化另测。

### 62.4 **诊断题**：优化后速度没变，列出“是否走优化分支/是否实际 Filler/是否仍有 D2H 拷贝”检查。

实际 Filler、output_format、分支、D2H/其他阶段。
