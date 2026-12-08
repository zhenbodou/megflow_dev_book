// SOLUTION — strict mode rejects names absent from the registered pipeline list.
// Copy to glider-service/glider-service/src/pipeline_selection.rs.
use super::error::{Error, Result};

pub fn select_pipeline_name(name: &str, available: &[String], strict: bool) -> Result<()> {
    if !strict || available.iter().any(|candidate| candidate == name) {
        return Ok(());
    }
    Err(Error::Failure(format!(
        "strict pipeline selection: unknown pipeline {:?}; available={:?}",
        name, available
    )))
}

pub fn strict_selection_enabled() -> bool {
    std::env::var("GLIDER_STRICT_PIPELINE_NAME").is_ok()
}
