import feedparser
import requests
from typing import List
from sources.base import BaseSource
from models.article import Article
from utils.helpers import parse_date, is_recent

class RedditSource(BaseSource):
    name = "Reddit"
    
    def fetch(self) -> List[Article]:
        subreddits = self.config.get("subreddits", ["MachineLearning", "artificial", "LocalLLaMA"])
        limit_per_sub = self.config.get("limit_per_sub", 10)
        articles = []
        
        # Try RSS first (no auth needed)
        for sub in subreddits:
            try:
                rss_url = f"https://www.reddit.com/r/{sub}/hot/.rss"
                feed = feedparser.parse(rss_url)
                
                for entry in feed.entries[:limit_per_sub]:
                    # Reddit RSS titles often have " : r/subreddit"
                    title = entry.get("title", "").split(" : ")[0].strip()
                    
                    # Get link
                    link = entry.get("link", "")
                    if "/comments/" in link:
                        # Prefer external link if available
                        pass
                    
                    published = parse_date(entry.get("published"))
                    if published and not is_recent(published, 36):
                        continue
                    
                    # Try to extract external URL if present
                    url = link
                    if hasattr(entry, 'media_content') and entry.media_content:
                        pass
                    
                    article = self.normalize_article(
                        url=url,
                        title=title,
                        published_at=published,
                        raw={
                            "source_feed": "reddit",
                            "subreddit": sub,
                            "score": entry.get("score", 0) if hasattr(entry, 'score') else None,
                            "comments": entry.get("comments", "")
                        }
                    )
                    articles.append(article)
                    
            except Exception as e:
                print(f"[Reddit] RSS failed for r/{sub}: {e}")
                continue
        
        # Dedup within this source run
        seen_urls = set()
        unique = []
        for a in articles:
            if a.url not in seen_urls:
                seen_urls.add(a.url)
                unique.append(a)
        
        return unique[:self.config.get("limit", 30)]
