# 第15课 真实C调用Rust动态库：复制、回调、flush与release

本节成品：编译.so和C客户端，证明输入复制及回调排空。

前置与起点：第2、13—14课；本课ABI是新建教学ABI，不是MMCV。

## 先理解这一层

C持有opaque Session*，不能访问内部Rust布局。lesson_send在返回前复制输入；worker持有Vec直到回调完成。回调里的ResultRecord指针只在调用期间有效，C不能保存它。user_data由C拥有，必须活到flush/release返回。

本例采用严格契约：同一handle的控制调用由一个线程顺序执行；callback只消费结果，不能从回调内部调用flush/release；release只能调用一次，之后旧地址不再有效。NULL检测不能证明任意非空指针有效，也不能允许重复release。真实SDK若允许并发/重入，需要更复杂的handle注册、引用和关流协议。

有界队列满返回1，调用方必须按协议重试或丢帧，不要忙等重试。0是接受成功，-1非法参数，-2已关闭，-3worker失败。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

先读头文件字段，再读Rust导出，再读C回调。
```c
{{#include ../../labs/c-abi/sdk.h}}
```

```rust
{{#include ../../labs/c-abi/sdk.rs}}
```

```c
{{#include ../../labs/c-abi/client.c}}
```

```bash
rustc --edition=2021 --crate-type cdylib labs/c-abi/sdk.rs -o /tmp/my-algorithm-course/liblesson.so
cc -std=c11 -Wall -Wextra -Werror labs/c-abi/client.c -L/tmp/my-algorithm-course -llesson -Wl,-rpath,/tmp/my-algorithm-course -o /tmp/my-algorithm-course/c-client
/tmp/my-algorithm-course/c-client
```

预期copied input; callback drained; count=1; closed send rejected。客户端送入1,2,3后立即把首字节改99；结果仍为6，证明复制语义。flush等待join之后再读count，避免C数据竞争。

## 故意做错一次

若把复制Vec改成借用裸地址，调用方修改或释放后worker可能读错值甚至崩溃；不要运行这种未定义行为来“验证安全”。

## 修复与验收

保留拥有所有权的输入副本。复杂SDK中如果要零拷贝，必须让释放协议在异步消费结束后发生，并设计可验证的并发契约。

## 对照真实源码与继续阅读

- [深入阅读第45章](../chapters/part7/45-mpp-ffi-and-backends.md)
- [深入阅读第46章](../chapters/part7/46-mmcv-and-avrs.md)
- [深入阅读第76章](../chapters/part11/76-mmcv-maintainer.md)
