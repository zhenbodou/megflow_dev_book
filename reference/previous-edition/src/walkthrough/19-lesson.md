# 第19课 MMCV源码带读：从C入口追到回调结束

本节成品：对照真实头文件逐项记录所有权和关闭保证。

前置与起点：第15课；牢记教学ABI不能替代MMCV ABI。

## 先理解这一层

本地MMCV是MegFlow C SDK。先读common_struct.h和interface.h，再看Rust lib.rs导出，最后追stream、dispatcher、callback和convert。结构体字段、句柄合法性、输入生命周期和结果释放必须成对核对。

stream.rs::add_callback会持有pipeline并spawn接收循环，close调用pipeline.close。但这两点还不能证明release返回后回调已全部结束；需继续追任务句柄与dispatcher。任何“关流就是停止回调”的结论都应有等待路径或测试证据。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
python3 scripts/source_walk.py mmcv
python3 scripts/verify_course.py --group abi
```

把头文件中mmcv_init_framework、create_stream_handle、send_stream_frame、stream_flush、release_stream_handle及release_algorithm_result逐个对应到Rust函数。每个函数旁写三行：调用方可在何时释放输入？结果由谁释放？返回是否代表后台已完成？如果头文件没有说明，就标为待证而不是猜测。

按C sample走一帧：创建→设stream config→送帧→同步结果或callback→flush→释放stream→deinit。读Stream::send对pts/frame_id/fps的换算，查fps入口验证和时间单位，再讨论整数除法误差。

受控变更练习：在第15课教学SDK增加拒绝重复sequence的逻辑，返回独立错误码，确保C用户数据在排空后才销毁；先给C harness加断言再实现。真正修MMCV时复用这个实验方法，但必须依照真实头文件重写harness并在目标平台验证。

## 故意做错一次

发送成功但回调为0可能来自图未输出、接收路径未注册、提前释放或转换丢身份。

## 修复与验收

在pipeline recv前后和callback调用前后记录stream/sequence/计数，先确定结果消失的边界，再改对应层。不得用固定sleep当完成协议。


## 真实维护实验：C 回调与关流

```bash
./labs/mmcv-c-harness/run_lab.sh
```

起始 `callbacks=0, exit 1`，完成 `callbacks=1, exit 0`。它用复制的真实 MMCV 头文件编译 C 调用方，链接教学 stub；验证注册、`user_data`、`frame_id`、flush 交付与释放边界。它不是 `libmmcv_core.so`，不证明设备/图/模型。

## 对照真实源码与继续阅读

- [深入阅读第45章](../chapters/part7/45-mpp-ffi-and-backends.md)
- [深入阅读第46章](../chapters/part7/46-mmcv-and-avrs.md)
- [深入阅读第76章](../chapters/part11/76-mmcv-maintainer.md)
