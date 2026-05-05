DEFAULT_WEIGHTS = {
    "cac": 0.30,
    "roas": 0.30,
    "error_rate": 0.15,
    "approval_override_rate": 0.15,
    "policy_violations": 0.10,
}


def compute_composite_score(metrics: dict, weights: dict | None = None) -> float:
    """
    Returns a score in [0.0, 1.0].
    Lower CAC, higher ROAS, fewer violations → higher score.
    """
    w = weights or DEFAULT_WEIGHTS

    def inv(val: float, ref: float) -> float:
        return max(0.0, 1.0 - val / ref)

    def norm(val: float, ref: float) -> float:
        return min(1.0, val / ref)

    score = (
        w["cac"] * inv(metrics.get("cac", 0.0), 5.0)
        + w["roas"] * norm(metrics.get("roas", 0.0), 4.0)
        + w["error_rate"] * inv(metrics.get("error_rate", 0.0), 0.1)
        + w["approval_override_rate"] * inv(metrics.get("approval_override_rate", 0.0), 0.2)
        + w["policy_violations"] * inv(float(metrics.get("policy_violation_count", 0)), 5.0)
    )
    return round(min(1.0, max(0.0, score)), 4)


def compute_derived_metrics(
    ad_spend: float,
    compute_cost: float,
    api_cost: float,
    impressions: int,
    clicks: int,
    installs: int,
    revenue: float,
) -> dict:
    total_cost = ad_spend + compute_cost + api_cost
    return {
        "reach_efficiency": impressions / total_cost if total_cost > 0 else 0.0,
        "click_efficiency": clicks / total_cost if total_cost > 0 else 0.0,
        "cac": total_cost / installs if installs > 0 else 0.0,
        "roas": revenue / total_cost if total_cost > 0 else 0.0,
    }
