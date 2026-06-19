import feedparser
from datetime import datetime, timezone
from typing import List
from sources.base import BaseSource
from models.article import Article
from utils.helpers import parse_date, is_recent

class GoogleNewsSource(BaseSource):
    name = "Google News"
    
    def fetch(self) -> List[Article]:
        url = self.config.get("rss_url", 
            "https://news.google.com/rss/search?q=AI+OR+LLM+OR+%22machine+learning%22&hl=en-US&gl=US&ceid=US:en")
        limit = self.config.get("limit", 30)
        
        feed = feedparser.parse(url)
        articles = []
        
        for entry in feed.entries[:limit]:
            published = parse_date(entry.get("published") or entry.get("updated"))
            
            # Skip very old articles
            if published and not is_recent(published, 48):
                continue
            
            article = self.normalize_article(
                url=entry.get("link", ""),
                title=entry.get("title", ""),
                published_at=published,
                raw={"source_feed": "google_news", "entry_id": entry.get("id")}
            )
            articles.append(article)
        
        return articles
