use mini_megflow_runtime::Envelope;

fn main() {
    let mut message = Envelope::new(7, 3_i64);
    message.route.push("source".into());
    let message = message.map(|value| format!("value={}", value * 2));
    assert_eq!(message.seq, 7);
    assert_eq!(message.data, "value=6");
    assert_eq!(message.route, ["source"]);
    println!("{message:?}");
}
