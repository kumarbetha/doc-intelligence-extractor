"""Field-by-field labeled accuracy evaluation for strict JSON document extraction."""

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from src.pipeline import extract_structured_fields

ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "eval" / "labeled_dataset.json"
SAMPLE_DIR = ROOT / "sample_data"


def _get_nested(payload: dict[str, Any], dotted_key: str) -> Any:
    current: Any = payload
    for part in dotted_key.split("."):
        current = current.get(part) if isinstance(current, dict) else None
    return current


def evaluate(dataset_path: Path = DATASET_PATH) -> dict[str, Any]:
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    total_fields = 0
    correct_fields = 0
    per_field: dict[str, list[bool]] = {}

    for case in cases:
        raw_text = (SAMPLE_DIR / case["file"]).read_text(encoding="utf-8")
        doc = extract_structured_fields(
            document_id=case["file"],
            raw_text=raw_text,
            tenant_id="eval-tenant",
        )
        dump = doc.model_dump()
        for field_key, expected_val in case["expected"].items():
            actual_val = _get_nested(dump, field_key)
            matched = actual_val == expected_val
            total_fields += 1
            correct_fields += int(matched)
            per_field.setdefault(field_key, []).append(matched)

    field_accuracy = {
        k: round(sum(v) / len(v), 4) for k, v in sorted(per_field.items())
    }
    overall = round(correct_fields / total_fields, 4) if total_fields else 1.0
    return {
        "total_fields": total_fields,
        "correct_fields": correct_fields,
        "overall_accuracy": overall,
        "per_field_accuracy": field_accuracy,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-accuracy", type=float, default=0.90)
    args = parser.parse_args()

    report = evaluate()
    print(json.dumps(report, indent=2))
    if report["overall_accuracy"] < args.min_accuracy:
        print("FAILED: Extraction accuracy below threshold.", file=sys.stderr)
        return 1
    print("PASSED: Field-level extraction accuracy meets threshold.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
