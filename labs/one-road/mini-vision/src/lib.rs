//! CPU image/tensor contracts and an explicitly non-neural color model.
use std::{
    io::Write,
    process::{Command, Stdio},
};
#[derive(Clone, Debug)]
pub struct Frame {
    pub rgb: Vec<u8>,
    pub width: usize,
    pub height: usize,
    pub stride: usize,
    pub stream: String,
    pub sequence: u64,
    pub pts_ms: u64,
}
impl Frame {
    pub fn validate(&self) -> Result<(), String> {
        if self.width == 0
            || self.height == 0
            || self.width > 4096
            || self.height > 4096
            || self.stride < self.width * 3
            || self.stride.checked_mul(self.height) != Some(self.rgb.len())
        {
            return Err("invalid frame dimensions/stride/length".into());
        }
        Ok(())
    }
    pub fn pixel(&self, x: usize, y: usize) -> [u8; 3] {
        let i = y * self.stride + x * 3;
        [self.rgb[i], self.rgb[i + 1], self.rgb[i + 2]]
    }
}
pub fn codec(args: &[&str], bytes: &[u8]) -> Result<Vec<u8>, String> {
    let mut p = Command::new("ffmpeg")
        .args(["-v", "error"])
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| e.to_string())?;
    // Input/output bounded to a 64x48 fixture: this is NOT a production streaming subprocess pump.
    let written = p.stdin.take().unwrap().write_all(bytes);
    let output = p.wait_with_output().map_err(|e| e.to_string())?;
    if !output.status.success() {
        return Err(String::from_utf8_lossy(&output.stderr).to_string());
    }
    written.map_err(|e| e.to_string())?;
    Ok(output.stdout)
}
pub fn png(frame: &Frame) -> Result<Vec<u8>, String> {
    frame.validate()?;
    if frame.width != 64 || frame.height != 48 || frame.stride != 192 {
        return Err("codec fixture requires packed 64x48 RGB".into());
    }
    codec(
        &[
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "64x48",
            "-i",
            "pipe:0",
            "-frames:v",
            "1",
            "-f",
            "image2pipe",
            "-c:v",
            "png",
            "pipe:1",
        ],
        &frame.rgb,
    )
}
pub fn decode_png(
    data: &[u8],
    stream: String,
    sequence: u64,
    pts_ms: u64,
) -> Result<Frame, String> {
    if data.len() > 1_048_576 || !data.starts_with(b"\x89PNG\r\n\x1a\n") {
        return Err("invalid PNG input".into());
    }
    // Validate IHDR rather than silently stretching arbitrary input into this fixture.
    if data.len() < 24
        || u32::from_be_bytes(data[16..20].try_into().unwrap()) != 64
        || u32::from_be_bytes(data[20..24].try_into().unwrap()) != 48
    {
        return Err("expected 64x48 PNG".into());
    }
    let rgb = codec(
        &[
            "-f",
            "image2pipe",
            "-i",
            "pipe:0",
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        data,
    )?;
    let f = Frame {
        rgb,
        width: 64,
        height: 48,
        stride: 192,
        stream,
        sequence,
        pts_ms,
    };
    f.validate()?;
    Ok(f)
}
#[derive(Clone, Debug)]
pub struct Tensor {
    pub data: Vec<f32>,
    pub width: usize,
    pub height: usize,
    pub sx: f32,
    pub sy: f32,
    pub left: usize,
    pub top: usize,
}
pub fn preprocess(f: &Frame) -> Result<Tensor, String> {
    f.validate()?;
    let scale = (32.0 / f.width as f32).min(32.0 / f.height as f32);
    let rw = ((f.width as f32 * scale).round() as usize).max(1);
    let rh = ((f.height as f32 * scale).round() as usize).max(1);
    let left = (32 - rw) / 2;
    let top = (32 - rh) / 2;
    let mut data = vec![0.; 3 * 32 * 32];
    for y in 0..rh {
        for x in 0..rw {
            let p = f.pixel(x * f.width / rw, y * f.height / rh);
            for c in 0..3 {
                data[c * 1024 + (y + top) * 32 + x + left] = p[c] as f32 / 255.;
            }
        }
    }
    Ok(Tensor {
        data,
        width: 32,
        height: 32,
        sx: rw as f32 / f.width as f32,
        sy: rh as f32 / f.height as f32,
        left,
        top,
    })
}
#[derive(Clone, Debug)]
pub struct Detection {
    pub bbox: [f32; 4],
    pub score: f32,
    pub track: u64,
}
pub fn infer(t: &Tensor) -> Vec<Detection> {
    let mut points = vec![];
    for y in 0..t.height {
        for x in 0..t.width {
            let i = y * t.width + x;
            if t.data[i] > 0.8 && t.data[2 * t.width * t.height + i] < 0.2 {
                points.push((x, y));
            }
        }
    }
    if points.is_empty() {
        return vec![];
    }
    let bbox = [
        points.iter().map(|p| p.0).min().unwrap() as f32,
        points.iter().map(|p| p.1).min().unwrap() as f32,
        (points.iter().map(|p| p.0).max().unwrap() + 1) as f32,
        (points.iter().map(|p| p.1).max().unwrap() + 1) as f32,
    ];
    vec![
        Detection {
            bbox,
            score: 0.95,
            track: 0,
        },
        Detection {
            bbox,
            score: 0.85,
            track: 0,
        },
    ]
}
pub fn iou(a: [f32; 4], b: [f32; 4]) -> f32 {
    let area = |v: [f32; 4]| (v[2] - v[0]).max(0.) * (v[3] - v[1]).max(0.);
    let inter = area([
        a[0].max(b[0]),
        a[1].max(b[1]),
        a[2].min(b[2]),
        a[3].min(b[3]),
    ]);
    let union = area(a) + area(b) - inter;
    if union > 0. {
        inter / union
    } else {
        0.
    }
}
pub fn postprocess(
    raw: &[Detection],
    t: &Tensor,
    f: &Frame,
    threshold: f32,
) -> Result<Vec<Detection>, String> {
    if !threshold.is_finite() || !(0.0..=1.0).contains(&threshold) {
        return Err("invalid threshold".into());
    }
    let mut candidates = vec![];
    for d in raw {
        if !d.score.is_finite() || d.score < threshold || d.bbox.iter().any(|x| !x.is_finite()) {
            continue;
        }
        let b = d.bbox;
        let bbox = [
            ((b[0] - t.left as f32) / t.sx).clamp(0., f.width as f32),
            ((b[1] - t.top as f32) / t.sy).clamp(0., f.height as f32),
            ((b[2] - t.left as f32) / t.sx).clamp(0., f.width as f32),
            ((b[3] - t.top as f32) / t.sy).clamp(0., f.height as f32),
        ];
        if bbox[2] > bbox[0] && bbox[3] > bbox[1] {
            candidates.push(Detection {
                bbox,
                score: d.score,
                track: 0,
            })
        }
    }
    candidates.sort_by(|a, b| b.score.total_cmp(&a.score));
    let mut kept: Vec<Detection> = vec![];
    for d in candidates {
        if kept.iter().all(|k| iou(k.bbox, d.bbox) <= 0.5) {
            kept.push(d)
        }
    }
    Ok(kept)
}
pub fn annotate(f: &Frame, items: &[Detection]) -> Frame {
    let mut f = f.clone();
    for d in items {
        let [x1, y1, x2, y2] = d.bbox.map(|x| x as usize);
        for y in y1..y2.min(f.height) {
            for x in x1..x2.min(f.width) {
                if x == x1 || x == x2 - 1 || y == y1 || y == y2 - 1 {
                    let i = y * f.stride + x * 3;
                    f.rgb[i..i + 3].copy_from_slice(&[0, 255, 0]);
                }
            }
        }
    }
    f
}
pub fn fixture(n: u64, stream: &str) -> Frame {
    let mut f = Frame {
        rgb: vec![0; 64 * 48 * 3],
        width: 64,
        height: 48,
        stride: 192,
        stream: stream.into(),
        sequence: n,
        pts_ms: n * 250,
    };
    if (2..=9).contains(&n) {
        for y in 12..32 {
            for x in 16..40 {
                f.rgb[y * 192 + x * 3] = 255
            }
        }
    }
    f
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn stride() {
        let f = Frame {
            rgb: vec![1, 2, 3, 9, 9, 9, 4, 5, 6, 9, 9, 9],
            width: 1,
            height: 2,
            stride: 6,
            stream: "a".into(),
            sequence: 0,
            pts_ms: 0,
        };
        assert!(f.validate().is_ok());
        assert_eq!(f.pixel(0, 1), [4, 5, 6])
    }
    #[test]
    fn bad_frame() {
        let mut f = fixture(2, "a");
        f.rgb.pop();
        assert!(f.validate().is_err())
    }
    #[test]
    fn transform_and_nms() {
        let f = fixture(2, "a");
        let t = preprocess(&f).unwrap();
        assert_eq!(t.top, 4);
        let raw = infer(&t);
        assert_eq!(raw.len(), 2);
        let out = postprocess(&raw, &t, &f, 0.8).unwrap();
        assert_eq!(out.len(), 1);
        assert_eq!(out[0].bbox, [16., 12., 40., 32.]);
        assert!(postprocess(&raw, &t, &f, 0.99).unwrap().is_empty())
    }
    #[test]
    fn nonfinite() {
        let f = fixture(2, "a");
        let t = preprocess(&f).unwrap();
        let d = Detection {
            bbox: [0., 0., 1., 1.],
            score: f32::NAN,
            track: 0,
        };
        assert!(postprocess(&[d], &t, &f, 0.5).unwrap().is_empty())
    }
    #[test]
    fn png_roundtrip() {
        let f = fixture(2, "a");
        let encoded = png(&f).unwrap();
        let decoded = decode_png(&encoded, "a".into(), 2, 500).unwrap();
        assert_eq!(decoded.rgb, f.rgb);
        assert_eq!(decoded.pts_ms, 500)
    }
    #[test]
    fn invalid_png() {
        assert!(decode_png(b"bad", "a".into(), 0, 0).is_err())
    }
}
