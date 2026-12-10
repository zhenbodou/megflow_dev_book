use crate::{Envelope, FlowError};
use std::collections::BTreeMap;

/// 仅用于每个 seq 恰好一条消息的流；广播后的重复 seq 不满足该契约。
pub struct Reorder<T> {
    next: u64,
    max_pending: usize,
    pending: BTreeMap<u64, Envelope<T>>,
}

impl<T> Reorder<T> {
    pub fn new(max_pending: usize) -> Self {
        Self {
            next: 0,
            max_pending,
            pending: BTreeMap::new(),
        }
    }

    pub fn push(&mut self, message: Envelope<T>) -> Result<Vec<Envelope<T>>, FlowError> {
        if message.seq < self.next || self.pending.contains_key(&message.seq) {
            return Err(FlowError("重排收到重复或过期序号".into()));
        }
        if message.seq != self.next && self.pending.len() >= self.max_pending {
            return Err(FlowError("重排缓冲区达到上限".into()));
        }
        // next 必须可递增；教程保留 u64::MAX，不接收这个序号。
        if message.seq == u64::MAX {
            return Err(FlowError("重排序号超出范围".into()));
        }
        self.pending.insert(message.seq, message);
        let mut ready = Vec::new();
        while let Some(message) = self.pending.remove(&self.next) {
            ready.push(message);
            self.next += 1;
        }
        Ok(ready)
    }

    pub fn finish(self) -> Result<(), FlowError> {
        if self.pending.is_empty() {
            Ok(())
        } else {
            Err(FlowError(format!("流结束但缺少序号 {}", self.next)))
        }
    }
}
