//! Teaching integration adapter: source-reviewed against FilterBase; crate/device validation required.
#[path = "multicrop_consistency_logic.rs"]
mod logic;

use pplcore_rs::general_alarm_v2::v2::alarm_info::AlarmIntermediateInfo;
use pplcore_rs::general_alarm_v2::v2::filters::{
    describe_filter, FilterBase, ItemList, RelatedItems,
};
use pplcore_rs::prelude::AlarmRule;
use pplcore_rs::register_filter_v2;
use serde_json::{json, Value};
use std::collections::HashSet;

pub struct MulticropConsistencyFilter {
    name: String,
    class_name: String,
    min_count: usize,
    default_thr: f64,
}

impl FilterBase for MulticropConsistencyFilter {
    fn new(name: String, params: Value) -> Self {
        let class_name = params["class_name"]
            .as_str()
            .filter(|s| !s.is_empty())
            .expect("class_name must be nonempty")
            .to_owned();
        let min_count = params["min_count"].as_u64().unwrap_or(2);
        assert!(
            min_count > 0 && min_count <= usize::MAX as u64,
            "invalid min_count"
        );
        let default_thr = params["default_thr"].as_f64().unwrap_or(0.5);
        assert!(default_thr.is_finite(), "default_thr must be finite");
        Self {
            name,
            class_name,
            min_count: min_count as usize,
            default_thr,
        }
    }

    fn name(&self) -> &str {
        &self.name
    }

    fn run(
        &mut self,
        items: &mut ItemList<'_>,
        rule: &AlarmRule,
        info: &mut AlarmIntermediateInfo,
        _: &mut RelatedItems,
    ) {
        let event = info.get_event_type();
        let threshold = rule
            .threshold
            .get(&event)
            .map(|v| *v as f64)
            .unwrap_or(self.default_thr);
        let mut keep = HashSet::new();
        for item in items.iter() {
            let scores: Vec<f64> = item
                .metas
                .get("multi_crop_part_result")
                .and_then(Value::as_array)
                .into_iter()
                .flatten()
                .filter(|v| v["classname"].as_str() == Some(self.class_name.as_str()))
                .filter_map(|v| v["score"].as_f64())
                .collect();
            let decision = logic::evaluate(&scores, threshold, self.min_count);
            let metas = info.item_metas.entry(item.item_id).or_default();
            metas.insert("multi_crop_pass_count".into(), json!(decision.pass_count));
            // Clear a stale upstream score when no finite score is available.
            metas.remove("multi_crop_reduced_score");
            if let Some(score) = decision.reduced_score {
                metas.insert("multi_crop_reduced_score".into(), json!(score));
            }
            if decision.passed {
                keep.insert(item.item_id);
            }
        }
        if *pplcore_rs::PPLCORE_RS_DESCRIBE {
            for item in items.iter() {
                describe_filter(
                    self.name.clone(),
                    item.item_id,
                    keep.contains(&item.item_id),
                    info,
                );
            }
        }
        items.retain(|item| keep.contains(&item.item_id));
    }
}

register_filter_v2!(
    "[building]multicrop_consistency_filter",
    MulticropConsistencyFilter
);
