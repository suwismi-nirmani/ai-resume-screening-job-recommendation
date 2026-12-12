import pytest

from evaluation.evaluate import evaluate, f1, precision_at_k, recall_at_k, top_k_hit

RANKED = ["A", "B", "C", "D", "E"]
RELEVANT = {"A", "C", "F"}


def test_precision_at_k():
    assert precision_at_k(RANKED, RELEVANT, 5) == pytest.approx(2 / 5)


def test_recall_at_k():
    assert recall_at_k(RANKED, RELEVANT, 5) == pytest.approx(2 / 3)


def test_f1():
    assert f1(0.4, 2 / 3) == pytest.approx(0.5)
    assert f1(0, 0) == 0


def test_top_k_hit():
    assert top_k_hit(RANKED, RELEVANT, 1) == 1.0
    assert top_k_hit(RANKED, {"E"}, 3) == 0.0


def test_full_evaluation_runs():
    summary = evaluate([3, 5])["summary"]
    assert summary["resumes"] >= 10
    # Guard against regressions in the matching model.
    assert summary["top3_accuracy"] >= 0.9
