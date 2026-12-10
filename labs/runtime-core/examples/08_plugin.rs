use mini_megflow_runtime::node::ProcessFuture;
use mini_megflow_runtime::{
    register_node, Envelope, FlowError, Graph, GraphSpec, Node, NodeSpec, Registry, Resources,
};
use std::sync::Arc;

struct Square;
impl Node for Square {
    fn process(&mut self, message: Envelope<i64>) -> ProcessFuture<'_> {
        Box::pin(async move {
            let squared = message
                .data
                .checked_mul(message.data)
                .ok_or_else(|| FlowError("square 溢出".into()))?;
            Ok(message.map(|_| squared))
        })
    }
}
fn factory(_: &NodeSpec, _: Arc<Resources>) -> Result<Box<dyn Node>, FlowError> {
    Ok(Box::new(Square))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut registry = Registry::default();
    register_node!(registry, "square", factory)?;
    let spec = GraphSpec::parse(
        r#"
        capacity = 1
        entry = "square"
        exit = "square"
        [[nodes]]
        name = "square"
        ty = "square"
    "#,
    )?;
    let results = Graph::new(spec, registry)?.run(vec![2, 3, 4]).await?;
    assert_eq!(
        results.iter().map(|m| m.data).collect::<Vec<_>>(),
        [4, 9, 16]
    );
    println!("{:?}", results.iter().map(|m| m.data).collect::<Vec<_>>());
    Ok(())
}
