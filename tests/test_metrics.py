import numpy as np
import pytest

from src.backtest.metrics import (
    compute_all_metrics,
    compute_lift,
    compute_ndcg,
    compute_precision_at_k,
    compute_recall_at_k,
)


def test_perfect_ranking_metrics():
    truth = [1, 1, 0, 0]
    scores = [0.9, 0.8, 0.2, 0.1]
    assert compute_precision_at_k(truth, scores, 2) == 1.0
    assert compute_recall_at_k(truth, scores, 2) == 1.0
    assert compute_lift(truth, scores, 2) == 2.0
    assert compute_ndcg(truth, scores, 4) == 1.0


@pytest.mark.parametrize(
    "truth,scores,k",
    [([], [], 1), ([1], [0.1, 0.2], 1), ([2], [0.1], 1), ([1], [np.nan], 1)],
)
def test_invalid_metric_inputs_raise(truth, scores, k):
    with pytest.raises(ValueError):
        compute_precision_at_k(truth, scores, k)


@pytest.mark.parametrize("k", [0, -1, 1.5, True, np.nan, "2"])
def test_invalid_cutoffs_raise(k):
    with pytest.raises(ValueError, match="positive integer"):
        compute_all_metrics([1], [1], [1, k])


def test_ties_and_large_cutoffs_share_a_single_ranking(monkeypatch):
    calls = []
    sort = np.argsort

    def counted(*args, **kwargs):
        calls.append(1)
        return sort(*args, **kwargs)

    monkeypatch.setattr(np, "argsort", counted)
    result = compute_all_metrics([0, 1, 1, 0], [1, 1, 0, 0], [8, np.int64(2), 1, 2])
    assert len(calls) == 1
    assert result["precision@1"] == 0
    assert result["recall@2"] == 0.5
    assert result["lift@2"] == 1.0
    assert result["precision@8"] == 0.5
    assert result["recall@8"] == 1.0
    second = 1 / np.log2(3)
    assert result["ndcg@8"] == pytest.approx((second + 0.5) / (1 + second))


def test_no_positives_or_no_cutoffs():
    assert set(compute_all_metrics([0, 0], [0.1, 0.2]).values()) == {0.0}
    assert compute_all_metrics([1], [1], []) == {}
