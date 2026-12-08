// Integration test for the teaching filter. Copied to pplcore-rs/tests/lab_filter.rs.
use std::sync::Arc;

use blob_proxy::BlobProxy;
use flow_message::algo_base::{Classify, FrameResult, Rect};
use pplcore_rs::general_alarm_v2::v2::alarm_info::AlarmIntermediateInfo;
use pplcore_rs::general_alarm_v2::v2::filters::{make_filter, ItemList};
use pplcore_rs::prelude::AlarmRule;
use serde_json::json;

fn rect() -> Rect {
    Rect {
        x1: 0.,
        y1: 0.,
        x2: 10.,
        y2: 10.,
        score: Some(0.9),
    }
}

fn add_age(frame: &mut FrameResult, category: &str, score: f32) -> usize {
    let id = frame.add_item(category.to_owned(), rect()).item_id;
    frame
        .items
        .get_mut(&id)
        .unwrap()
        .classified_results
        .insert(
            "age".to_owned(),
            Classify::new(
                Arc::from(vec!["age.child".to_owned(), "age.adult".to_owned()]),
                BlobProxy::from(vec![1.0 - score, score]),
            ),
        );
    id
}

fn run_case(frame: &mut FrameResult, params: serde_json::Value) -> Vec<usize> {
    let mut filter = make_filter("[lab]category_quota_filter", params);
    let mut items: ItemList<'_> = frame.items.values_mut().collect();
    filter.run(
        &mut items,
        &AlarmRule::default(),
        &mut AlarmIntermediateInfo::default(),
        &mut Default::default(),
    );
    let mut ids: Vec<usize> = items.iter().map(|item| item.item_id).collect();
    ids.sort_unstable();
    ids
}

#[test]
fn keeps_top_two_per_category() {
    let mut frame = FrameResult::default();
    let a = add_age(&mut frame, "body", 0.9);
    let b = add_age(&mut frame, "body", 0.8);
    let c = add_age(&mut frame, "body", 0.7);
    let kept = run_case(
        &mut frame,
        json!({"domain_name": "age", "class_name": "age.adult", "min_score": 0.0, "max_per_category": 2}),
    );
    assert_eq!(kept, vec![a, b]);
    assert!(!kept.contains(&c));
}

#[test]
fn tie_breaks_by_smaller_item_id() {
    let mut frame = FrameResult::default();
    let first = add_age(&mut frame, "body", 0.8);
    let second = add_age(&mut frame, "body", 0.8);
    let kept = run_case(
        &mut frame,
        json!({"domain_name": "age", "min_score": 0.0, "max_per_category": 1}),
    );
    assert_eq!(kept, vec![first.min(second)]);
}

#[test]
fn quota_is_per_category() {
    let mut frame = FrameResult::default();
    let body = add_age(&mut frame, "body", 0.9);
    let vehicle = add_age(&mut frame, "vehicle", 0.4);
    let kept = run_case(
        &mut frame,
        json!({"domain_name": "age", "min_score": 0.0, "max_per_category": 1}),
    );
    assert_eq!(kept, vec![body, vehicle]);
}

#[test]
fn min_score_and_missing_attribute_drop_items() {
    let mut frame = FrameResult::default();
    let low = add_age(&mut frame, "body", 0.2);
    let missing = frame.add_item("body".to_owned(), rect()).item_id;
    let kept = run_case(
        &mut frame,
        json!({"domain_name": "age", "class_name": "age.adult", "min_score": 0.5, "max_per_category": 5}),
    );
    assert!(kept.is_empty(), "low={low} missing={missing}");
}

#[test]
fn non_finite_score_rejects_item() {
    let mut frame = FrameResult::default();
    let bad = add_age(&mut frame, "body", f32::NAN);
    let kept = run_case(
        &mut frame,
        json!({"domain_name": "age", "min_score": 0.0, "max_per_category": 5}),
    );
    assert!(kept.is_empty(), "NaN item {bad} must be rejected");
}
