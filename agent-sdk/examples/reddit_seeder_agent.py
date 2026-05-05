"""
Example: Reddit Launch Seeder agent for EU EdTech.
Compatible with slot type: tofu_org
"""
from growth_agent_sdk import BaseAgent, AgentSpec, AgentRuntimeContext, AgentOutput


class RedditSeederAgent(BaseAgent):
    spec = AgentSpec(
        id="reddit-seeder-eu-edtech-v1",
        version="1.0.0",
        author_id="system",
        name="Reddit Launch Seeder – EU EdTech",
        description="Discovers relevant subreddits and posts authentic launch content for EU EdTech apps.",
        role="channel_actor",
        compatible_slot_types=["tofu_org"],
        channels=["reddit"],
        input_schema={
            "type": "object",
            "properties": {
                "product_description": {"type": "string"},
                "tone": {"type": "string", "enum": ["Friendly", "Professional", "Playful"]},
                "region": {"type": "string"},
                "target_subreddits": {"type": "array", "items": {"type": "string"}},
                "max_posts_per_day": {"type": "integer", "default": 3},
            },
            "required": ["product_description", "region"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "posts_created": {"type": "array"},
                "subreddits_targeted": {"type": "array"},
                "estimated_reach": {"type": "integer"},
            },
        },
        runtime_config_schema={
            "type": "object",
            "properties": {
                "aggressiveness": {"type": "number", "minimum": 0, "maximum": 1, "default": 0.5},
                "require_first_approval": {"type": "boolean", "default": True},
                "enable_discovery": {"type": "boolean", "default": True},
            },
        },
        tools_required=["reddit_api"],
        policies=["reddit_policy"],
    )

    async def run(self, context: AgentRuntimeContext) -> AgentOutput:
        reddit = context.tools.get("reddit_api")
        inputs = context.inputs
        config = context.runtime_config

        product_desc = inputs.get("product_description", "")
        tone = inputs.get("tone", "Friendly")
        region = inputs.get("region", "EU")
        target_subreddits = inputs.get("target_subreddits", [])
        max_posts = inputs.get("max_posts_per_day", 3)

        subreddits = target_subreddits
        if config.get("enable_discovery", True) and not subreddits:
            keywords = product_desc.split()[:3]
            discovered = await reddit.discover_subreddits(keywords, region)
            subreddits = [s["name"].replace("r/", "") for s in discovered[:5]]

        posts_created = []
        actions_requested = []

        for subreddit in subreddits[:max_posts]:
            title = f"[Feedback wanted] We built a new EdTech app for {region} learners"
            body = (
                f"Hey r/{subreddit}! We just launched an app that helps people learn more effectively. "
                f"{product_desc[:200]} "
                f"Would love your honest feedback. What features matter most to you?"
            )

            if config.get("require_first_approval") and not context.state_snapshot.get("first_post_approved"):
                actions_requested.append({
                    "tool": "reddit_api",
                    "method": "create_post",
                    "params": {"subreddit": subreddit, "title": title, "body": body},
                    "requires_approval": True,
                })
            else:
                post = await reddit.create_post(subreddit=subreddit, title=title, body=body)
                posts_created.append(post)
                actions_requested.append({
                    "tool": "reddit_api",
                    "method": "create_post",
                    "params": {"subreddit": subreddit, "title": title, "body": body},
                    "result": post,
                })

        estimated_reach = len(subreddits) * 5000

        return AgentOutput(
            actions_requested=actions_requested,
            metrics_reported={
                "posts_created": len(posts_created),
                "subreddits_targeted": len(subreddits),
                "estimated_reach": estimated_reach,
            },
            state_updates={
                "reddit_posts": posts_created,
                "subreddits_targeted": subreddits,
            },
            messages=[f"Created {len(posts_created)} posts across {len(subreddits)} subreddits in {region}"],
        )
