use std::sync::mpsc::{sync_channel, Receiver, SyncSender};
use std::thread;

// 教学简化：先用 seq 演示消息元信息，真实 MegFlow 的 EnvelopeInfo 更丰富。
#[derive(Debug)]
struct Envelope<T> {
    seq: u64,
    data: T,
}

impl<T> Envelope<T> {
    fn map<U>(self, transform: impl FnOnce(T) -> U) -> Envelope<U> {
        Envelope {
            seq: self.seq,
            data: transform(self.data),
        }
    }
}

// 第一课先使用线程和标准库有界通道；后续替换成异步 Node/Actor。
fn source(output: SyncSender<Envelope<i32>>) {
    for value in 0..5 {
        output
            .send(Envelope {
                seq: value as u64,
                data: value,
            })
            .unwrap();
    }
    // 最后一个 sender 被释放后，下游会在读完缓冲区后退出。
}

fn double(input: Receiver<Envelope<i32>>, output: SyncSender<Envelope<i32>>) {
    for message in input {
        output.send(message.map(|value| value * 2)).unwrap();
    }
}

fn sink(input: Receiver<Envelope<i32>>) -> Vec<(u64, i32)> {
    input
        .into_iter()
        .map(|message| {
            println!("seq={}, result={}", message.seq, message.data);
            (message.seq, message.data)
        })
        .collect()
}

fn main() {
    // 容量为 2：缓冲区满时 send 阻塞，从而向上游传递背压。
    let (source_output, double_input) = sync_channel(2);
    let (double_output, sink_input) = sync_channel(2);

    let source_handle = thread::spawn(move || source(source_output));
    let double_handle = thread::spawn(move || double(double_input, double_output));
    let sink_handle = thread::spawn(move || sink(sink_input));

    source_handle.join().unwrap();
    double_handle.join().unwrap();
    let results = sink_handle.join().unwrap();
    assert_eq!(results, vec![(0, 0), (1, 2), (2, 4), (3, 6), (4, 8)]);
    println!("验证通过：消息完整、顺序正确、元信息保留，所有节点正常退出。");
}
