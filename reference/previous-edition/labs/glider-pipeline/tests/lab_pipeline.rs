// Integration test for the teaching helper. Copied to glider-service/tests/lab_pipeline.rs.
use glider_service::pipeline_selection::select_pipeline_name;

fn names() -> Vec<String> {
    vec!["building_video_all".to_owned(), "building_image_all".to_owned()]
}

#[test]
fn non_strict_keeps_legacy_fallback() {
    assert!(select_pipeline_name("unknown", &names(), false).is_ok());
}

#[test]
fn strict_accepts_registered_name() {
    assert!(select_pipeline_name("building_video_all", &names(), true).is_ok());
}

#[test]
fn strict_rejects_unknown_name_with_context() {
    let error = select_pipeline_name("typo", &names(), true).unwrap_err();
    let message = format!("{error:?}");
    assert!(message.contains("typo"), "got: {message}");
    assert!(message.contains("building_video_all"), "got: {message}");
}

#[test]
fn strict_rejects_when_registry_is_empty() {
    assert!(select_pipeline_name("building_video_all", &[], true).is_err());
}
