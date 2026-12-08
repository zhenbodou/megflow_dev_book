//! Teaching business rule only; no MegFlow/MPP dependency and no device inference.

#[derive(Debug, PartialEq)]
pub struct Decision {
    pub pass_count: usize,
    pub reduced_score: Option<f64>,
    pub passed: bool,
}

pub fn evaluate(scores: &[f64], threshold: f64, min_count: usize) -> Decision {
    let mut result = Decision {
        pass_count: 0,
        reduced_score: None,
        passed: false,
    };
    if !threshold.is_finite() || min_count == 0 {
        return result;
    }
    for &score in scores.iter().filter(|s| s.is_finite()) {
        result.reduced_score = Some(result.reduced_score.map_or(score, |old| old.max(score)));
        if score > threshold {
            result.pass_count += 1;
        }
    }
    result.passed = result.pass_count >= min_count;
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn empty_is_rejected() {
        assert!(!evaluate(&[], 0.5, 2).passed);
    }
    #[test]
    fn one_is_rejected() {
        assert!(!evaluate(&[0.9], 0.5, 2).passed);
    }
    #[test]
    fn two_pass() {
        assert!(evaluate(&[0.6, 0.9], 0.5, 2).passed);
    }
    #[test]
    fn four_pass() {
        assert_eq!(evaluate(&[0.6; 4], 0.5, 2).pass_count, 4);
    }
    #[test]
    fn boundary_is_strict() {
        assert_eq!(evaluate(&[0.5, 0.6], 0.5, 2).pass_count, 1);
    }
    #[test]
    fn maximum_is_preserved() {
        assert_eq!(evaluate(&[0.6, 0.9], 0.5, 2).reduced_score, Some(0.9));
    }
    #[test]
    fn nonfinite_scores_are_ignored() {
        assert_eq!(
            evaluate(&[f64::NAN, f64::INFINITY, 0.8], 0.5, 2).pass_count,
            1
        );
    }
    #[test]
    fn invalid_threshold_is_rejected() {
        assert!(!evaluate(&[0.9; 4], f64::NAN, 2).passed);
    }
    #[test]
    fn zero_count_is_rejected() {
        assert!(!evaluate(&[], 0.5, 0).passed);
    }
    #[test]
    fn more_than_available_is_rejected() {
        assert!(!evaluate(&[0.9; 2], 0.5, 3).passed);
    }
}
