// START VERSION — strict mode still accepts unknown pipeline names.
// Copy to glider-service/glider-service/src/pipeline_selection.rs.
use super::error::Result;

pub fn select_pipeline_name(
    _name: &str,
    _available: &[String],
    _strict: bool,
) -> Result<()> {
    Ok(())
}

pub fn strict_selection_enabled() -> bool {
    false
}
