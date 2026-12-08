//! The single growing application: register nodes, connect service, encode and export.
use mini_flow::{Factory, Handler, Registry};
use mini_rules::{Alarm, Rules, Tracker};
use mini_vision::{Detection, Frame, Tensor};
pub struct Work {
    pub frame: Frame,
    pub tensor: Option<Tensor>,
    pub raw: Vec<Detection>,
    pub items: Vec<Detection>,
    pub alarms: Vec<Alarm>,
    pub image: Vec<u8>,
    pub json: String,
}
pub fn pack(frame: Frame) -> Work {
    Work {
        frame,
        tensor: None,
        raw: vec![],
        items: vec![],
        alarms: vec![],
        image: vec![],
        json: String::new(),
    }
}
pub fn preprocess_node() -> Handler<Work> {
    Box::new(|w| {
        w.tensor = Some(mini_vision::preprocess(&w.frame)?);
        Ok(())
    })
}
pub fn inference_node() -> Handler<Work> {
    Box::new(|w| {
        w.raw = mini_vision::infer(w.tensor.as_ref().ok_or("missing tensor")?);
        Ok(())
    })
}
pub fn postprocess_node() -> Handler<Work> {
    Box::new(|w| {
        w.items = mini_vision::postprocess(
            &w.raw,
            w.tensor.as_ref().ok_or("missing tensor")?,
            &w.frame,
            0.9,
        )?;
        Ok(())
    })
}
pub fn tracker_node() -> Handler<Work> {
    let mut tracker = Tracker::default();
    Box::new(move |w| {
        tracker.update(&w.frame.stream, &mut w.items);
        Ok(())
    })
}
pub fn alarm_node() -> Handler<Work> {
    let mut rules = Rules::default();
    Box::new(move |w| {
        w.alarms = rules.update(&w.frame, &w.items, 1)?;
        Ok(())
    })
}
pub fn encoder_node() -> Handler<Work> {
    Box::new(|w| {
        if !w.alarms.is_empty() {
            w.image = mini_vision::png(&mini_vision::annotate(&w.frame, &w.items))?
        }
        Ok(())
    })
}
pub fn json_string(s: &str) -> String {
    let mut out = String::from("\"");
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if c < ' ' => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}
pub fn export_node() -> Handler<Work> {
    Box::new(|w| {
        let alarms = w
            .alarms
            .iter()
            .map(|a| {
                format!(
                    "{{\"event\":{},\"track\":{},\"pts_ms\":{},\"bbox\":[{},{},{},{}]}}",
                    json_string(&a.event),
                    a.track,
                    a.pts_ms,
                    a.bbox[0],
                    a.bbox[1],
                    a.bbox[2],
                    a.bbox[3]
                )
            })
            .collect::<Vec<_>>()
            .join(",");
        // Determine the URI before Encode. The response layer later supplies its bytes.
        let image_uri = if w.alarms.is_empty() {
            "null".into()
        } else {
            json_string(&format!("alarm-{}.png", w.frame.sequence))
        };
        w.json=format!("{{\"stream\":{},\"sequence\":{},\"pts_ms\":{},\"raw_count\":{},\"detections\":{},\"alarmEvents\":[{}],\"image_uri\":{}}}",
            json_string(&w.frame.stream),w.frame.sequence,w.frame.pts_ms,w.raw.len(),w.items.len(),alarms,image_uri);
        Ok(())
    })
}
pub fn registry() -> Registry<Work> {
    Registry::from([
        ("Preprocess".into(), preprocess_node as Factory<Work>),
        ("Inference".into(), inference_node as Factory<Work>),
        ("Postprocess".into(), postprocess_node as Factory<Work>),
        ("Tracker".into(), tracker_node as Factory<Work>),
        ("Alarm".into(), alarm_node as Factory<Work>),
        ("Encoder".into(), encoder_node as Factory<Work>),
        ("Export".into(), export_node as Factory<Work>),
    ])
}
#[cfg(test)]
mod tests {
    use super::*;
    use mini_flow::{parse, start, Context, Envelope};
    use mini_vision::fixture;
    #[test]
    fn exact_pipeline_baseline() {
        let rt = start(
            &parse(include_str!("../../graph.flow")).unwrap(),
            &registry(),
            1,
        )
        .unwrap();
        let sender = std::thread::spawn(move || {
            for n in 0..12 {
                let f = fixture(n, "a");
                rt.input
                    .send(Envelope::new(
                        Context {
                            request_id: n,
                            stream: "a".into(),
                            sequence: n,
                            pts_ms: n * 250,
                        },
                        pack(f),
                    ))
                    .unwrap()
            }
        });
        let out: Vec<_> = rt.output.iter().collect();
        sender.join().unwrap();
        for h in rt.workers {
            h.join().unwrap()
        }
        assert_eq!(out.len(), 12);
        assert_eq!(
            out[0].trace,
            vec!["pre", "model", "post", "track", "alarm", "output", "encode"]
        );
        assert!(out.iter().all(|m| m.error.is_none()));
        assert_eq!(out.iter().map(|m| m.data.raw.len()).sum::<usize>(), 16);
        assert_eq!(out.iter().map(|m| m.data.items.len()).sum::<usize>(), 8);
        let alarm_at: Vec<_> = out
            .iter()
            .filter(|m| !m.data.alarms.is_empty())
            .map(|m| m.context.sequence)
            .collect();
        assert_eq!(alarm_at, vec![4, 8]);
        assert!(out[4].data.image.starts_with(b"\x89PNG"));
        assert!(out[3].data.image.is_empty())
    }
    #[test]
    fn wrong_order_is_observable() {
        let rt = start(
            &parse("i:Inference\np:Preprocess\ne:Export").unwrap(),
            &registry(),
            1,
        )
        .unwrap();
        rt.input
            .send(Envelope::new(
                Context {
                    request_id: 1,
                    stream: "a".into(),
                    sequence: 2,
                    pts_ms: 500,
                },
                pack(fixture(2, "a")),
            ))
            .unwrap();
        drop(rt.input);
        let o = rt.output.recv().unwrap();
        assert!(o.error.unwrap().contains("missing tensor"));
        assert!(o.data.json.is_empty());
        for h in rt.workers {
            h.join().unwrap()
        }
    }
    #[test]
    fn json_escaping() {
        assert_eq!(json_string("a\"\n\\"), "\"a\\\"\\n\\\\\"")
    }
}
