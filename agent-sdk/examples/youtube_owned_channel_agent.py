from __future__ import annotations

from growth_agent_sdk import BaseAgent, AgentOutput, AgentRuntimeContext, AgentSpec


class YouTubeOwnedChannelPublisherAgent(BaseAgent):
    spec = AgentSpec(
        id="youtube-owned-channel-publisher-v1",
        version="1.0.0",
        author_id="system",
        name="YouTube Owned-Channel Publisher",
        description=(
            "Publishes or updates videos on a startup-owned YouTube channel, keeps "
            "descriptions and disclosures current, and collects analytics."
        ),
        role="channel_actor",
        compatible_slot_types=["owned_channel"],
        channels=["youtube_channel"],
        input_schema={
            "type": "object",
            "properties": {
                "channel_id": {"type": "string"},
                "video_title": {"type": "string"},
                "video_description": {"type": "string"},
                "video_file_url": {"type": "string"},
            },
            "required": ["channel_id", "video_title"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "channel_id": {"type": "string"},
                "video_id": {"type": "string"},
                "action": {"type": "string"},
            },
        },
        runtime_config_schema={
            "type": "object",
            "properties": {
                "default_visibility": {
                    "type": "string",
                    "enum": ["private", "unlisted", "public"],
                    "default": "unlisted",
                }
            },
        },
        tools_required=["youtube_data_api"],
        policies=["youtube_policy"],
    )

    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        inputs = context.inputs
        state = context.state_snapshot
        video_id = state.get("youtube_video_id", "pending-video-id")
        action = "update" if state.get("youtube_video_id") else "upload"

        return AgentOutput(
            actions_requested=[
                {
                    "tool": "youtube_data_api",
                    "method": "upsert_video",
                    "result": {
                        "channel_id": inputs["channel_id"],
                        "video_id": video_id,
                        "title": inputs["video_title"],
                    },
                }
            ],
            metrics_reported={
                "channel_id": inputs["channel_id"],
                "video_id": video_id,
                "action": action,
            },
            state_updates={"youtube_video_id": video_id},
            messages=[
                f"{action.title()}ed owned-channel video workflow for channel {inputs['channel_id']}."
            ],
        )
