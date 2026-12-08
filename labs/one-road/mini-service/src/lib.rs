//! In-process typed ingress, not Glider gRPC/wire compatibility.
use mini_flow::{Context, Envelope, Runtime};
use mini_vision::{decode_png, Frame};
use std::{
    collections::HashMap,
    sync::{
        atomic::{AtomicU64, Ordering},
        Arc, Mutex,
    },
    thread::JoinHandle,
};
#[derive(Clone)]
pub struct Request {
    pub stream: String,
    pub sequence: u64,
    pub pts_ms: u64,
    pub png: Vec<u8>,
}
type Pending = Arc<Mutex<HashMap<u64, (String, u64)>>>;
pub struct Ingress<T> {
    input: std::sync::mpsc::SyncSender<Envelope<T>>,
    pending: Pending,
    next: Arc<AtomicU64>,
    pack: fn(Frame) -> T,
}
pub struct Egress<T> {
    output: std::sync::mpsc::Receiver<Envelope<T>>,
    pending: Pending,
    workers: Vec<JoinHandle<()>>,
}
pub fn connect<T: Send + 'static>(rt: Runtime<T>, pack: fn(Frame) -> T) -> (Ingress<T>, Egress<T>) {
    let pending = Pending::default();
    (
        Ingress {
            input: rt.input,
            pending: pending.clone(),
            next: Arc::new(AtomicU64::new(1)),
            pack,
        },
        Egress {
            output: rt.output,
            pending,
            workers: rt.workers,
        },
    )
}
impl<T: Send + 'static> Ingress<T> {
    pub fn submit(&self, r: Request) -> Result<u64, String> {
        if r.stream.is_empty() {
            return Err("stream required".into());
        }
        // Decode occurs BEFORE graph submission, as in the real image stream path.
        let frame = decode_png(&r.png, r.stream.clone(), r.sequence, r.pts_ms)?;
        let id = self.next.fetch_add(1, Ordering::Relaxed);
        self.pending
            .lock()
            .unwrap()
            .insert(id, (r.stream.clone(), r.sequence));
        let context = Context {
            request_id: id,
            stream: r.stream,
            sequence: r.sequence,
            pts_ms: r.pts_ms,
        };
        if self
            .input
            .send(Envelope::new(context, (self.pack)(frame)))
            .is_err()
        {
            self.pending.lock().unwrap().remove(&id);
            return Err("graph closed".into());
        }
        Ok(id)
    }
    pub fn outstanding(&self) -> usize {
        self.pending.lock().unwrap().len()
    }
}
impl<T> Egress<T> {
    pub fn collect(self) -> Result<Vec<Envelope<T>>, String> {
        let mut out = vec![];
        let mut error = None;
        for message in self.output {
            let key = self
                .pending
                .lock()
                .unwrap()
                .remove(&message.context.request_id);
            if key != Some((message.context.stream.clone(), message.context.sequence)) {
                error = Some("response identity mismatch".to_string())
            }
            out.push(message);
        }
        for worker in self.workers {
            if worker.join().is_err() {
                error = Some("worker panic".into())
            }
        }
        if !self.pending.lock().unwrap().is_empty() {
            error = Some("unresolved requests".into())
        }
        error.map_or(Ok(out), Err)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use mini_flow::{parse, start, Factory, Handler, Registry};
    use mini_vision::{fixture, png};
    fn pass() -> Handler<Frame> {
        Box::new(|_| Ok(()))
    }
    fn frame(f: Frame) -> Frame {
        f
    }
    #[test]
    fn real_decode_and_dispatch() {
        let registry = Registry::from([("pass".into(), pass as Factory<Frame>)]);
        let rt = start(&parse("n:pass").unwrap(), &registry, 1).unwrap();
        let (input, output) = connect(rt, frame);
        let png = png(&fixture(2, "a")).unwrap();
        let sender = std::thread::spawn(move || {
            for stream in ["a", "b"] {
                input
                    .submit(Request {
                        stream: stream.into(),
                        sequence: 2,
                        pts_ms: 500,
                        png: png.clone(),
                    })
                    .unwrap();
            }
        });
        let out = output.collect().unwrap();
        sender.join().unwrap();
        assert_eq!(out.len(), 2);
        assert_ne!(out[0].context.request_id, out[1].context.request_id);
        assert_eq!(out[0].data.rgb, out[1].data.rgb)
    }
    #[test]
    fn decode_error_has_no_pending_request() {
        let registry = Registry::from([("pass".into(), pass as Factory<Frame>)]);
        let (input, output) = connect(
            start(&parse("n:pass").unwrap(), &registry, 1).unwrap(),
            frame,
        );
        assert!(input
            .submit(Request {
                stream: "a".into(),
                sequence: 0,
                pts_ms: 0,
                png: vec![]
            })
            .is_err());
        assert_eq!(input.outstanding(), 0);
        drop(input);
        assert!(output.collect().unwrap().is_empty())
    }
}
