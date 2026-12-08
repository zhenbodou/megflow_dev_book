use mini_vision::{preprocess, Frame};

fn main() {
    let mut frame = Frame {
        rgb: vec![0; 64 * 48 * 3],
        width: 64,
        height: 48,
        stride: 192,
        stream: "camera-a".into(),
        sequence: 2,
        pts_ms: 500,
    };
    let offset = 12 * frame.stride + 16 * 3;
    frame.rgb[offset..offset + 3].copy_from_slice(&[255, 128, 0]);
    let tensor = preprocess(&frame).unwrap();
    assert_eq!(offset, 2352);
    assert_eq!(
        (tensor.sx, tensor.sy, tensor.left, tensor.top),
        (0.5, 0.5, 0, 4)
    );
    assert_eq!(tensor.data.len(), 3072);
    let red = 10 * 32 + 8;
    assert_eq!((red, 1024 + red, 2048 + red), (328, 1352, 2376));
    assert_eq!(tensor.data[red], 1.0);
    assert!((tensor.data[1024 + red] - 128.0 / 255.0).abs() < 1e-6);
    assert_eq!(tensor.data[2048 + red], 0.0);
    assert_eq!(tensor.data[0], 0.0); // top padding, not a source pixel
    println!("RGB byte=2352 NCHW indices=328,1352,2376 elements=3072 padding_top=4");
}
