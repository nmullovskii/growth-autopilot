"""
Idempotent database seed.

Synchronizes the canonical playbook catalog against the built-in agent catalog so
startup-facing playbook choices always point at real runnable agents.
"""
from __future__ import annotations

import copy
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..agents.registry import resolve as resolve_builtin_agent
from ..models.playbook import Playbook, Slot
from .agent_service import AGENT_TEMPLATES

logger = logging.getLogger(__name__)

# Fixed UUIDs so the seed is deterministic across restarts.
_PB_PAID_LAUNCH = uuid.UUID("00000001-0000-0000-0000-000000000001")
_PB_VIDEO_CAPTURE = uuid.UUID("00000001-0000-0000-0000-000000000002")
_PB_OWNED_CHANNEL = uuid.UUID("00000001-0000-0000-0000-000000000003")
_PB_META_FIRST = uuid.UUID("00000001-0000-0000-0000-000000000004")
_PB_GOOGLE_STARTER = uuid.UUID("00000001-0000-0000-0000-000000000005")

_TEMPLATE_BY_ID = {template["id"]: template for template in AGENT_TEMPLATES}

_PLAYBOOK_BLUEPRINTS = [
    {
        "id": _PB_META_FIRST,
        "name": "Meta First Campaign",
        "description": (
            "The shortest path to a first paid launch. Uses a single Meta Advantage+ "
            "agent so startups can connect one ad account, set a budget, and go live "
            "without additional channel setup."
        ),
        "target_segment": "eu_b2c_mobile",
        "default_goal": "new_users",
        "default_budget_min": 1000.0,
        "default_budget_max": 5000.0,
        "enabled": True,
        "agent_template_ids": [
            "meta-advantage-plus-eu-mobile-v1",
        ],
    },
    {
        "id": _PB_GOOGLE_STARTER,
        "name": "Google Search Starter",
        "description": (
            "A focused Google Search launch for intent capture. Best when budget is small, "
            "the product has high-intent search demand, or the startup is more B2B than social-first."
        ),
        "target_segment": "intent_capture_starter",
        "default_goal": "new_users",
        "default_budget_min": 500.0,
        "default_budget_max": 2000.0,
        "enabled": True,
        "agent_template_ids": [
            "google-search-eu-mobile-v1",
        ],
    },
    {
        "id": _PB_PAID_LAUNCH,
        "name": "Paid Launch: Meta + Search",
        "description": (
            "Combines Meta paid acquisition with Google Search demand capture. Best for "
            "startups that have validated Meta and Google Ads connections and want a "
            "practical v1 launch stack."
        ),
        "target_segment": "eu_b2c_mobile",
        "default_goal": "new_users",
        "default_budget_min": 1500.0,
        "default_budget_max": 10000.0,
        "enabled": True,
        "agent_template_ids": [
            "meta-advantage-plus-eu-mobile-v1",
            "google-search-eu-mobile-v1",
            "cross-channel-orchestrator-v1",
        ],
    },
    {
        "id": _PB_VIDEO_CAPTURE,
        "name": "Video + Demand Capture: YouTube Ads + Search",
        "description": (
            "Pairs YouTube Ads through Google Ads with Google Search so startups can "
            "capture both video discovery and high-intent demand through official APIs."
        ),
        "target_segment": "eu_b2c_mobile",
        "default_goal": "new_users",
        "default_budget_min": 1200.0,
        "default_budget_max": 10000.0,
        "enabled": True,
        "agent_template_ids": [
            "google-search-eu-mobile-v1",
            "google-youtube-eu-mobile-v1",
            "cross-channel-orchestrator-v1",
        ],
    },
    {
        "id": _PB_OWNED_CHANNEL,
        "name": "Owned Channel Activation",
        "description": (
            "For startup-owned YouTube channels. Supports owned-content publishing, "
            "description updates, disclosures, and analytics through the YouTube API."
        ),
        "target_segment": "startup_content_ops",
        "default_goal": "channel_growth",
        "default_budget_min": 0.0,
        "default_budget_max": 1000.0,
        "enabled": True,
        "agent_template_ids": [
            "youtube-owned-channel-publisher-v1",
        ],
    },
]


def _get_builtin_spec(template_id: str):
    agent = resolve_builtin_agent(template_id)
    return getattr(agent, "spec", None) if agent is not None else None


