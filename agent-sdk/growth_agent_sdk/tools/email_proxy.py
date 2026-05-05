from .base_proxy import ToolProxy


class EmailToolProxy(ToolProxy):
    """Policy-aware email tool proxy (SendGrid-backed)."""

    CHANNEL = "email"

    async def send_campaign(
        self,
        subject: str,
        body_html: str,
        audience_segment: str,
    ) -> dict:
        self._enforce_policy("send_campaign", {"subject": subject, "body_html": body_html})
        result = {
            "campaign_id": f"email_{hash(subject) % 100000}",
            "subject": subject,
            "audience_segment": audience_segment,
            "status": "sent",
            "estimated_recipients": 1200,
        }
        self._emit_billing(self.CHANNEL, "api_fee", 0.10)
        self._log_action("send_campaign", {"subject": subject, "audience_segment": audience_segment}, result)
        return result

    async def schedule_drip(self, sequence: list[dict], trigger: str) -> dict:
        self._enforce_policy("schedule_drip", {"trigger": trigger})
        result = {
            "drip_id": f"drip_{hash(trigger) % 100000}",
            "trigger": trigger,
            "steps": len(sequence),
            "status": "scheduled",
        }
        self._log_action("schedule_drip", {"trigger": trigger, "steps": len(sequence)}, result)
        return result

    async def get_open_click_stats(self, campaign_id: str) -> dict:
        self._enforce_policy("get_open_click_stats", {"campaign_id": campaign_id})
        stats = {
            "campaign_id": campaign_id,
            "sent": 1200,
            "opened": 420,
            "clicked": 85,
            "open_rate": 0.35,
            "click_rate": 0.071,
            "unsubscribes": 3,
        }
        self._log_action("get_open_click_stats", {"campaign_id": campaign_id}, stats)
        return stats
