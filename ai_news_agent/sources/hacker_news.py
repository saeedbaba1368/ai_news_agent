import requests
from datetime import datetime, timezone
from typing import List
from sources.base import BaseSource
from models.article import Article
from utils.helpers import parse_date

class HackerNewsSource(BaseSource):
    name = "Hacker News"
    
    def fetch(self) -> List[Article]:
        limit = self.config.get("limit", 25)
        
        # Fetch top stories
        top_resp = requests.get("https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10)
        top_resp.raise_for_status()
        top_ids = top_resp.json()[:100]  # Fetch more to filter
        
        articles = []
        for story_id in top_ids[:limit * 2]:  # Fetch extra to filter for relevance later
            try:
                item_resp = requests.get(
                    f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                    timeout=5
                )
                item = item_resp.json()
                
                if not item or item.get("type") != "story" or not item.get("url"):
                    continue
                
                # Basic filter for tech/AI content
                title = item.get("title", "")
                if not any(kw.lower() in title.lower() for kw in ["ai", "llm", "gpt", "llama", "machine", "neural", "openai", "anthropic", "google", "deepmind"]):
                    # Allow some general tech stories
                    if not any(kw in title.lower() for kw in ["tech", "software", "programming", "startup", "data"]):
                        continue
                
                published = None
                if item.get("time"):
                    published = datetime.fromtimestamp(item["time"], tz=timezone.utc)
                
                article = self.normalize_article(
                    url=item["url"],
                    title=title,
                    published_at=published,
                    raw={
                        "source_feed": "hacker_news",
                        "hn_id": story_id,
                        "score": item.get("score", 0),
                        "comments": item.get("descendants", 0)
                    }
                )
                articles.append(article)
                
                if len(articles) >= limit:
                    break
            except Exception:
                continue
        
        return articles
