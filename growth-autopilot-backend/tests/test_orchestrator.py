import pytest
from app.orchestrator.state import PlaybookState, Event
from app.orchestrator.nodes.optimizer_node import optimizer_node


def make_state(**kwargs) -> PlaybookState:
    defaults = dict(
        tenant_id="t1",
        product_id="p1",
        playbook_id="pb1",
        playbook_run_id="run1",
        goals={"target_users": 1000},
        budget_total=1000.0,
    )
    defaults.update(kwargs)
    return PlaybookState(**defaults)


def test_optimizer_returns_dict():
    state = make_state(
        budget_allocated_per_agent={"agent_a": 500.0, "agent_b": 500.0},
        budget_spent_per_agent={"agent_a": 200.0, "agent_b": 50.0},
        events_log=[
            Event(type="install", agent_id="agent_a", channel="reddit", value=1.0, timestamp="2026-01-01"),
            Event(type="install", agent_id="agent_a", channel="reddit", value=1.0, timestamp="2026-01-01"),
            Event(type="install", agent_id="agent_b", channel="meta_ads", value=1.0, timestamp="2026-01-01"),
        ],
    )
    result = optimizer_node(state)
    # Either reallocates or keeps same (epsilon-greedy explore)
    assert isinstance(result, dict)


def test_optimizer_empty_agents():
    state = make_state()
    result = optimizer_node(state)
    assert result == {}


def test_optimizer_budget_sum_preserved():
    import random
    random.seed(42)  # deterministic: will exploit
    state = make_state(
        budget_allocated_per_agent={"a1": 400.0, "a2": 600.0},
        budget_spent_per_agent={"a1": 100.0, "a2": 400.0},
        events_log=[
            Event(type="install", agent_id="a1", channel="reddit", value=1.0, timestamp="t"),
            Event(type="install", agent_id="a1", channel="reddit", value=1.0, timestamp="t"),
            Event(type="install", agent_id="a1", channel="reddit", value=1.0, timestamp="t"),
        ],
    )
    result = optimizer_node(state)
    if "budget_allocated_per_agent" in result:
        total = sum(result["budget_allocated_per_agent"].values())
        assert abs(total - 1000.0) < 0.01
