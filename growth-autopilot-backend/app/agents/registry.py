"""
Built-in agent registry.

Maps the canonical agent_spec.id strings to their Python class instances so the
orchestrator can dispatch to real agent logic instead of falling back to simulation.

Adding a new built-in agent:
  1. Place the agent file in agent-sdk/examples/
  2. Import it here and add an entry to BUILTIN_REGISTRY.
  3. Add a corresponding AgentService template in agent_service.py.
"""
from __future__ import annotations

import importlib
import logging
import os
import sys
from typing import Any

logger = logging.getLogger(__name__)

# Resolve SDK path relative to this file: backend/app/agents/ → agent-sdk/
_SDK_ROOT = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "agent-sdk")
)
if _SDK_ROOT not in sys.path:
    sys.path.insert(0, _SDK_ROOT)


def _load(module_path: str, class_name: str) -> Any | None:
    """Lazily import a class; returns None on import error so the backend still starts."""
    try:
        mod = importlib.import_module(module_path)
        return getattr(mod, class_name)()
    except Exception as exc:
        logger.warning("Could not load builtin agent %s.%s: %s", module_path, class_name, exc)
        return None


# ── Registry ────────────────────────────────────────────────────────────────
#
# Key   : agent_spec.id  (must match exactly what is stored in AgentSpec.id)
# Value : lazy-loaded agent instance (or None if SDK path is unavailable)

BUILTIN_REGISTRY: dict[str, Any] = {}


def _build_registry() -> dict[str, Any]:
    return {
        "meta-ads-optimizer-eu-mobile-v1": _load(
            "examples.meta_optimizer_agent", "MetaAdsOptimizerAgent"
        ),
        "meta-advantage-plus-eu-mobile-v1": _load(
            "examples.meta_advantage_plus_agent", "MetaAdvantagePlusAgent"
        ),
        "google-search-eu-mobile-v1": _load(
            "examples.google_search_campaign_agent", "GoogleSearchCampaignAgent"
        ),
        "google-youtube-eu-mobile-v1": _load(
            "examples.google_youtube_campaign_agent", "GoogleYouTubeCampaignAgent"
        ),
        "youtube-owned-channel-publisher-v1": _load(
            "examples.youtube_owned_channel_agent", "YouTubeOwnedChannelPublisherAgent"
        ),
        "reddit-seeder-eu-edtech-v1": _load(
            "examples.reddit_seeder_agent", "RedditSeederAgent"
        ),
        "cross-channel-orchestrator-v1": _load(
            "examples.cross_channel_orchestrator_agent", "CrossChannelOrchestratorAgent"
        ),
    }


def _get_registry() -> dict[str, Any]:
    global BUILTIN_REGISTRY
    if not BUILTIN_REGISTRY:
        BUILTIN_REGISTRY = _build_registry()
    return BUILTIN_REGISTRY


def resolve(agent_id: str) -> Any | None:
    """Return the built-in agent instance for *agent_id*, or None if not found."""
    return _get_registry().get(agent_id)


def is_builtin(agent_id: str) -> bool:
    return agent_id in _get_registry()
