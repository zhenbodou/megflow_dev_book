/// 教学版消息：seq 用于业务身份，route 记录实际经过的节点。
/// 这两个字段不是对真实 EnvelopeInfo 字段的一比一复制。
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Envelope<T> {
    pub seq: u64,
    pub data: T,
    pub route: Vec<String>,
}

impl<T> Envelope<T> {
    pub fn new(seq: u64, data: T) -> Self {
        Self {
            seq,
            data,
            route: Vec::new(),
        }
    }

    pub fn map<U>(self, f: impl FnOnce(T) -> U) -> Envelope<U> {
        Envelope {
            seq: self.seq,
            data: f(self.data),
            route: self.route,
        }
    }
}
