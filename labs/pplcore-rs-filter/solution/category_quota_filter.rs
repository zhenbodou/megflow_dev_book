// SOLUTION — per-category top-N by attribute score, with stable item_id tie-break.
// Copy to pplcore-rs/src/general_alarm_v2/v2/filters/without_status/.
use crate::general_alarm_v2::v2::{alarm_info::AlarmIntermediateInfo, filters::*};
use crate::prelude::AlarmRule;
use crate::{register_filter_v2, PPLCORE_RS_DESCRIBE};
use flow_message::algo_base::ItemResult;
use serde_json::Value;
use std::collections::{HashMap, HashSet};

pub struct CategoryQuotaFilter {
    name: String,
    domain_name: String,
    class_name: Option<String>,
    min_score: f32,
    max_per_category: usize,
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
        if let Some(class_name) = &self.class_name {
            let index = attr
                .class_names
                .iter()
                .position(|name| name == class_name)?;
            Some(scores[index])
        } else {
            scores.iter().copied().max_by(f32::total_cmp)
        }
    }
}

impl FilterBase for CategoryQuotaFilter {
    fn new(name: String, params: Value) -> Self {
        Self {
            name,
            domain_name: params["domain_name"].as_str().unwrap().to_owned(),
            class_name: params["class_name"].as_str().map(str::to_owned),
            min_score: params["min_score"].as_f64().unwrap_or(0.0) as f32,
            max_per_category: params["max_per_category"]
                .as_u64()
                .unwrap_or(1) as usize,
        }
    }

    fn run(
        &mut self,
        item_results: &mut ItemList<'_>,
        _rule: &AlarmRule,
        internal_info: &mut AlarmIntermediateInfo,
        _: &mut RelatedItems,
    ) {
        let mut by_category: HashMap<String, Vec<(usize, f32)>> = HashMap::new();
        for item in item_results.iter() {
            if let Some(score) = self.score(item) {
                if score >= self.min_score {
                    by_category
                        .entry(item.category.clone())
                        .or_default()
                        .push((item.item_id, score));
                }
            }
        }

        let mut keep = HashSet::new();
        for (_, mut candidates) in by_category {
            // Higher score first; equal score keeps the smaller item_id.
            candidates.sort_by(|a, b| b.1.total_cmp(&a.1).then(a.0.cmp(&b.0)));
            for (item_id, _) in candidates.into_iter().take(self.max_per_category) {
                keep.insert(item_id);
            }
        }

        if *PPLCORE_RS_DESCRIBE {
            for item in item_results.iter() {
                describe_filter(
                    self.name.clone(),
                    item.item_id,
                    keep.contains(&item.item_id),
                    internal_info,
                );
            }
        }
        item_results.retain(|item| keep.contains(&item.item_id));
    }
}

register_filter_v2!("[lab]category_quota_filter", CategoryQuotaFilter);
