// Teaching program; standard library only, no MegFlow dependency.
fn select(scores: &[f64], threshold: f64) -> Result<Vec<f64>, &'static str> {
    if !threshold.is_finite() || scores.iter().any(|s| !s.is_finite()) {
        return Err("scores and threshold must be finite");
    }
    Ok(scores
        .iter()
        .copied()
        .filter(|score| *score > threshold)
        .collect())
}

fn main() {
    match select(&[0.4, 0.5, 0.8], 0.5) {
        Ok(kept) => println!("kept={kept:?}, count={}", kept.len()),
        Err(message) => eprintln!("{message}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn strict_boundary() {
        assert_eq!(select(&[0.4, 0.5, 0.8], 0.5), Ok(vec![0.8]));
    }
    #[test]
    fn empty() {
        assert_eq!(select(&[], 0.5), Ok(vec![]));
    }
    #[test]
    fn nonfinite() {
        assert!(select(&[f64::NAN], 0.5).is_err());
    }
}
