// START VERSION — keeps every item above min_score and ignores max_per_category.
// Copy to pplcore-rs/src/general_alarm_v2/v2/filters/without_status/.
use crate::general_alarm_v2::v2::{alarm_info::AlarmIntermediateInfo, filters::*};
use crate::prelude::AlarmRule;
use crate::register_filter_v2;
use flow_message::algo_base::ItemResult;
use serde_json::Value;
use std::collections::HashSet;

pub struct CategoryQuotaFilter {
    name: String,
    domain_name: String,
    min_score: f32,
}

impl CategoryQuotaFilter {
    fn score(&self, item: &ItemResult) -> Option<f32> {
        let attr = item.classified_results.get(&self.domain_name)?;
        if attr.class_names.len() != attr.scores.as_slice().len() {
            return None;
        }
        let scores = attr.scores.as_slice();
        if scores.iter().any(|score| !score.is_finite()) {
            return None;
        }
        scores.iter().copied().max_by(f32::total_cmp)
    }
}

impl FilterBase for CategoryQuotaFilter {
    fn new(name: String, params: Value) -> Self {
        Self {
            name,
            domain_name: params["domain_name"].as_str().unwrap().to_owned(),
            min_score: params["min_score"].as_f64().unwrap_or(0.0) as f32,
        }
    }

    fn run(
        &mut self,
        item_results: &mut ItemList<'_>,
        _rule: &AlarmRule,
        _internal_info: &mut AlarmIntermediateInfo,
        _: &mut RelatedItems,
    ) {
        let mut keep = HashSet::new();
        for item in item_results.iter() {
            if let Some(score) = self.score(item) {
                if score >= self.min_score {
                    // BUG: quota is not applied.
                    keep.insert(item.item_id);
                }
            }
        }
        item_results.retain(|item| keep.contains(&item.item_id));
    }
}

register_filter_v2!("[lab]category_quota_filter", CategoryQuotaFilter);
