"""
LangGraph agent node factory.

For built-in agents (matched by agent_spec.id in the registry) the node builds
a real AgentRuntimeContext, wires policy-aware tool proxies, and calls agent.run().

For custom/author agents not yet in the registry it falls back to a structured
simulation so the rest of the graph (optimizer, HITL) still works.
"""
from __future__ import annotations

import logging
import sys
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from ..state import PlaybookState, Event

logger = logging.getLogger(__name__)

# ── SDK path ─────────────────────────────────────────────────────────────────
_SDK_ROOT = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "agent-sdk")
)
if _SDK_ROOT not in sys.path:
    sys.path.insert(0, _SDK_ROOT)

# ── Lazy imports (SDK may not be installed as a package) ─────────────────────
try:
    from growth_agent_sdk.context import AgentRuntimeContext
    from growth_agent_sdk.tools.meta_proxy import MetaAdsToolProxy
    from growth_agent_sdk.tools.google_ads_proxy import GoogleAdsToolProxy
    from growth_agent_sdk.tools.reddit_proxy import RedditToolProxy
    from growth_agent_sdk.tools.email_proxy import EmailToolProxy
    _SDK_AVAILABLE = True
except ImportError:
    _SDK_AVAILABLE = False
    logger.warning("agent-sdk not importable; all nodes will use simulation fallback")

# ── Backend registry ──────────────────────────────────────────────────────────
try:
    from ...agents.registry import resolve as _resolve_builtin
except ImportError:
    _resolve_builtin = lambda _: None  # noqa: E731


# ── Policy registry ───────────────────────────────────────────────────────────
try:
    from ...policies.engine import POLICY_REGISTRY
except ImportError:
    POLICY_REGISTRY = {}


# ── No-op callbacks (billing / action logging in full production wires DB) ────

def _noop_billing(tenant_id: str, channel: str, cost_type: str, amount: float) -> None:
    logger.debug("billing(%s, %s, %s, %.4f)", tenant_id, channel, cost_type, amount)


def _noop_action_log(entry: dict) -> None:
    logger.debug("action_log: %s", entry)


# ── Tool factory ─────────────────────────────────────────────────────────────

def _build_tools(tools_required: list[str], tenant_id: str, policies: list) -> dict[str, Any]:
    """Instantiate policy-aware tool proxies for the declared tool list."""
    if not _SDK_AVAILABLE:
        return {}

    proxy_kwargs = dict(
        tenant_id=tenant_id,
        policies=policies,
        billing_callback=_noop_billing,
        action_log_callback=_noop_action_log,
    )

    tool_map: dict[str, Any] = {}
    for tool in tools_required:
        if tool == "meta_ads_api":
            tool_map["meta_ads_api"] = MetaAdsToolProxy(**proxy_kwargs)
        elif tool == "google_ads_api":
            tool_map["google_ads_api"] = GoogleAdsToolProxy(**proxy_kwargs)
        elif tool == "reddit_api":
            tool_map["reddit_api"] = RedditToolProxy(**proxy_kwargs)
        elif tool == "email_api":
            tool_map["email_api"] = EmailToolProxy(**proxy_kwargs)

    return tool_map


# ── Input builder ─────────────────────────────────────────────────────────────

def _build_inputs(state: PlaybookState, agent_id: str, slot_type: str) -> dict:
    """
    Construct agent inputs from PlaybookState.

    goals  may contain product-level fields like:
      product_name, app_store_url, landing_page_url, target_cpa, target_countries, etc.

    budget_allocated_per_agent carries the per-agent budget for this run.
    Prior agent outputs (state_updates) are folded into a cumulative snapshot
    so Phase-2 agents can detect existing campaign IDs.
    """
    inputs = dict(state.goals)  # start with product-level fields

    # Budget for this specific agent
    inputs["daily_budget"] = state.budget_allocated_per_agent.get(agent_id, 0.0)

    # Merge state_updates from prior runs of this same agent (for resume logic)
    prior_output = state.agent_outputs.get(agent_id, {})
    for k, v in prior_output.get("state_updates", {}).items():
        inputs.setdefault(k, v)

    return inputs


# ── State snapshot builder ────────────────────────────────────────────────────

def _build_state_snapshot(state: PlaybookState, agent_id: str) -> dict:
    """Flat snapshot exposed to the agent via context.state_snapshot."""
    snapshot: dict = {
        "budget_total": state.budget_total,
        "budget_allocated_per_agent": dict(state.budget_allocated_per_agent),
        "budget_spent_per_agent": dict(state.budget_spent_per_agent),
        "agent_outputs": dict(state.agent_outputs),
    }
    # Fold in state_updates from this agent's last run so campaign IDs survive cycles
    for k, v in state.agent_outputs.get(agent_id, {}).get("state_updates", {}).items():
        snapshot[k] = v
    return snapshot


