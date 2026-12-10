use mini_megflow_runtime::{Graph, GraphSpec, Registry, RunningGraph};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let spec = GraphSpec::parse(include_str!("../configs/linear.toml"))?;
    let RunningGraph {
        input,
        mut output,
        completion,
        cancel,
    } = Graph::new(spec, Registry::default())?.start()?;
    // 保留 input，使图等待输入，随后显式取消。
    cancel.send(true)?;
    assert!(output.recv().await.is_none());
    let error = completion.await?.unwrap_err();
    assert_eq!(error.0, "图已取消");
    drop(input);
    println!("{error}");
    Ok(())
}
