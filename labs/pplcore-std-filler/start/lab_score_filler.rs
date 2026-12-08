// START VERSION — registers correctly but writes the wrong regression domain.
// Copy to pplcore-rs-std/src/models/lab_score_filler.rs.
use crate::models::{Filler, FillerRegistry};
use crate::prelude::*;
use crate::register;
use blob_proxy::BlobProxy;
use flow_message::algo_base::Regression;
use std::sync::Arc;

pub struct LabScoreFiller;

impl LabScoreFiller {
    fn new(_arg: flow_rs::Arg) -> flow_rs::error::Result<Self> {
        Ok(Self)
    }
}

impl Filler for LabScoreFiller {
    fn fill_item(
        &self,
        _result_view: &crate::models::ResultView,
        _mat: &BlobProxy<f64>,
        _tag: &str,
        item_result: &mut ItemResult,
        _frame_height: usize,
        _frame_width: usize,
    ) {
        // BUG: consumer reads "lab_score"; this writes "wrong_score".
        item_result.regressed_results.insert(
            "wrong_score".to_owned(),
            Regression {
                tags: Arc::from(vec!["score".to_owned()]),
                scores: BlobProxy::from(vec![0.75f32]),
            },
        );
    }
}

register!(LabScoreFiller => FillerRegistry);
