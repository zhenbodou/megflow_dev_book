//! Ordered stream rules: one-frame IoU tracker, ROI and temporal alarms.
use mini_vision::{iou, Detection, Frame};
use std::collections::{HashMap, HashSet};
#[derive(Default)]
pub struct Tracker {
    previous: HashMap<String, Vec<Detection>>,
    next: u64,
}
impl Tracker {
    pub fn update(&mut self, stream: &str, items: &mut [Detection]) {
        let mut used = HashSet::new();
        let old = self.previous.entry(stream.into()).or_default();
        for d in items.iter_mut() {
            let best = old
                .iter()
                .filter(|p| !used.contains(&p.track))
                .max_by(|a, b| iou(a.bbox, d.bbox).total_cmp(&iou(b.bbox, d.bbox)));
            d.track = if let Some(p) = best.filter(|p| iou(p.bbox, d.bbox) > 0.3) {
                used.insert(p.track);
                p.track
            } else {
                self.next += 1;
                self.next
            };
        }
        *old = items.to_vec();
    }
    pub fn close(&mut self, stream: &str) {
        self.previous.remove(stream);
    }
}
#[derive(Debug, Clone)]
pub struct Alarm {
    pub event: String,
    pub track: u64,
    pub bbox: [f32; 4],
    pub pts_ms: u64,
}
#[derive(Debug)]
struct State {
    since: u64,
    last: u64,
    alarm: Option<u64>,
}
pub struct Rules {
    states: HashMap<(String, u64, u64), State>,
    last: HashMap<String, (u64, u64, u64)>,
    pub duration_ms: u64,
    pub cooldown_ms: u64,
    pub roi: [f32; 4],
}
impl Default for Rules {
    fn default() -> Self {
        Self {
            states: HashMap::new(),
            last: HashMap::new(),
            duration_ms: 500,
            cooldown_ms: 1000,
            roi: [0., 0., 64., 48.],
        }
    }
}
impl Rules {
    pub fn update(
        &mut self,
        f: &Frame,
        items: &[Detection],
        revision: u64,
    ) -> Result<Vec<Alarm>, String> {
        if let Some(&(seq, pts, rev)) = self.last.get(&f.stream) {
            if revision < rev {
                return Err("stale revision".into());
            }
            if f.sequence <= seq || f.pts_ms <= pts {
                return Ok(vec![]);
            }
            if revision > rev {
                self.states.retain(|k, _| k.0 != f.stream)
            }
        }
        self.last
            .insert(f.stream.clone(), (f.sequence, f.pts_ms, revision));
        let mut active = HashSet::new();
        let mut alarms = vec![];
        for d in items {
            let b = d.bbox;
            let (cx, cy) = ((b[0] + b[2]) / 2., (b[1] + b[3]) / 2.);
            if !(self.roi[0] <= cx && cx < self.roi[2] && self.roi[1] <= cy && cy < self.roi[3]) {
                continue;
            }
            let key = (f.stream.clone(), revision, d.track);
            active.insert(key.clone());
            let state = self.states.entry(key).or_insert(State {
                since: f.pts_ms,
                last: f.pts_ms,
                alarm: None,
            });
            if f.pts_ms - state.last > 300 {
                *state = State {
                    since: f.pts_ms,
                    last: f.pts_ms,
                    alarm: None,
                }
            }
            state.last = f.pts_ms;
            if f.pts_ms - state.since >= self.duration_ms
                && state
                    .alarm
                    .is_none_or(|last| f.pts_ms - last >= self.cooldown_ms)
            {
                alarms.push(Alarm {
                    event: "RED_OBJECT".into(),
                    track: d.track,
                    bbox: b,
                    pts_ms: f.pts_ms,
                });
                state.alarm = Some(f.pts_ms)
            }
        }
        self.states
            .retain(|k, _| k.0 != f.stream || active.contains(k));
        Ok(alarms)
    }
    pub fn close(&mut self, stream: &str) {
        self.states.retain(|k, _| k.0 != stream);
        self.last.remove(stream);
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use mini_vision::fixture;
    fn d() -> Vec<Detection> {
        vec![Detection {
            bbox: [16., 12., 40., 32.],
            score: 0.95,
            track: 1,
        }]
    }
    #[test]
    fn two_stream_tracks() {
        let mut t = Tracker::default();
        let (mut a, mut b) = (d(), d());
        t.update("a", &mut a);
        t.update("b", &mut b);
        assert_ne!(a[0].track, b[0].track);
        let id = a[0].track;
        t.update("a", &mut a);
        assert_eq!(id, a[0].track)
    }
    #[test]
    fn alarms_4_8() {
        let mut r = Rules::default();
        let mut at = vec![];
        for n in 0..12 {
            let f = fixture(n, "a");
            let items = if (2..=9).contains(&n) { d() } else { vec![] };
            if !r.update(&f, &items, 1).unwrap().is_empty() {
                at.push(n)
            }
        }
        assert_eq!(at, vec![4, 8]);
        r.close("a");
        assert!(r.states.is_empty());
        assert!(r.last.is_empty())
    }
    #[test]
    fn duplicate_and_revision() {
        let mut r = Rules::default();
        let f = fixture(2, "a");
        r.update(&f, &d(), 2).unwrap();
        assert!(r.update(&f, &d(), 2).unwrap().is_empty());
        assert!(r.update(&fixture(3, "a"), &d(), 1).is_err());
        assert!(r.update(&fixture(3, "a"), &d(), 3).unwrap().is_empty())
    }
    #[test]
    fn gap_resets() {
        let mut r = Rules::default();
        r.update(&fixture(2, "a"), &d(), 1).unwrap();
        assert!(r.update(&fixture(4, "a"), &d(), 1).unwrap().is_empty())
    }
    #[test]
    fn roi_excludes() {
        let mut r = Rules {
            roi: [0., 0., 1., 1.],
            ..Default::default()
        };
        for n in 0..10 {
            assert!(r.update(&fixture(n, "a"), &d(), 1).unwrap().is_empty())
        }
    }
}
