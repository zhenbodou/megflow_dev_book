use mini_flow::{parse, start};
use mini_service::{connect, Request};
use mini_vision::{fixture, png};
use mini_warehouse::{pack, registry};
use std::{fs, io::Write, path::PathBuf};
fn main() -> Result<(), String> {
    let out = PathBuf::from(
        std::env::args()
            .nth(1)
            .unwrap_or("/tmp/one-road-output".into()),
    );
    fs::create_dir_all(&out).map_err(|e| e.to_string())?;
    let graph = fs::read_to_string(
        std::env::args()
            .nth(2)
            .unwrap_or(concat!(env!("CARGO_MANIFEST_DIR"), "/../graph.flow").into()),
    )
    .map_err(|e| e.to_string())?;
    let (input, output) = connect(start(&parse(&graph)?, &registry(), 1)?, pack);
    let producer = std::thread::spawn(move || -> Result<(), String> {
        for n in 0..12 {
            let encoded = png(&fixture(n, "camera-1"))?;
            input.submit(Request {
                stream: "camera-1".into(),
                sequence: n,
                pts_ms: n * 250,
                png: encoded,
            })?;
        }
        Ok(())
    });
    // Drain concurrently with production; output bounded queues otherwise cause a send/recv deadlock.
    let messages = output.collect()?;
    producer.join().map_err(|_| "producer panicked")??;
    let mut file = fs::File::create(out.join("results.jsonl")).map_err(|e| e.to_string())?;
    let (mut raw, mut detections, mut alarms) = (0, 0, 0);
    for m in messages.iter() {
        if let Some(e) = &m.error {
            return Err(e.clone());
        }
        raw += m.data.raw.len();
        detections += m.data.items.len();
        alarms += m.data.alarms.len();
        writeln!(file, "{}", m.data.json).map_err(|e| e.to_string())?;
        if !m.data.image.is_empty() {
            fs::write(
                out.join(format!("alarm-{}.png", m.context.sequence)),
                &m.data.image,
            )
            .map_err(|e| e.to_string())?;
        }
    }
    let summary = format!(
        "{{\"frames\":{},\"raw_proposals\":{},\"detections\":{},\"alarms\":{}}}",
        messages.len(),
        raw,
        detections,
        alarms
    );
    fs::write(out.join("summary.json"), &summary).map_err(|e| e.to_string())?;
    println!("{summary}");
    Ok(())
}
