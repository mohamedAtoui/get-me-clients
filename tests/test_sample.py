from pathlib import Path

from src.lead_finder.sample import evaluate_pairs


def test_author_labelled_pairs_keep_known_failure_modes_visible():
    report = evaluate_pairs(Path(__file__).parents[1] / "fixtures/dedup-pairs.json")
    assert report["pairs"] == 12
    assert sum(report["counts"].values()) == 12
    outcomes = {row["id"]: row["outcome"] for row in report["results"]}
    assert outcomes["different-city"] == "true_negative"
    assert outcomes["shared-switchboard"] == "false_positive"
    assert outcomes["misspelling-too-large"] == "false_negative"
