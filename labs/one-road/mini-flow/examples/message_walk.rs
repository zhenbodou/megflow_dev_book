use mini_flow::{parse, start, Context, Envelope, Factory, Handler, Registry};

fn plus_one() -> Handler<i64> {
    Box::new(|value| {
        *value = value.checked_add(1).ok_or("overflow")?;
        Ok(())
    })
}
fn main() {
    let registry = Registry::from([("Plus".into(), plus_one as Factory<i64>)]);
    let graph = parse("first:Plus\nsecond:Plus").expect("valid graph");
    let runtime = start(&graph, &registry, 1).expect("registered nodes");
    let identity = Context {
        request_id: 17,
        stream: "camera-a".into(),
        sequence: 2,
        pts_ms: 500,
    };
    runtime
        .input
        .send(Envelope::new(identity.clone(), 3))
        .unwrap();
    // Closing the last input sender lets the workers finish after pending work.
    drop(runtime.input);
    let result = runtime.output.recv().unwrap();
    assert_eq!(result.context, identity);
    assert_eq!(result.data, 5);
    assert_eq!(result.trace, ["first", "second"]);
    assert!(result.error.is_none());
    assert!(runtime.output.recv().is_err());
    for worker in runtime.workers {
        worker.join().unwrap();
    }
    println!("request=17 sequence=2 value=5 trace=first,second drained=true");
}
