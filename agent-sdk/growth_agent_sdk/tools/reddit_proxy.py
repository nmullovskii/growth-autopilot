from .base_proxy import ToolProxy


class RedditToolProxy(ToolProxy):
    """Policy-aware Reddit tool proxy. All calls are validated against PolicyBundles."""

    CHANNEL = "reddit"

    async def discover_subreddits(self, keywords: list[str], region: str) -> list[dict]:
        self._enforce_policy("discover_subreddits", {"keywords": str(keywords), "region": region})
        # In production: call PRAW to search subreddits
        # Returns list of {name, subscribers, description, relevance_score}
        subreddits = [
            {"name": f"r/{kw.replace(' ', '')}", "subscribers": 50000, "description": f"Community for {kw}", "relevance_score": 0.85}
            for kw in keywords[:5]
        ]
        self._log_action("discover_subreddits", {"keywords": keywords, "region": region}, {"subreddits": subreddits})
        return subreddits

    async def create_post(
        self,
        subreddit: str,
        title: str,
        body: str,
        flair: str | None = None,
    ) -> dict:
        self._enforce_policy("create_post", {"subreddit": subreddit, "title": title, "body": body})
        # In production: call reddit.subreddit(subreddit).submit(title, selftext=body, flair_id=flair)
        result = {
            "post_id": f"post_{hash(title) % 100000}",
            "url": f"https://reddit.com/r/{subreddit}/comments/abc123/",
            "subreddit": subreddit,
            "title": title,
            "status": "published",
        }
        self._emit_billing(self.CHANNEL, "api_fee", 0.01)
        self._log_action("create_post", {"subreddit": subreddit, "title": title}, result)
        return result

    async def comment(self, post_id: str, text: str) -> dict:
        self._enforce_policy("comment", {"post_id": post_id, "text": text})
        result = {"comment_id": f"comment_{hash(text) % 100000}", "post_id": post_id, "status": "posted"}
        self._emit_billing(self.CHANNEL, "api_fee", 0.001)
        self._log_action("comment", {"post_id": post_id, "text": text}, result)
        return result

    async def get_post_metrics(self, post_id: str) -> dict:
        self._enforce_policy("get_post_metrics", {"post_id": post_id})
        # In production: fetch submission by ID and return metrics
        metrics = {
            "post_id": post_id,
            "upvotes": 42,
            "comments": 7,
            "crossposts": 2,
            "upvote_ratio": 0.91,
        }
        self._log_action("get_post_metrics", {"post_id": post_id}, metrics)
        return metrics
