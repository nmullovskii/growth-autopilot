"""
Cross-channel Orchestration & Budget Optimizer – "The Brain"
Compatible slot type: optimizer  (role="optimizer")

Reads aggregated metrics from all active agents in PlaybookState and reallocates
budget using a softmax scoring approach:

  score(agent) = w_roas * normalized_roas  -  w_cpa * normalized_cpa

Budget shifts are clamped to ±20 % per day to avoid volatility. Agents in their
learning phase (days_running < 7 or conversions < threshold) are shielded from
budget cuts so they have a fair chance to accumulate signal.

Outputs:
  - Updated budget_allocated_per_agent
  - Human-readable reallocation summary
  - Recommendations list (e.g. "pause google_youtube if CPV stays high")
"""
from __future__ import annotations

import math
from typing import Any

from growth_agent_sdk import BaseAgent, AgentSpec, AgentRuntimeContext, AgentOutput

_W_ROAS = 0.6
_W_CPA = 0.4
_MAX_DAILY_SHIFT = 0.20       # max ±20 % budget change per optimization cycle
_LEARNING_MIN_DAYS = 7
_LEARNING_MIN_CONVERSIONS = 20
_MIN_SPEND_FOR_EVAL = 10.0    # skip scoring if agent spent less than €10


def _softmax(scores: dict[str, float], temperature: float = 1.0) -> dict[str, float]:
    """Convert raw scores to allocation probabilities via softmax."""
    if not scores:
        return {}
    max_s = max(scores.values())
    exps = {k: math.exp((v - max_s) / temperature) for k, v in scores.items()}
    total = sum(exps.values())
    return {k: v / total for k, v in exps.items()}


def _safe_div(numerator: float, denominator: float, fallback: float = 0.0) -> float:
    return numerator / denominator if denominator else fallback


