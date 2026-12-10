# 本次交付记录

日期：2026-12-10。新增内容位于原书的“从零实现 MegFlow 框架核心”篇，原有40章算法服务主线继续保留。

## 内容和边界

- 11章正文，以及学习入口和本页，共13个页面。
- 完整参考库、8个可运行示例、2份TOML图、11个契约测试。
- 书中直接嵌入实现文件，附运行命令、具体数据推导、失败原因、练习和参考答案。
- 真实源码路径/HEAD/实际文件SHA-256记在 `labs/runtime-core/source-map.json`。
- 实现范围是静态DAG核心；Python/C动态插件、动态/共享子图、真实设备推理等不在已验证实现范围内。

## 已执行的验证

在本机 Rust 1.96.0、mdBook 0.5.4 环境中，已完成：

1. cargo fmt 格式检查。
2. cargo test --offline --locked：11个契约测试通过。
3. 全部8个示例编译运行，内置断言通过。
4. mdbook build：完整原书及新增章节生成成功。
5. 新增HTML页面数量、源码include展开与本地文件链接检查。

测试没有启动真实MegFlow服务、读取设备模型或执行算法仓推理。已有Cargo配置同时存在config/config.toml的警告不影响本轮编译。

## 重现验证

在书根目录执行：

```bash
python3 scripts/verify_runtime_core.py
```

原始输出保存于 `labs/runtime-core/verification.log`。日志记录的是暂存目录中的真实验证结果。父目录写入尚未完成，因此不声称已在最终目录验证。安装脚本会在成功写入后重新运行全部检查。

## 预览

```bash
cd /data/algorithm_warehouse/megflow-framework-from-scratch-book
mdbook serve --hostname 127.0.0.1 --port 3000
```

浏览器打开 http://127.0.0.1:3000 ，左侧目录最上方就是新增实战篇。

## 目标目录写入过程记录

父目录 `/data/algorithm_warehouse` 超出本次沙箱可写范围。已申请工具权限审核，但审核服务返回 `404 unknown model: codex-auto-review`，写入操作没有执行；这不是代码检查失败，也不是对操作安全性的否定。

完整可预览成果保留在 `/tmp/megflow-book-work`。在本机终端运行下面脚本，可将新增篇章和代码写入原书并执行最终验证；脚本先检查原书是否在准备后被修改，避免覆盖并发改动。

```bash
python3 /tmp/install_megflow_runtime_book.py
```

## 安装后验证脚本修复

用户在本机执行安装脚本后，源码和篇章已写入目标目录。代码测试和8个示例均通过，但最后检查共用book目录时曾报favicon缺失；随后只读复查时该文件及全部链接都已存在。不能据此认定实现代码有问题，也没有足够证据认定是哪一个并发进程造成。

验证脚本已改为在独立临时目录执行mdbook构建及链接检查，检查通过后再刷新普通book预览目录。安装脚本也已支持安全重试：文件相同则跳过，已知旧版验证脚本可升级，其他未知改动会停止并提示，避免覆盖用户修改。最新结果以 verification.log 为准。