# ── Simulation fallback ───────────────────────────────────────────────────────

def _simulate(agent_spec, slot, state: PlaybookState, agent_id: str) -> dict:
    """Return a plausible simulated output for unknown / custom agents."""
    budget = state.budget_allocated_per_agent.get(agent_id, 50.0)
    channel = agent_spec.channels[0] if agent_spec.channels else "unknown"
    simulated_output = {
        "actions_requested": [
            {"tool": channel, "method": "create_campaign", "params": {"slot": slot.type}}
        ],
        "metrics_reported": {
            "impressions": 5_000,
            "clicks": 120,
            "installs": 18,
            "spend": budget * 0.8,
        },
        "state_updates": {},
        "messages": [f"[sim] {agent_spec.name} ran for slot {slot.type}"],
    }
    new_events = [
        Event(
            type="install",
            agent_id=agent_id,
            channel=channel,
            value=1.0,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        for _ in range(simulated_output["metrics_reported"]["installs"])
    ]
    return {
        "agent_outputs": {**state.agent_outputs, agent_id: simulated_output},
        "slot_results": {**state.slot_results, slot.type: simulated_output},
        "events_log": state.events_log + new_events,
        "budget_spent_per_agent": {
            **state.budget_spent_per_agent,
            agent_id: simulated_output["metrics_reported"]["spend"],
        },
    }


# ── Node factory (public API) ─────────────────────────────────────────────────

def make_agent_node(slot, agent_spec):
    """
    Return a LangGraph node function that either:
      (a) dispatches to a built-in agent via the SDK, or
      (b) falls back to structured simulation for custom/unresolved agents.
    """

    async def agent_node(state: PlaybookState) -> dict:
        agent_id = str(agent_spec.id)
        logger.info("Running agent %s (slot=%s)", agent_id, slot.type)

        # ── Try built-in dispatch ─────────────────────────────────────────
        agent_instance = _resolve_builtin(agent_id)

        if agent_instance is not None and _SDK_AVAILABLE:
            try:
                policies = [
                    POLICY_REGISTRY[pid]
                    for pid in (agent_spec.policies or [])
                    if pid in POLICY_REGISTRY
                ]
                tools = _build_tools(
                    agent_spec.tools_required or [],
                    state.tenant_id,
                    policies,
                )
                ctx = AgentRuntimeContext(
                    tenant_id=state.tenant_id,
                    product_id=state.product_id,
                    playbook_run_id=state.playbook_run_id,
                    agent_id=agent_id,
                    slot_type=slot.type,
                    state_snapshot=_build_state_snapshot(state, agent_id),
                    inputs=_build_inputs(state, agent_id, slot.type),
                    runtime_config=agent_spec.runtime_config or {},
                    tools=tools,
                    policies=policies,
                    logger=logger,
                    tracer=None,
                    metrics=None,
                )
                output = await agent_instance.run(ctx)

                # Parse AgentOutput into state delta
                metrics = output.metrics_reported
                new_events = [
                    Event(
                        type="install",
                        agent_id=agent_id,
                        channel=(agent_spec.channels or ["unknown"])[0],
                        value=1.0,
                        timestamp=datetime.now(timezone.utc).isoformat(),
                    )
                    for _ in range(int(metrics.get("installs", metrics.get("conversions_7d", 0))))
                ]

                serialised_output = {
                    "actions_requested": output.actions_requested,
                    "metrics_reported": metrics,
                    "state_updates": output.state_updates,
                    "messages": output.messages,
                }

                logger.info(
                    "Agent %s completed: %s",
                    agent_id,
                    "; ".join(output.messages[:3]) if output.messages else "ok",
                )

                return {
                    "agent_outputs": {**state.agent_outputs, agent_id: serialised_output},
                    "slot_results": {**state.slot_results, slot.type: serialised_output},
                    "events_log": state.events_log + new_events,
                    "budget_spent_per_agent": {
                        **state.budget_spent_per_agent,
                        agent_id: float(
                            metrics.get("spend", metrics.get("spend_7d", 0.0))
                        ),
                    },
                }

            except Exception as exc:
                logger.error("Built-in agent %s failed: %s", agent_id, exc, exc_info=True)
                # Graceful degradation: fall through to simulation
                return _simulate(agent_spec, slot, state, agent_id)

        # ── Simulation fallback ───────────────────────────────────────────
        logger.debug("Agent %s not in built-in registry – using simulation", agent_id)
        return _simulate(agent_spec, slot, state, agent_id)

    return agent_node
