//! Teaching linear graph: typed messages, registry, bounded edges, close and errors.
use std::{collections::HashMap, sync::mpsc::sync_channel, thread};
#[derive(Clone, Debug, PartialEq)]
pub struct Message { pub stream: u32, pub sequence: u64, pub value: i64 }
type Packet = Result<Message, String>;
type Node = fn(Message) -> Packet;
fn double(mut m: Message) -> Packet {
    m.value = m.value.checked_mul(2).ok_or("value overflow")?;
    Ok(m)
}
fn increment(mut m: Message) -> Packet {
    m.value = m.value.checked_add(1).ok_or("value overflow")?;
    Ok(m)
}
pub fn run(input: Vec<Message>, graph: &[&str], capacity: usize) -> Result<Vec<Message>, String> {
    if capacity == 0 { return Err("capacity must be positive in this teaching graph".into()); }
    let registry: HashMap<&str, Node> = HashMap::from([("double", double as Node), ("increment", increment as Node)]);
    // Validate whole graph before creating workers: invalid config cannot leave a partial runtime.
    let operations: Vec<Node> = graph.iter().map(|n| registry.get(n).copied().ok_or(format!("unknown node: {n}"))).collect::<Result<_,_>>()?;
    let (source_tx, mut previous_rx) = sync_channel::<Packet>(capacity);
    let mut handles = vec![thread::spawn(move || {
        for m in input { if source_tx.send(Ok(m)).is_err() { break; } }
        // Sender dropped -> downstream recv iteration ends after draining queued packets.
    })];
    for operation in operations {
        let (tx, rx) = sync_channel(capacity);
        let upstream = previous_rx;
        handles.push(thread::spawn(move || {
            for packet in upstream {
                if tx.send(packet.and_then(operation)).is_err() { break; }
            }
        }));
        previous_rx = rx;
    }
    let mut output=Vec::new(); let mut failure=None;
    for packet in previous_rx {
        match packet { Ok(m)=>output.push(m), Err(e)=>{failure.get_or_insert(e);} }
    }
    for handle in handles {
        if handle.join().is_err() { failure.get_or_insert("worker panicked".into()); }
    }
    failure.map_or(Ok(output),Err)
}
fn main() {
    let graph=std::env::args().nth(1).unwrap_or("double,increment".into());
    let input=(0..4).map(|i|Message{stream:7,sequence:i,value:i as i64}).collect();
    match run(input,&graph.split(',').collect::<Vec<_>>(),1) {
        Ok(out)=>for m in out { println!("stream={} seq={} value={}",m.stream,m.sequence,m.value); },
        Err(e)=>{eprintln!("{e}");std::process::exit(1);}
    }
}
#[cfg(test)] mod tests {
    use super::*;
    fn m(v:i64)->Message{Message{stream:1,sequence:9,value:v}}
    #[test] fn order_and_identity(){let o=run(vec![m(2),m(3)], &["double","increment"],1).unwrap();assert_eq!(o,vec![m(5),m(7)]);}
    #[test] fn invalid_registry(){assert!(run(vec![],&["missing"],1).unwrap_err().contains("unknown"));}
    #[test] fn overflow_propagates(){assert_eq!(run(vec![m(i64::MAX)],&["double"],1).unwrap_err(),"value overflow");}
    #[test] fn empty_closes(){assert!(run(vec![],&["double"],1).unwrap().is_empty());}
    #[test] fn zero_rejected(){assert!(run(vec![],&[],0).is_err());}
    #[test] fn backpressure(){use std::sync::mpsc::TrySendError;let(tx,rx)=sync_channel(1);tx.send(1).unwrap();assert_eq!(tx.try_send(2),Err(TrySendError::Full(2)));assert_eq!(rx.recv().unwrap(),1);tx.send(2).unwrap();drop(tx);assert_eq!(rx.recv().unwrap(),2);assert!(rx.recv().is_err());}
}
