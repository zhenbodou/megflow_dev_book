use mini_megflow_runtime::{Envelope, NodeSpec, Registry, Resources};
use std::sync::{atomic::Ordering, Arc};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let resources = Arc::new(Resources::default());
    let spec = NodeSpec {
        name: "plus".into(),
        ty: "add".into(),
        value: 1,
        delay_ms: 0,
    };
    let mut node = Registry::default().create(&spec, resources.clone())?;
    let result = node.process(Envelope::new(0, 3)).await?;
    assert_eq!(result.data, 4);
    assert_eq!(resources.processed.load(Ordering::Relaxed), 1);
    println!("seq={}, result={}", result.seq, result.data);
    Ok(())
}
