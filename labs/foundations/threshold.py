"""Teaching basics: JSON -> validation -> pure rule -> JSON; no real inference."""
import argparse
import json
import math


def select(scores, threshold):
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not math.isfinite(threshold):
        raise ValueError("threshold must be finite")
    if not isinstance(scores, list):
        raise ValueError("scores must be a list")
    result = []
    for score in scores:
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
            raise ValueError("score must be finite")
        if score > threshold:
            result.append(score)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as handle:
            data = json.load(handle)
        kept = select(data["scores"], data["threshold"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, "invalid input: " + str(exc) + "\n")
    print(json.dumps({"kept": kept, "count": len(kept)}))


if __name__ == "__main__":
    main()
