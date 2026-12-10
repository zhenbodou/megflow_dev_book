use mini_megflow_runtime::{Graph, GraphSpec, Registry};
use std::sync::atomic::Ordering;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let spec = GraphSpec::parse(include_str!("../configs/diamond.toml"))?;
    let graph = Graph::new(spec, Registry::default())?;
    let resources = graph.resources.clone();
    let mut results = graph.run(vec![1, 2, 3]).await?;
    // 合流到达顺序不确定。只在展示结果时排序，不声称运行时自动重排。
    results.sort_by_key(|m| (m.seq, m.data));
    let actual: Vec<_> = results.iter().map(|m| (m.seq, m.data)).collect();
    assert_eq!(actual, [(0, 2), (0, 11), (1, 4), (1, 12), (2, 6), (2, 13)]);
    assert_eq!(resources.processed.load(Ordering::Relaxed), 15);
    for message in results {
        println!("{message:?}");
    }
    println!("processed=15");
    Ok(())
}
