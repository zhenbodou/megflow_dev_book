use mini_megflow_runtime::{reorder::Reorder, Envelope};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut reorder = Reorder::new(4);
    let mut results = Vec::new();
    for seq in [2, 0, 3, 1] {
        results.extend(reorder.push(Envelope::new(seq, seq * 10))?);
    }
    reorder.finish()?;
    assert_eq!(
        results.iter().map(|m| m.seq).collect::<Vec<_>>(),
        [0, 1, 2, 3]
    );
    println!("{:?}", results.iter().map(|m| m.data).collect::<Vec<_>>());
    Ok(())
}
