use crate::{Envelope, FlowError, GraphSpec, Registry, Resources};
use std::collections::HashMap;
use std::sync::Arc;
use tokio::{
    sync::{mpsc, watch},
    task::{JoinHandle, JoinSet},
};

pub struct Graph {
    spec: GraphSpec,
    registry: Registry,
    pub resources: Arc<Resources>,
}

pub struct RunningGraph {
    pub input: mpsc::Sender<Envelope<i64>>,
    pub output: mpsc::Receiver<Envelope<i64>>,
    pub completion: JoinHandle<Result<(), FlowError>>,
    pub cancel: watch::Sender<bool>,
}

impl Graph {
    pub fn new(spec: GraphSpec, registry: Registry) -> Result<Self, FlowError> {
        spec.validate()?;
        Ok(Self {
            spec,
            registry,
            resources: Arc::default(),
        })
    }

    pub fn start(self) -> Result<RunningGraph, FlowError> {
        // 先构造全部节点。未知类型/工厂错误不能留下半张已经运行的图。
        let mut actors = HashMap::new();
        for spec in &self.spec.nodes {
            actors.insert(
                spec.name.clone(),
                self.registry.create(spec, self.resources.clone())?,
            );
        }
        let mut senders = HashMap::new();
        let mut receivers = HashMap::new();
        for spec in &self.spec.nodes {
            let (tx, rx) = mpsc::channel(self.spec.capacity);
            senders.insert(spec.name.clone(), tx);
            receivers.insert(spec.name.clone(), rx);
        }
        let input = senders[&self.spec.entry].clone();
        let (result_tx, output) = mpsc::channel(self.spec.capacity);
        let (cancel, cancel_rx) = watch::channel(false);
        let mut jobs = JoinSet::new();
        for spec in &self.spec.nodes {
            let name = spec.name.clone();
            let mut actor = actors.remove(&name).unwrap();
            let mut rx = receivers.remove(&name).unwrap();
            let mut outputs: Vec<_> = self
                .spec
                .edges
                .iter()
                .filter(|edge| edge.from == name)
                .map(|edge| senders[&edge.to].clone())
                .collect();
            if name == self.spec.exit {
                outputs.push(result_tx.clone());
            }
            jobs.spawn(async move {
                while let Some(message) = rx.recv().await {
                    let mut message = actor
                        .process(message)
                        .await
                        .map_err(|error| FlowError(format!("节点 {name}: {error}")))?;
                    message.route.push(name.clone());
                    // 广播语义：每个下游获得一份；慢分支会背压当前节点。
                    for tx in &outputs {
                        tx.send(message.clone())
                            .await
                            .map_err(|_| FlowError(format!("节点 {name}: 下游关闭")))?;
                    }
                }
                Ok::<(), FlowError>(())
            });
        }
        // 很关键：不能让建图时的 sender 副本阻止 EOF 传播。
        drop(senders);
        drop(result_tx);
        let completion = tokio::spawn(supervise(jobs, cancel_rx));
        Ok(RunningGraph {
            input,
            output,
            completion,
            cancel,
        })
    }

    pub async fn run(self, values: Vec<i64>) -> Result<Vec<Envelope<i64>>, FlowError> {
        let RunningGraph {
            input,
            mut output,
            completion,
            cancel: _cancel,
        } = self.start()?;
        // 边发送边接收，避免两端有界通道形成等待环。
        let producer = tokio::spawn(async move {
            for (seq, value) in values.into_iter().enumerate() {
                input
                    .send(Envelope::new(seq as u64, value))
                    .await
                    .map_err(|_| FlowError("输入端关闭".into()))?;
            }
            Ok::<(), FlowError>(())
        });
        let mut results = Vec::new();
        while let Some(message) = output.recv().await {
            results.push(message);
        }
        let status = completion
            .await
            .map_err(|e| FlowError(format!("监督任务失败: {e}")))?;
        let produced = producer
            .await
            .map_err(|e| FlowError(format!("生产任务失败: {e}")))?;
        status?; // 优先返回节点的根因，避免被输入端关闭掩盖。
        produced?;
        Ok(results)
    }
}

async fn supervise(
    mut jobs: JoinSet<Result<(), FlowError>>,
    mut cancel: watch::Receiver<bool>,
) -> Result<(), FlowError> {
    // sender 全部释放本身不算取消，只认显式 true；防止 changed() 就绪空转。
    let mut cancel_open = true;
    let failure = loop {
        if jobs.is_empty() {
            return Ok(());
        }
        tokio::select! {
            biased;
            changed = cancel.changed(), if cancel_open => {
                match changed {
                    Ok(()) if *cancel.borrow() => break FlowError("图已取消".into()),
                    Ok(()) => {},
                    Err(_) => cancel_open = false,
                }
            }
            result = jobs.join_next() => {
                match result.unwrap() {
                    Ok(Ok(())) => {},
                    Ok(Err(error)) => break error,
                    Err(error) => break FlowError(format!("节点任务异常: {error}")),
                }
            }
        }
    };
    // 本教学版选择故障即取消：不保证故障发生后的缓存消息排空。
    jobs.abort_all();
    while jobs.join_next().await.is_some() {}
    Err(failure)
}
