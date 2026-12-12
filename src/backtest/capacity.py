"""Convert ranking metrics into an audit of feasible review capacities."""

from math import isfinite
from statistics import mean

from .engine import BacktestResult


def capacity_report(
    results: dict[str, BacktestResult],
    *,
    baseline: str = "popularity",
    hit_value: float = 1.0,
    review_cost: float = 0.0,
) -> list[dict]:
    """Compare methods on the exact same windows; no pooling overlapping cohorts.

    Utility is hypothetical, in user-supplied units per window. A review costs
    review_cost regardless of outcome, and only a hit earns hit_value.
    """
    if not isfinite(hit_value) or hit_value <= 0 or not isfinite(review_cost) or review_cost < 0:
        raise ValueError("Require finite hit_value > 0 and review_cost >= 0")
    if baseline not in results:
        raise ValueError("Missing baseline")
    reference = results[baseline].pred_details
    if not reference:
        return []
    cutoffs = sorted(int(k.split("@")[1]) for k in reference[0]["metrics"] if k.startswith("precision@"))

    def cohorts(details):
        return [(r["window"], r["n_pred"], r["n_pos"]) for r in details]

    rows = []
    for method, result in results.items():
        if cohorts(result.pred_details) != cohorts(reference):
            raise ValueError(f"Unmatched windows for {method}")
        for k in cutoffs:
            budgets, hits, gains, utilities = [], [], [], []
            for row, ref in zip(result.pred_details, reference, strict=True):
                slots = min(row["n_pred"], k)
                key = f"precision@{k}"
                found = round(row["metrics"][key] * slots)
                reference_hits = round(ref["metrics"][key] * slots)
                budgets.append(slots)
                hits.append(found)
                gains.append(found - reference_hits)
                utilities.append(hit_value * found - review_cost * slots)
            rows.append({
                "method": method,
                "baseline": baseline,
                "cutoff": k,
                "windows": len(budgets),
                "mean_reviewed": mean(budgets),
                "mean_hits": mean(hits),
                "mean_extra_hits": mean(gains),
                "worst_extra_hits": min(gains),
                "wins": sum(gain > 0 for gain in gains),
                "ties": gains.count(0),
                "losses": sum(gain < 0 for gain in gains),
                "mean_utility": mean(utilities),
                "worst_utility": min(utilities),
                "break_even_cost_per_review": hit_value * sum(hits) / sum(budgets),
            })
    return rows
