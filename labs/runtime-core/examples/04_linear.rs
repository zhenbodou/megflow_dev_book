use mini_megflow_runtime::{Graph, GraphSpec, Registry};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let spec = GraphSpec::parse(include_str!("../configs/linear.toml"))?;
    let results = Graph::new(spec, Registry::default())?
        .run(vec![0, 1, 2, 3, 4])
        .await?;
    assert_eq!(
        results.iter().map(|m| m.data).collect::<Vec<_>>(),
        [2, 4, 6, 8, 10]
    );
    for message in results {
        println!("{message:?}");
    }
    Ok(())
}
