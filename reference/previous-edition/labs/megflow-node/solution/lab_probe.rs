// SOLUTION — preserves Envelope metadata, handles empty/flush, and applies an optional tag.
// This file is copied to flow-rs/tests/lab_probe.rs in a temporary MegFlow copy.
use anyhow::Result;
use flow_rs::prelude::*;

#[inputs(inp: i32)]
#[outputs(out: i32)]
#[derive(Node, Default)]
struct EnvelopeProbe {
    tag: u64,
}

#[methods]
impl EnvelopeProbe {
    fn new(_name: String, args: &Args) -> Result<Self> {
        let tag = args
            .get("tag")
            .and_then(|value| value.as_integer())
            .unwrap_or(0) as u64;
        Ok(Self { tag, ..Default::default() })
    }

    async fn exec(&mut self) -> Result<()> {
        if let Ok(mut env) = self.inp.recv().await {
            // Empty envelopes carry the flush signal through fan-out; do not
            // unpack them and do not create a new envelope.
            if env.is_none() {
                self.out.send(env).await.ok();
                return Ok(());
            }
            // Mutate routing metadata in place; payload is untouched.
            env.info_mut().partial_id = Some(self.tag);
            self.out.send(env).await.ok();
        }
        Ok(())
    }
}

node_register!("EnvelopeProbe", EnvelopeProbe);

fn graph_template() -> String {
    r#"
main="test"
[[graphs]]
name="test"
inputs=[{name="inp",cap=1,ports=["probe:inp"]}]
outputs=[{name="out",cap=1,ports=["probe:out"]}]
nodes=[{name="probe",ty="EnvelopeProbe",tag=9}]
"#
    .to_owned()
}

#[flow_rs::atest]
async fn test_probe_preserves_metadata_and_applies_tag() -> Result<()> {
    let mut graph = Builder::default().template(graph_template()).build()?;
    let inp = graph.input::<i32>("inp").unwrap();
    let out = graph.output::<i32>("out").unwrap();
    let handle = graph.start();

    let mut info = EnvelopeInfo::default();
    info.from_addr = Some(7);
    info.skipped = true;
    inp.send(Envelope::with_info(42, info)).await.ok();

    let mut env = out.recv().await.unwrap();
    assert_eq!(env.info().from_addr, Some(7), "from_addr must survive");
    assert!(env.info().skipped, "skipped must survive");
    assert_eq!(env.info().partial_id, Some(9), "tag argument must be applied");
    assert_eq!(env.unpack(), 42);

    inp.send(Envelope::empty()).await.ok();
    let empty = out.recv().await.unwrap();
    assert!(empty.is_none(), "empty/flush envelope must be forwarded");

    inp.close();
    assert!(out.recv().await.is_err());
    handle.await?;
    Ok(())
}

#[flow_rs::atest]
async fn test_default_tag_is_zero() -> Result<()> {
    let template = r#"
main="test"
[[graphs]]
name="test"
inputs=[{name="inp",cap=1,ports=["probe:inp"]}]
outputs=[{name="out",cap=1,ports=["probe:out"]}]
nodes=[{name="probe",ty="EnvelopeProbe"}]
"#;
    let mut graph = Builder::default().template(template.to_owned()).build()?;
    let inp = graph.input::<i32>("inp").unwrap();
    let out = graph.output::<i32>("out").unwrap();
    let handle = graph.start();

    inp.send(Envelope::new(1)).await.ok();
    let mut env = out.recv().await.unwrap();
    assert_eq!(env.info().partial_id, Some(0));
    assert_eq!(env.unpack(), 1);

    inp.close();
    assert!(out.recv().await.is_err());
    handle.await?;
    Ok(())
}
