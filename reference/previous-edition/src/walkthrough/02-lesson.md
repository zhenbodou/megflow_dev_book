# 第2课 Rust与C的最小入门：所有权决定能否安全送帧

本节成品：编译一个Rust程序，观察move，理解C借用指针。

前置与起点：完成第1课；这里先解释后续代码最必要的语言机制。

## 先理解这一层

Rust用`let`绑定变量，`mut`允许重新赋值。`Vec<u8>`拥有一段连续字节，移动Vec会转交释放责任；`&[u8]`只借用字节，不接管释放。`Result<T,E>`将成功和失败显式传递；`?`遇到Err就提前返回。`struct`定义数据，`trait`定义可替换行为。`Arc<T>`共享所有权，`Mutex<T>`保护并发访问，两者职责不同。

C指针只是地址。指针与长度必须同时有效；C结构体字段顺序、整数宽度和对齐构成ABI。Rust跨C边界用repr(C)和固定宽度整数，Vec/String不能直接当C结构体字段传出去。

下面的borrow函数接收切片；它读完返回，原来的Vec仍可使用。把`borrow(&bytes)`改成一个接收Vec的函数调用后，再使用bytes，就会得到move相关编译错误。编译器正在阻止“已经交给另一个所有者的内存仍被使用”。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。


```bash
cat > /tmp/my-algorithm-course/ownership.rs <<'RS'
fn borrow(bytes: &[u8]) -> u64 {
    bytes.iter().map(|b| u64::from(*b)).sum()
}
fn main() {
    let bytes = vec![1_u8, 2, 3];
    println!("sum={} len={}", borrow(&bytes), bytes.len());
}
RS
rustc --edition=2021 /tmp/my-algorithm-course/ownership.rs -o /tmp/my-algorithm-course/ownership
/tmp/my-algorithm-course/ownership
```

预期sum=6 len=3。读第15课FFI前，回到本课解释“同步调用返回后能否修改输入”和“异步任务是否仍借用输入”的区别。先用Vec复制建立正确生命周期，再讨论零拷贝。

## 故意做错一次

把函数参数改为`Vec<u8>`并去掉调用处的&，保留后面的bytes.len()；编译应拒绝。

## 修复与验收

恢复切片借用；如果异步任务必须在调用返回后继续使用数据，需要转移所有权、复制数据或建立持有资源的协议。不能只保存裸地址。

## 对照真实源码与继续阅读

- [深入阅读第4章](../chapters/part1/04-rust-foundations.md)
- [深入阅读第45章](../chapters/part7/45-mpp-ffi-and-backends.md)