def _build_slot_blueprint(template_id: str, position: int) -> dict:
    template = _TEMPLATE_BY_ID.get(template_id)
    if template is None:
        raise ValueError(f"Unknown agent template '{template_id}' in playbook seed blueprint")

    builtin_spec = _get_builtin_spec(template_id)
    if builtin_spec is None:
        raise ValueError(
            f"Agent template '{template_id}' is not backed by a built-in runnable agent"
        )

    input_schema = copy.deepcopy(builtin_spec.input_schema)
    output_schema = copy.deepcopy(builtin_spec.output_schema)

    input_schema["x_agent_template_id"] = template_id
    input_schema["x_agent_name"] = template["name"]
    input_schema["x_channels"] = list(template["channels"])
    output_schema["x_agent_template_id"] = template_id

    return {
        "position": position,
        "type": template["slot_type"],
        "metric": template["primary_metric"],
        "input_schema": input_schema,
        "output_schema": output_schema,
    }


def _build_playbooks() -> list[dict]:
    playbooks: list[dict] = []
    for blueprint in _PLAYBOOK_BLUEPRINTS:
        if not blueprint["agent_template_ids"]:
            raise ValueError(f"Playbook '{blueprint['name']}' has no agent templates configured")
        slots = [
            _build_slot_blueprint(template_id, position)
            for position, template_id in enumerate(blueprint["agent_template_ids"])
        ]
        playbooks.append(
            {
                "id": blueprint["id"],
                "name": blueprint["name"],
                "description": blueprint["description"],
                "target_segment": blueprint["target_segment"],
                "default_goal": blueprint["default_goal"],
                "default_budget_min": blueprint["default_budget_min"],
                "default_budget_max": blueprint["default_budget_max"],
                "enabled": blueprint["enabled"],
                "slots": slots,
            }
        )
    return playbooks


async def _sync_slots(db: AsyncSession, playbook: Playbook, desired_slots: list[dict]) -> None:
    existing_by_position = {slot.position: slot for slot in playbook.slots}
    desired_positions = {slot_data["position"] for slot_data in desired_slots}

    for slot_data in desired_slots:
        slot = existing_by_position.get(slot_data["position"])
        if slot is None:
            db.add(
                Slot(
                    id=uuid.uuid4(),
                    playbook_id=playbook.id,
                    **slot_data,
                )
            )
            continue

        slot.type = slot_data["type"]
        slot.metric = slot_data["metric"]
        slot.input_schema = slot_data["input_schema"]
        slot.output_schema = slot_data["output_schema"]

    for position, slot in existing_by_position.items():
        if position not in desired_positions:
            await db.delete(slot)


async def seed_playbooks(db: AsyncSession) -> None:
    canonical_playbooks = _build_playbooks()

    result = await db.execute(select(Playbook))
    existing_playbooks = {playbook.id: playbook for playbook in result.scalars().all()}

    inserted = 0
    updated = 0

    for pb_data in canonical_playbooks:
        slots_data = pb_data["slots"]
        attrs = {k: v for k, v in pb_data.items() if k != "slots"}
        existing = existing_playbooks.get(pb_data["id"])

        if existing is None:
            playbook = Playbook(**attrs)
            db.add(playbook)
            await db.flush()
            await db.refresh(playbook, attribute_names=["slots"])
            inserted += 1
        else:
            playbook = existing
            changed = False
            for field, value in attrs.items():
                if getattr(playbook, field) != value:
                    setattr(playbook, field, value)
                    changed = True
            if changed:
                updated += 1

        await db.refresh(playbook, attribute_names=["slots"])
        before_snapshot = [
            (slot.position, slot.type, slot.metric, slot.input_schema, slot.output_schema)
            for slot in playbook.slots
        ]
        await _sync_slots(db, playbook, slots_data)
        after_snapshot = [
            (
                slot_data["position"],
                slot_data["type"],
                slot_data["metric"],
                slot_data["input_schema"],
                slot_data["output_schema"],
            )
            for slot_data in slots_data
        ]
        if existing is not None and before_snapshot != after_snapshot:
            updated += 1

    if inserted or updated:
        await db.commit()
        logger.info("Seed sync complete: %d inserted, %d updated", inserted, updated)
    else:
        logger.debug("Playbooks already in sync with built-in agent catalog")
