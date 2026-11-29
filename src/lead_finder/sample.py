"""Offline examples and author-labelled deduplication diagnostics; no provider calls."""

import argparse
import json
from pathlib import Path

from .exporters.excel import ExcelExporter
from .models import Lead
from .processors.deduplicator import Deduplicator
from .processors.normalizer import PhoneNormalizer
from .processors.qualifier import LeadQualifier

ROOT = Path(__file__).resolve().parents[2]


def evaluate_pairs(path):
    fixture = json.loads(path.read_text())
    normalizer, deduplicator = PhoneNormalizer(), Deduplicator()
    counts = {"true_positive": 0, "false_positive": 0, "true_negative": 0, "false_negative": 0}
    rows = []
    for pair in fixture["pairs"]:
        leads = [Lead.model_validate(pair[key]) for key in ("a", "b")]
        for lead in leads:
            if lead.phone:
                lead.phone = normalizer.normalize(lead.phone)
        merged = len(deduplicator.deduplicate(leads)) == 1
        key = (
            ("true_positive" if pair["same"] else "false_positive")
            if merged
            else ("false_negative" if pair["same"] else "true_negative")
        )
        counts[key] += 1
        rows.append(
            {"id": pair["id"], "expected_same": pair["same"], "merged": merged, "outcome": key}
        )
    return {"scope": fixture["description"], "pairs": len(rows), "counts": counts, "results": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs/example"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    inputs = json.loads((ROOT / "examples/sample-listings.json").read_text())
    leads = [Lead.model_validate(row) for row in inputs]
    for lead in leads:
        if lead.phone:
            lead.phone = PhoneNormalizer().normalize(lead.phone)
    unique = Deduplicator().deduplicate(leads)
    qualified = LeadQualifier().qualify_all(unique)
    (args.out / "sample.xlsx").write_bytes(ExcelExporter().export(qualified))
    (args.out / "sample.json").write_text(
        json.dumps([lead.model_dump(mode="json") for lead in qualified], indent=2) + "\n"
    )
    (args.out / "dedup-report.json").write_text(
        json.dumps(evaluate_pairs(ROOT / "fixtures/dedup-pairs.json"), indent=2) + "\n"
    )
    print(args.out)


if __name__ == "__main__":
    main()
