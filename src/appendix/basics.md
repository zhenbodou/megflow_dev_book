# 随用基础：终端、Rust、异步与C指针

本附录在正文第一次遇到相应符号时查询，不必先背完整语法。所有命令在书根目录执行；不要在业务仓直接改教学源码。

## 路径和进程

`pwd`显示当前目录，`cd`切换；`/tmp/my-road`是绝对路径，`mini-flow/src/lib.rs`相对于当前目录。`cargo test --manifest-path /tmp/my-road/Cargo.toml -p mini-flow`中cargo是程序、test是子命令，后面的参数指定清单与包。复制命令时不复制提示符`$`。

一个进程失败会给非零退出码；命令成功只能证明所检查的行为完成。stderr不等于失败，编译器的warning也写stderr。Rust报错先找第一个error、文件行号与原因，再看后续连带错误。

## 从一个完整小程序拆语法

```rust
fn sum(bytes: &[u8]) -> u64 {
    bytes.iter().map(|b| u64::from(*b)).sum()
}
fn main() {
    let bytes = vec![1_u8, 2, 3];
    assert_eq!(sum(&bytes), 6);
    println!("len={}", bytes.len());
}
```

fn定义函数，括号内是参数名和类型，箭头后是返回类型。u8是8位无符号字节，u64是64位无符号整数。Vec拥有动态数组；`&[u8]`借用一段字节，不负责释放；sum执行完后bytes仍可用。最后一个不加分号的表达式是返回值。`|b|`是匿名函数，`*b`读出借用的值，iter/map/sum依次遍历、映射、求和。

写到`/tmp/first.rs`，执行`rustc --edition=2021 /tmp/first.rs -o /tmp/first`再运行`/tmp/first`，输出len=3。把sum改成接收`Vec<u8>`并去掉调用处&，保留后面的bytes.len，观察move错误。恢复借用，或者明确承认转移所有权之后不再使用原值。

## struct、impl、泛型与trait

struct定义字段，impl为它加方法；`self`拥有对象，`&self`只读借用，`&mut self`独占可变借用。`mut`允许修改变量。`pub`决定可见性。`Self`指当前实现的类型，和运行时变量self不同。

`Envelope<T>`里的T表示任意满足约束的正文类型，不是运行时自动识别所有类型。`trait Node`定义可执行方法集合；`impl Node for MyNode`把具体类型接到接口。`Box<dyn Node>`在堆上保存某种具体节点，并通过共同接口调用。不要把trait定义直接当对象实例。

`#[derive(Clone, Debug)]`在编译时生成clone和调试格式化实现；clone是否复制底层大内存取决于类型，Arc.clone主要增加引用计数。`#[test]`把函数作为测试，`#[cfg(test)]`只在测试构建时包含模块。assert/assert_eq失败会让测试失败，不是编译期证明所有情况。

## Option、Result、match和问号

`Option<T>`是Some(T)或None；`Result<T,E>`是Ok(T)或Err(E)。`?`在Err时提前返回当前函数，将错误交给上层。unwrap遇None/Err会panic，生产输入错误应优先显式返回。

```rust
fn positive(v: i64) -> Result<i64, String> {
    if v <= 0 { return Err("must be positive".into()); }
    Ok(v)
}
```

给0和1各写测试。理解“0个检测的Ok结果”和“Err模型执行失败”为什么不同。`if let Some(x)=value`只处理存在分支；match覆盖不同形态。`ok_or`把缺值转换为解释性错误。

## 所有权、Arc、Mutex与线程

move闭包把捕获变量交给线程；不是任意复制整个环境。Send约束值能跨线程转移，Sync约束共享引用能安全跨线程使用。Arc共享所有权，Mutex保护可变访问，两者不能互相代替。

持MutexGuard时访问受保护数据，离开作用域drop guard释放锁。不要持锁等待需要同一锁的任务完成。`thread::spawn`返回JoinHandle，join等待完成；drop发送者让接收者感知结束，但不自动等待所有回调结束。

真实项目使用Future/await。Future保存尚未完成计算的状态，await允许调度其他工作；跨await仍活着的guard会进入Future，可能使其不满足Send。把必须的快照在锁内取出，在明确词法作用域结束后再await。配套labs/framework-rust中有应通过和应被编译器拒绝的真实例子。

## 容器和索引

`HashMap<K,V>`按键查，`Vec<T>`按下标查。HashMap内部顺序不能当输入顺序；并发结果需要显式request/sample身份。usize用于本机数组长度和索引，跨C协议应按头文件定义宽度。浮点NaN不遵循一般大小关系，分数/坐标进入排序和过滤前要检查is_finite。

`a..b`不包含b，`a..=b`包含b。本书半开框右下不包含，面积计算与像素遍历必须一致。`checked_add/checked_mul`溢出返回None，用ok_or转换为错误；不要让整数溢出悄悄改变时间或内存大小。

## C ABI的四个问题

指针是地址，必须同时知道可读长度、谁拥有内存、活到什么时候、谁释放。repr(C)固定Rust字段按C ABI排列；Vec/String内部结构不能直接导出给C。回调提供的结果地址可能只在当前调用内有效，若要以后使用，须按协议复制或接管。

本书C/Rust实验的handle控制调用是顺序的，禁止回调内flush/release，release只能一次。NULL检测不能让悬空非空指针安全。真实MMCV支持什么，必须从其头文件与实现追踪确认。
