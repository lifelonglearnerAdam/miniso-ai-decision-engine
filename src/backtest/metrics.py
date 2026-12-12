"""Binary ranking metrics for the time-machine backtest.

One stable score sort serves all cutoffs. Ties preserve input order, and a
cutoff larger than the sample uses the sample size as its denominator.
"""

from collections.abc import Sequence
from numbers import Integral

import numpy as np


def compute_all_metrics(
    y_true: Sequence[int],
    y_score: Sequence[float],
    ks: list[int] | None = None,
) -> dict[str, float]:
    """Compute precision, recall, lift and binary NDCG at each requested k."""
    if ks is None:
        ks = [5, 10, 20, 50]
    if len(ks) == 0:
        return {}
    for k in ks:
        if isinstance(k, bool) or not isinstance(k, Integral) or k <= 0:
            raise ValueError("k must be a positive integer")

    truth = np.asarray(y_true)
    scores = np.asarray(y_score, dtype=float)
    if truth.ndim != 1 or scores.ndim != 1:
        raise ValueError("y_true and y_score must be one-dimensional")
    if len(truth) == 0:
        raise ValueError("y_true and y_score must not be empty")
    if len(truth) != len(scores):
        raise ValueError("y_true and y_score must have the same length")
    if not np.isfinite(scores).all():
        raise ValueError("y_score contains NaN or infinite values")
    if not np.isin(truth, [0, 1]).all():
        raise ValueError("y_true must contain binary labels 0 or 1")

    size = len(truth)
    limit = min(int(max(ks)), size)
    positives = int(np.count_nonzero(truth))
    order = np.argsort(-scores, kind="stable")[:limit]
    ranked = truth[order].astype(int)
    hits = np.cumsum(ranked)
    discounts = 1.0 / np.log2(np.arange(limit, dtype=float) + 2)
    gains = np.cumsum(ranked * discounts)
    # For binary relevance the ideal ranking starts with all the positives.
    ideal = np.cumsum(discounts)

    metrics = {}
    for k in ks:
        count = min(int(k), size)
        found = int(hits[count - 1])
        precision = found / count
        metrics[f"precision@{k}"] = precision
        metrics[f"recall@{k}"] = found / positives if positives else 0.0
        metrics[f"lift@{k}"] = precision / (positives / size) if positives else 0.0
        metrics[f"ndcg@{k}"] = (
            float(gains[count - 1] / ideal[min(count, positives) - 1]) if positives else 0.0
        )
    return metrics


def compute_precision_at_k(y_true: Sequence[int], y_score: Sequence[float], k: int = 20) -> float:
    """Fraction of the top k that are positives."""
    return compute_all_metrics(y_true, y_score, [k])[f"precision@{k}"]


def compute_lift(y_true: Sequence[int], y_score: Sequence[float], k: int = 20) -> float:
    """Precision at k divided by population prevalence, or zero without positives."""
    return compute_all_metrics(y_true, y_score, [k])[f"lift@{k}"]


def compute_recall_at_k(y_true: Sequence[int], y_score: Sequence[float], k: int = 20) -> float:
    """Fraction of all positives recovered in the top k."""
    return compute_all_metrics(y_true, y_score, [k])[f"recall@{k}"]


def compute_ndcg(y_true: Sequence[int], y_score: Sequence[float], k: int = 20) -> float:
    """Discounted gain relative to a perfect binary ranking at k."""
    return compute_all_metrics(y_true, y_score, [k])[f"ndcg@{k}"]
