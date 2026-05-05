import pytest
from app.services.scoring_service import compute_composite_score, compute_derived_metrics


def test_score_range_always_0_to_1():
    for cac in [0, 1, 5, 100]:
        for roas in [0, 1, 4, 20]:
            score = compute_composite_score({
                "cac": cac, "roas": roas, "error_rate": 0.0,
                "approval_override_rate": 0.0, "policy_violation_count": 0,
            })
            assert 0.0 <= score <= 1.0, f"Score out of range for cac={cac}, roas={roas}: {score}"


def test_perfect_agent_scores_high():
    score = compute_composite_score({
        "cac": 0.0, "roas": 4.0, "error_rate": 0.0,
        "approval_override_rate": 0.0, "policy_violation_count": 0,
    })
    assert score >= 0.9


def test_bad_agent_scores_low():
    score = compute_composite_score({
        "cac": 50.0, "roas": 0.0, "error_rate": 0.5,
        "approval_override_rate": 0.8, "policy_violation_count": 10,
    })
    assert score < 0.2


def test_lower_cac_increases_score():
    score_high_cac = compute_composite_score({"cac": 5.0, "roas": 2.0, "error_rate": 0.05, "approval_override_rate": 0.1, "policy_violation_count": 0})
    score_low_cac = compute_composite_score({"cac": 0.5, "roas": 2.0, "error_rate": 0.05, "approval_override_rate": 0.1, "policy_violation_count": 0})
    assert score_low_cac > score_high_cac


def test_higher_roas_increases_score():
    s1 = compute_composite_score({"cac": 2.0, "roas": 1.0, "error_rate": 0.05, "approval_override_rate": 0.1, "policy_violation_count": 0})
    s2 = compute_composite_score({"cac": 2.0, "roas": 4.0, "error_rate": 0.05, "approval_override_rate": 0.1, "policy_violation_count": 0})
    assert s2 > s1


def test_derived_metrics_with_zero_cost():
    metrics = compute_derived_metrics(0, 0, 0, 1000, 50, 10, 200.0)
    assert metrics["reach_efficiency"] == 0.0
    assert metrics["cac"] == 0.0


def test_derived_metrics_normal():
    metrics = compute_derived_metrics(50.0, 5.0, 2.0, 10000, 300, 50, 300.0)
    total_cost = 57.0
    assert abs(metrics["reach_efficiency"] - 10000 / total_cost) < 0.01
    assert abs(metrics["cac"] - total_cost / 50) < 0.01
    assert abs(metrics["roas"] - 300.0 / total_cost) < 0.01
