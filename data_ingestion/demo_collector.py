"""
Demo / synthetic data collector.

Generates realistic-looking social-media posts at a configurable rate
so the full pipeline can be demonstrated without API keys.
"""

import asyncio
import random
import uuid
from datetime import datetime, timezone
from typing import AsyncIterator, List

from data_ingestion.base_collector import BaseCollector, Post

# ─── Realistic post templates ────────────────────────────────────────────
_TEMPLATES = {
    "positive": [
        "I'm absolutely loving {keyword} right now! The future looks bright 🚀",
        "{keyword} is doing amazing things. Very bullish on this!",
        "Just got into {keyword} and I'm already impressed. Great experience so far.",
        "The team behind {keyword} is incredible. Keep up the good work! 👏",
        "{keyword} exceeded all my expectations today. Truly revolutionary!",
        "Can't stop talking about {keyword}. This is the real deal!",
        "Another great day for {keyword}! The innovation is next-level.",
        "If you haven't looked at {keyword} yet, you're missing out! 💎",
        "{keyword} community is so supportive and positive. Love being part of it.",
        "Just saw the latest {keyword} updates — absolutely phenomenal!",
        "The way {keyword} is transforming the industry gives me hope 🌟",
        "Incredibly grateful for what {keyword} has brought to the market.",
        "{keyword} just keeps delivering consistently. Top-tier quality!",
        "Wow, {keyword} really knocked it out of the park today!",
        "Massive fan of {keyword}. The attention to detail is unmatched.",
    ],
    "negative": [
        "Really disappointed with {keyword} today. Expected much better.",
        "{keyword} is overrated. The hype doesn't match reality at all.",
        "Lost money on {keyword}. Worst decision I've made this year 😤",
        "The quality of {keyword} has gone downhill fast. Very frustrated.",
        "{keyword} support is terrible. Been waiting 3 days for a response.",
        "Honestly thinking about giving up on {keyword}. Too many issues.",
        "Another day, another problem with {keyword}. This is getting old.",
        "{keyword} needs to fix their act. Customers are fed up! 😡",
        "I used to love {keyword} but the recent changes ruined everything.",
        "Don't believe the {keyword} hype. It's all marketing and no substance.",
        "Terrible experience with {keyword} today. Would not recommend.",
        "{keyword} pricing is outrageous. Not worth the money at all.",
        "Getting really tired of {keyword}'s broken promises.",
        "The new {keyword} update is a disaster. Bring back the old version!",
        "Regret investing time and energy into {keyword}. Total letdown.",
    ],
    "neutral": [
        "Just reading about {keyword}. Interesting developments happening.",
        "Anyone else following {keyword}? What are your thoughts?",
        "{keyword} released new numbers today. Need to analyze more.",
        "Been researching {keyword} for a while. Still undecided.",
        "Curious to see where {keyword} goes in the next few months.",
        "{keyword} is trending today. Let's see what happens.",
        "New article about {keyword} just dropped. Worth a read.",
        "What do you all think about the current state of {keyword}?",
        "{keyword} market is moving. Could go either way from here.",
        "Saw a discussion about {keyword} — seems like mixed opinions.",
        "Looking at {keyword} data for my analysis. Pretty standard numbers.",
        "The latest {keyword} report is out. Nothing surprising so far.",
        "Thinking about whether {keyword} fits my portfolio. Need more info.",
        "{keyword} announced a partnership. Details are still emerging.",
        "Following {keyword} news closely. The market seems uncertain.",
    ],
}

_SOURCES = ["reddit", "twitter"]
_AUTHORS = [
    "crypto_enthusiast_99", "data_nerd_42", "market_watcher",
    "tech_guru_2025", "invest_smart", "ai_researcher",
    "daily_trader", "news_bot_7", "opinion_maker",
    "trend_follower", "deep_thinker", "curious_mind",
    "finance_pro", "startup_fan", "code_monkey_dev",
]


class DemoCollector(BaseCollector):
    """
    Generates synthetic posts for demonstration purposes.

    Produces a realistic mix of positive / negative / neutral posts
    at a configurable rate (posts_per_second).
    """

    def __init__(self, posts_per_second: float = 1.0):
        super().__init__(name="demo")
        self.posts_per_second = posts_per_second

    async def connect(self) -> None:
        self.is_connected = True
        self.logger.info(
            "Demo collector ready (%.1f posts/sec)", self.posts_per_second
        )

    async def collect(self, keywords: List[str]) -> AsyncIterator[Post]:
        """Yield synthetic posts indefinitely."""
        if not self.is_connected:
            await self.connect()

        while True:
            keyword = random.choice(keywords)

            # Weighted distribution: 35% positive, 25% negative, 40% neutral
            sentiment = random.choices(
                ["positive", "negative", "neutral"],
                weights=[0.35, 0.25, 0.40],
                k=1,
            )[0]

            template = random.choice(_TEMPLATES[sentiment])
            text = template.format(keyword=keyword)

            yield Post(
                text=text,
                timestamp=datetime.now(timezone.utc),
                source=random.choice(_SOURCES),
                keyword=keyword,
                author=random.choice(_AUTHORS),
                post_id=uuid.uuid4().hex[:12],
                url=None,
                metadata={"demo": True, "true_sentiment": sentiment},
            )

            # Control the rate
            delay = 1.0 / self.posts_per_second
            jitter = random.uniform(-delay * 0.3, delay * 0.3)
            await asyncio.sleep(max(0.1, delay + jitter))
