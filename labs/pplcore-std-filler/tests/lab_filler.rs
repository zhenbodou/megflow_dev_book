// Integration test for the teaching Filler. Copied to pplcore-rs-std/tests/lab_filler.rs.
use std::collections::HashMap;

use blob_proxy::BlobProxy;
use flow_message::algo_base::{ItemResult, Rect};
use pplcore_std::models::FillerRegistry;

fn identity_mat() -> BlobProxy<f64> {
    BlobProxy::from(vec![1f64, 0f64, 0f64, 0f64, 1f64, 0f64, 0f64, 0f64, 1f64])
}

#[test]
fn registered_filler_writes_documented_regression_domain() {
    let filler = FillerRegistry::get("LabScoreFiller", flow_rs::Arg::Table(Default::default()))
        .expect("LabScoreFiller must be registered");
    let mut item = ItemResult::new(
        0,
        1,
        "body".to_owned(),
        Rect {
            x1: 0.,
            y1: 0.,
            x2: 10.,
            y2: 10.,
            score: Some(0.9),
        },
    );
    filler.fill_item(
        &HashMap::new(),
        &identity_mat(),
        "lab",
        &mut item,
        100,
        100,
    );
    let regression = item
        .regressed_results
        .get("lab_score")
        .expect("consumer reads lab_score");
    assert_eq!(regression.score("score"), Some(0.75));
}

#[test]
fn missing_registry_key_is_an_error() {
    let result = FillerRegistry::get(
        "DefinitelyNotRegistered",
        flow_rs::Arg::Table(Default::default()),
    );
    assert!(result.is_err());
    let message = format!("{}", result.err().unwrap());
    assert!(message.contains("unexpected key"), "got: {message}");
}
