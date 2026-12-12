import pytest

from src.backtest.capacity import capacity_report
from src.backtest.engine import BacktestResult


def fixture(scores, start=0):
    details = [
        {"window": i + start, "n_pred": 2, "n_pos": 1, "metrics": {"precision@1": p, "precision@5": 0.5}}
        for i, p in enumerate(scores)
    ]
    return BacktestResult({}, [], {}, details)


def test_capacity_is_paired_and_limits_budget_to_available_products():
    results = {"model": fixture([1, 0, 1]), "popularity": fixture([0, 1, 1])}
    first, large, *_ = capacity_report(results, hit_value=10, review_cost=3)
    assert [first[k] for k in ("wins", "ties", "losses")] == [1, 1, 1]
    assert first["worst_extra_hits"] == -1
    assert first["worst_utility"] == -3
    assert large["mean_reviewed"] == 2
    assert large["mean_utility"] == 4
    assert large["break_even_cost_per_review"] == 5


def test_mismatched_windows_are_not_compared():
    with pytest.raises(ValueError, match="Unmatched"):
        capacity_report({"model": fixture([1]), "popularity": fixture([1], 1)})
    assert capacity_report({"popularity": fixture([])}) == []


@pytest.mark.parametrize("cost", [-1, float("nan"), float("inf")])
def test_invalid_cost(cost):
    with pytest.raises(ValueError):
        capacity_report({}, review_cost=cost)