class CrossChannelOrchestratorAgent(BaseAgent):
    spec = AgentSpec(
        id="cross-channel-orchestrator-v1",
        version="1.0.0",
        author_id="system",
        name="Cross-channel Orchestration & Budget Optimizer",
        description=(
            "The platform brain: reads live CPA/ROAS metrics from all active agents and "
            "reallocates budget toward top performers using softmax scoring. Protects "
            "learning-phase agents from premature cuts."
        ),
        role="optimizer",
        compatible_slot_types=["optimizer"],
        channels=["meta_ads", "google_ads", "reddit", "email"],
        input_schema={
            "type": "object",
            "properties": {
                "budget_total": {"type": "number"},
                "agent_metrics": {
                    "type": "object",
                    "description": "Keyed by agent_id: {spend, conversions, revenue, days_running}",
                    "additionalProperties": {
                        "type": "object",
                        "properties": {
                            "spend": {"type": "number"},
                            "conversions": {"type": "number"},
                            "revenue": {"type": "number"},
                            "days_running": {"type": "integer"},
                        },
                    },
                },
                "current_allocations": {
                    "type": "object",
                    "description": "Current budget_allocated_per_agent map",
                },
            },
            "required": ["budget_total", "current_allocations"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "new_allocations": {"type": "object"},
                "reallocation_summary": {"type": "array", "items": {"type": "string"}},
                "recommendations": {"type": "array", "items": {"type": "string"}},
            },
        },
        runtime_config_schema={
            "type": "object",
            "properties": {
                "temperature": {
                    "type": "number",
                    "default": 1.0,
                    "description": "Softmax temperature: higher = more exploration",
                },
                "w_roas": {"type": "number", "default": 0.6},
                "w_cpa": {"type": "number", "default": 0.4},
            },
        },
        tools_required=[],
        policies=[],
    )

    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        inputs = context.inputs
        config = context.runtime_config
        state = context.state_snapshot

        budget_total: float = float(
            inputs.get("budget_total") or state.get("budget_total", 0.0)
        )
        current_alloc: dict[str, float] = (
            inputs.get("current_allocations")
            or state.get("budget_allocated_per_agent", {})
        )
        agent_metrics: dict[str, Any] = (
            inputs.get("agent_metrics")
            or self._extract_metrics_from_state(state)
        )

        temperature: float = float(config.get("temperature", 1.0))
        w_roas: float = float(config.get("w_roas", _W_ROAS))
        w_cpa: float = float(config.get("w_cpa", _W_CPA))

        agent_ids = list(current_alloc.keys())
        if not agent_ids or budget_total <= 0:
            return AgentOutput(
                actions_requested=[],
                metrics_reported={"status": "no_agents_or_budget"},
                state_updates={},
                messages=["No active agents or zero budget – skipping optimisation."],
            )

        # ── Score each agent ─────────────────────────────────────────────────
        scores: dict[str, float] = {}
        shielded: set[str] = set()
        recommendations: list[str] = []

        raw_cpas: dict[str, float] = {}
        raw_roas: dict[str, float] = {}

        for aid in agent_ids:
            m = agent_metrics.get(aid, {})
            spend = float(m.get("spend", 0.0))
            conversions = float(m.get("conversions", 0.0))
            revenue = float(m.get("revenue", 0.0))
            days_running = int(m.get("days_running", 0))

            cpa = _safe_div(spend, conversions, fallback=float("inf"))
            roas = _safe_div(revenue, spend, fallback=0.0)
            raw_cpas[aid] = cpa
            raw_roas[aid] = roas

            # Shield learning-phase agents from cuts
            if days_running < _LEARNING_MIN_DAYS or conversions < _LEARNING_MIN_CONVERSIONS:
                shielded.add(aid)
                continue

            if spend < _MIN_SPEND_FOR_EVAL:
                shielded.add(aid)
                continue

            scores[aid] = w_roas * roas - w_cpa * (1.0 / max(cpa, 0.01))

        # All agents are shielded or unscored → hold current allocations
        if not scores:
            return AgentOutput(
                actions_requested=[],
                metrics_reported={"status": "all_shielded_or_insufficient_data"},
                state_updates={},
                messages=["All agents in learning phase or below spend threshold. Holding allocations."],
            )

        # ── Softmax → new proportions ────────────────────────────────────────
        probs = _softmax(scores, temperature=temperature)

        # Shielded agents keep their current share; redistribute remaining budget
        shielded_budget = sum(current_alloc.get(aid, 0.0) for aid in shielded)
        free_budget = budget_total - shielded_budget

        new_alloc: dict[str, float] = {aid: current_alloc.get(aid, 0.0) for aid in shielded}
        for aid, prob in probs.items():
            target = free_budget * prob
            current = current_alloc.get(aid, 0.0)
            # Clamp: max shift is ±20 % of current allocation
            max_shift = current * _MAX_DAILY_SHIFT
            new_alloc[aid] = max(0.0, min(current + max_shift, max(current - max_shift, target)))

        # Normalise to preserve total budget exactly
        total_new = sum(new_alloc.values())
        if total_new > 0:
            new_alloc = {k: round(v * budget_total / total_new, 2) for k, v in new_alloc.items()}

        # ── Build human-readable summary ─────────────────────────────────────
        summary: list[str] = []
        for aid in agent_ids:
            old = current_alloc.get(aid, 0.0)
            new = new_alloc.get(aid, old)
            delta_pct = ((new - old) / old * 100) if old else 0.0
            direction = "↑" if delta_pct > 0.5 else ("↓" if delta_pct < -0.5 else "→")
            cpa_str = f"€{raw_cpas[aid]:.2f}" if raw_cpas[aid] != float("inf") else "n/a"
            roas_str = f"{raw_roas[aid]:.2f}x"
            shield_tag = " [learning]" if aid in shielded else ""
            summary.append(
                f"{direction} {aid}{shield_tag}: "
                f"€{old:.0f}→€{new:.0f} | CPA={cpa_str} | ROAS={roas_str}"
            )

        # Recommendations for high-CPA agents with enough data
        for aid in agent_ids:
            if aid in shielded:
                continue
            m = agent_metrics.get(aid, {})
            spend = float(m.get("spend", 0.0))
            cpa = raw_cpas.get(aid, float("inf"))
            target_cpa: float | None = m.get("target_cpa")
            if target_cpa and cpa > target_cpa * 2.0 and spend > 50:
                recommendations.append(
                    f"Consider pausing {aid}: CPA €{cpa:.2f} > 2× target €{target_cpa:.2f}"
                )

        return AgentOutput(
            actions_requested=[],
            metrics_reported={
                "new_allocations": new_alloc,
                "agents_scored": len(scores),
                "agents_shielded": len(shielded),
            },
            state_updates={"budget_allocated_per_agent": new_alloc},
            messages=summary + (recommendations or ["No urgent recommendations."]),
        )

    def _extract_metrics_from_state(self, state: dict) -> dict[str, Any]:
        """Pull per-agent metrics from PlaybookState.agent_outputs if no explicit input."""
        result: dict[str, Any] = {}
        for agent_id, output in state.get("agent_outputs", {}).items():
            m = output.get("metrics_reported", {})
            result[agent_id] = {
                "spend": m.get("spend_7d", m.get("ad_spend", 0.0)),
                "conversions": m.get("conversions_7d", m.get("installs", 0)),
                "revenue": m.get("revenue", 0.0),
                "days_running": m.get("days_running", 0),
                "target_cpa": m.get("target_cpa"),
            }
        return result
