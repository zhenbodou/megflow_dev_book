use mini_rules::Rules;
use mini_vision::{Detection, Frame};

fn main() {
    let mut rules = Rules::default();
    let detections = [Detection {
        bbox: [16., 12., 40., 32.],
        score: 0.95,
        track: 1,
    }];
    let mut emitted = Vec::new();
    for sequence in 0..12 {
        let frame = Frame {
            rgb: vec![0; 9216],
            width: 64,
            height: 48,
            stride: 192,
            stream: "camera-a".into(),
            sequence,
            pts_ms: sequence * 250,
        };
        let items = if (2..=9).contains(&sequence) {
            &detections[..]
        } else {
            &[]
        };
        let alarms = rules.update(&frame, items, 0).unwrap();
        println!(
            "sequence={} pts_ms={} targets={} alarms={}",
            sequence,
            frame.pts_ms,
            items.len(),
            alarms.len()
        );
        if !alarms.is_empty() {
            emitted.push(sequence);
        }
    }
    assert_eq!(emitted, [4, 8]);
    rules.close("camera-a");
    println!("alarm_sequences=4,8");
}
