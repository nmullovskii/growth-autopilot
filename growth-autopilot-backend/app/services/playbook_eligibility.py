from __future__ import annotations

from dataclasses import dataclass

from ..models.channel_connections import ChannelConnectionRecord
from ..models.playbook import Playbook


@dataclass(slots=True)
class EligibilityResult:
    eligible: bool
    blocking_issues: list[str]
    warnings: list[str]


class PlaybookEligibilityService:
    SLOT_REQUIREMENTS = {
        "tofu_paid": "meta_ads",
        "search_paid": "google_ads",
        "video_paid": "google_ads",
        "owned_channel": "youtube_channel",
    }

    def evaluate_playbook(
        self,
        playbook: Playbook,
        connections: list[ChannelConnectionRecord],
    ) -> EligibilityResult:
        by_channel = {connection.channel_type: connection for connection in connections}
        blocking_issues: list[str] = []
        warnings: list[str] = []

        for slot in playbook.slots:
            required_channel = self.SLOT_REQUIREMENTS.get(slot.type)
            if not required_channel:
                continue

            connection = by_channel.get(required_channel)
            if connection is None:
                blocking_issues.append(f"{required_channel} is not connected.")
                continue

            if connection.status not in {"connected", "connected_with_warnings"}:
                blocking_issues.append(
                    f"{required_channel} is not launch-ready (status: {connection.status})."
                )
                continue

            if required_channel == "meta_ads" and not connection.details.get("funding_source_details"):
                blocking_issues.append("Meta billing is not ready.")
                continue

            if required_channel == "google_ads" and not connection.details.get("billing_configured", False):
                blocking_issues.append("Google Ads billing is not ready.")
                continue

            if slot.type == "video_paid" and not connection.details.get("video_assets_ready", True):
                blocking_issues.append("YouTube Ads requires video assets or a supported generation path.")

            if slot.type == "owned_channel":
                if not connection.startup_owned:
                    blocking_issues.append("Only startup-owned YouTube channels support direct automation in v1.")
                if not connection.details.get("readonly_scope_present", False):
                    blocking_issues.append("YouTube owned-channel workflows require readonly scope.")

            warnings.extend(connection.warnings or [])

        return EligibilityResult(
            eligible=not blocking_issues,
            blocking_issues=blocking_issues,
            warnings=warnings,
        )

    def supported_playbooks(
        self,
        playbooks: list[Playbook],
        connections: list[ChannelConnectionRecord],
    ) -> list[tuple[Playbook, EligibilityResult]]:
        supported: list[tuple[Playbook, EligibilityResult]] = []
        for playbook in playbooks:
            result = self.evaluate_playbook(playbook, connections)
            if result.eligible:
                supported.append((playbook, result))
        return supported
