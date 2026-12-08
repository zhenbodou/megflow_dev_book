//! A bounded linear graph, not a compatible implementation of MegFlow's DAG ABI.
use std::{
    collections::{HashMap, HashSet},
    sync::mpsc::{sync_channel, Receiver, SyncSender},
    thread::{self, JoinHandle},
};
#[derive(Clone, Debug, PartialEq)]
pub struct Context {
    pub request_id: u64,
    pub stream: String,
    pub sequence: u64,
    pub pts_ms: u64,
}
pub struct Envelope<T> {
    pub context: Context,
    pub data: T,
    pub error: Option<String>,
    pub trace: Vec<String>,
}
impl<T> Envelope<T> {
    pub fn new(context: Context, data: T) -> Self {
        Self {
            context,
            data,
            error: None,
            trace: vec![],
        }
    }
}
pub type Handler<T> = Box<dyn FnMut(&mut T) -> Result<(), String> + Send>;
pub type Factory<T> = fn() -> Handler<T>;
pub type Registry<T> = HashMap<String, Factory<T>>;
#[derive(Debug)]
pub struct NodeSpec {
    pub name: String,
    pub kind: String,
}
pub fn parse(source: &str) -> Result<Vec<NodeSpec>, String> {
    let mut names = HashSet::new();
    let mut nodes = vec![];
    for line in source
        .lines()
        .map(str::trim)
        .filter(|s| !s.is_empty() && !s.starts_with('#'))
    {
        let (name, kind) = line.split_once(':').ok_or("expected name:type")?;
        if name.is_empty()
            || kind.is_empty()
            || kind.contains(':')
            || !names.insert(name.to_string())
        {
            return Err("invalid/duplicate node".into());
        }
        nodes.push(NodeSpec {
            name: name.into(),
            kind: kind.into(),
        });
    }
    if nodes.is_empty() {
        return Err("empty graph".into());
    }
    Ok(nodes)
}
pub struct Runtime<T> {
    pub input: SyncSender<Envelope<T>>,
    pub output: Receiver<Envelope<T>>,
    pub workers: Vec<JoinHandle<()>>,
}
pub fn start<T: Send + 'static>(
    spec: &[NodeSpec],
    registry: &Registry<T>,
    capacity: usize,
) -> Result<Runtime<T>, String> {
    if capacity == 0 {
        return Err("teaching runtime requires capacity>0".into());
    }
    if spec.is_empty() {
        return Err("empty graph".into());
    }
    // Resolve every constructor BEFORE spawning; constructor failure cannot strand a half-graph.
    let handlers = spec
        .iter()
        .map(|s| {
            registry
                .get(&s.kind)
                .map(|f| (s.name.clone(), f()))
                .ok_or(format!("unknown node {}", s.kind))
        })
        .collect::<Result<Vec<_>, _>>()?;
    let (input, mut previous) = sync_channel::<Envelope<T>>(capacity);
    let mut workers = vec![];
    for (name, mut handler) in handlers {
        let (tx, rx) = sync_channel(capacity);
        let upstream = previous;
        workers.push(thread::spawn(move || {
            for mut envelope in upstream {
                if envelope.error.is_none() {
                    if let Err(e) = handler(&mut envelope.data) {
                        envelope.error = Some(format!("{name}: {e}"));
                    }
                }
                envelope.trace.push(name.clone());
                if tx.send(envelope).is_err() {
                    break;
                }
            }
        }));
        previous = rx;
    }
    Ok(Runtime {
        input,
        output: previous,
        workers,
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    fn plus() -> Handler<i64> {
        Box::new(|v| {
            *v = v.checked_add(1).ok_or("overflow")?;
            Ok(())
        })
    }
    fn context() -> Context {
        Context {
            request_id: 1,
            stream: "a".into(),
            sequence: 0,
            pts_ms: 0,
        }
    }
    #[test]
    fn graph_order_and_close() {
        let r = Registry::from([("plus".into(), plus as Factory<i64>)]);
        let rt = start(&parse("a:plus\nb:plus").unwrap(), &r, 1).unwrap();
        rt.input.send(Envelope::new(context(), 3)).unwrap();
        drop(rt.input);
        let o: Vec<_> = rt.output.iter().collect();
        assert_eq!(o[0].data, 5);
        assert_eq!(o[0].trace, vec!["a", "b"]);
        for h in rt.workers {
            h.join().unwrap()
        }
    }
    #[test]
    fn unknown_type() {
        let r = Registry::<i64>::new();
        assert!(start(&parse("a:missing").unwrap(), &r, 1).is_err())
    }
    #[test]
    fn bad_graph() {
        assert!(parse("a:x\na:y").is_err());
        assert!(parse("bad").is_err());
        assert!(parse("").is_err())
    }
    #[test]
    fn node_error_keeps_identity() {
        let r = Registry::from([("plus".into(), plus as Factory<i64>)]);
        let rt = start(&parse("a:plus\nb:plus").unwrap(), &r, 1).unwrap();
        rt.input.send(Envelope::new(context(), i64::MAX)).unwrap();
        drop(rt.input);
        let o = rt.output.recv().unwrap();
        assert!(o.error.unwrap().contains("overflow"));
        assert_eq!(o.context.request_id, 1);
        for h in rt.workers {
            h.join().unwrap()
        }
    }
    #[test]
    fn bounded_edge() {
        use std::sync::mpsc::TrySendError;
        let (tx, rx) = sync_channel(1);
        tx.send(1).unwrap();
        assert_eq!(tx.try_send(2), Err(TrySendError::Full(2)));
        assert_eq!(rx.recv().unwrap(), 1)
    }
}
