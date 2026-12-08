# 附录 J 后续维护说明

> 本书是“源码快照 + 可复现实验”的教程，不是一次性文档。源码、版本、平台都会漂移；维护的目标是让每个结论仍可复核。

## J.1 维护触发条件

- 主线仓 HEAD/工作区变化；
- `Cargo.lock`/镜像依赖版本变化；
- 图生成器/报警配置/模型 `param.json` 变化；
- `pplcore-rs`/`pplcore-std`/`pplcore-template` 版本变化；
- `pplpack`/`pplinf`/Glider/AVRS/MMCV 行为变化；
- 新增平台/卡片/过滤器；
- 本书验证脚本失败；
- 读者报告“步骤缺失/结论不符”。

## J.2 更新流程

```text
1. 记录新的核查日期、HEAD、工作区状态
2. 重跑主线仓静态检查
3. 重跑 scripts/check_sources.py
4. 更新版本表/源码索引
5. 更新受影响章节的证据块
6. 更新覆盖矩阵（新增参考/主题）
7. 重跑 Lab 与脚本
8. mdbook build
9. 更新附录 I 验证记录
10. 检查绝对路径/凭据/旧 tag
```

## J.3 版本更新清单

```text
[ ] Cargo.toml / Cargo.lock
[ ] 镜像构建日志的实际 crate 版本
[ ] pplcore-template/setup.py
[ ] pplpack/pplinf/aissdk/setup.py
[ ] glider-service workspace 版本
[ ] mpp-dev/megsdk-mpp/mmcv/avrs 版本
[ ] 主线仓 docs/bw10-development.md
[ ] dist 镜像 tag 与 tests YAML
```

## J.4 新增章节

1. 在 `src/chapters/partN/` 创建 `.md`；
2. 在 `src/SUMMARY.md` 加链接；
3. 在 `meta/coverage-matrix.json` 的 `required_topics` 或 `references` 中登记；
4. 加证据块（仓库/相对路径/符号/等级）；
5. 如有 Lab，在 `labs/` 加测试并在 `scripts/run_labs.py` 注册；
6. 跑 `check_book.py` + `mdbook build`。

## J.5 删除/合并章节

- 先更新 SUMMARY；
- 再更新覆盖矩阵的所有引用；
- 检查交叉链接；
- 保留历史版本时可加重定向/说明，不留下死链。

## J.6 源码漂移处理

- 行号会变；本书只把行号当辅助。
- 符号/文件重命名时，更新 `check_sources.py` 的锚点。
- 参考仓缺失时，脚本报告 SKIP；不要把它改成“通过”。
- 没有 Git 信息的目录，记录包版本/哈希，不编造提交。

## J.7 证据等级

新增结论必须标：

```text
源码已证实 / 文档记录 / 根据证据推断 / 尚未验证
```

- 不能把 README 当运行事实。
- 不能把本地锁文件当镜像事实。
- 不能把模拟结果当设备结果。
- 不能把旧 tag 的测试结果当新镜像结果。

## J.8 敏感信息

- 不写 token/access key/secret/Authorization。
- AIS/S3 URL 可保留模型/revision 标识；凭据参数必须删除。
- 不写私有仓库的完整认证 URL。
- 截图/日志中的用户数据要脱敏。

## J.9 验证脚本维护

```bash
python3 scripts/check_book.py
python3 scripts/run_labs.py
python3 scripts/check_sources.py
mdbook build
```

- `check_book.py` 检查导航/链接/章节/覆盖；
- `run_labs.py` 跑教学模拟/性能视图/模型审计；
- `check_sources.py` 检查源码锚点；
- `mdbook build` 检查渲染。

新增检查要针对**有意义的不变量**，不要复制实现逻辑来凑数量。

## J.10 交付记录模板

```markdown
## 更新记录 YYYY-MM-DD

- 主线仓：HEAD / 工作区状态
- 参考仓：版本/HEAD
- 改动章节：
- 新增/删除覆盖：
- 执行的命令：
- 结果：
- 未验证：
- 影响：
```

## J.11 读者反馈处理

1. 先复现读者的命令/环境/版本。
2. 判断是文档缺步骤、源码漂移、还是读者环境问题。
3. 修文档时补“前置条件/输入/输出/失败检查”。
4. 不把“读者环境错”写成“文档错”，也不反之。
5. 更新验证记录。

## J.12 本书的边界

- 不修改业务仓；
- 不自动打包/部署/设备推理；
- 不伪造结果；
- 不把未执行步骤写成已执行；
- 不把模拟/静态检查当设备验收。

维护者应继续保持这三条分离：**教程完成度、实验执行度、设备验收度。**

## 复审新增的维护入口

- 章节练习改动后同步 meta/exercise-solutions.json 与附录 L，避免答案与题号漂移。
- 修改完整示例后同时运行对应语言测试和 include/HTML 检查。
- 变更主线案例先更新附录 N、源码指纹及关键章节，不要只给历史状态加一句免责声明。
- check_current_case.py 只读取已有产物；已有文件缺失要记录，不创建假日志或空用例凑通过。
- mdBook 0.5.4 对 include 读失败可能仍输出 HTML；因此必须同时运行 check_book.py 检查 include 文件，不能仅凭构建退出 0 判完整。
