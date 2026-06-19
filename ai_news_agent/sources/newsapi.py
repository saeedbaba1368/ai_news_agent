import requests
from datetime import datetime, timezone
from typing import List
from sources.base import BaseSource
from models.article import Article
from utils.helpers import parse_date

class NewsAPISource(BaseSource):
    name = "NewsAPI"
    
    def fetch(self) -> List[Article]:
        api_key = self.config.get("api_key")
        if not api_key:
            raise ValueError("NewsAPI key not provided")
        
        query = self.config.get("query", "AI OR LLM OR \"artificial intelligence\"")
        limit = min(self.config.get("limit", 20), 100)
        language = self.config.get("language", "en")
        
        params = {
            "q": query,
            "language": language,
            "pageSize": limit,
            "sortBy": "publishedAt"
        }
        
        headers = {"X-Api-Key": api_key}
        
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params=params,
            headers=headers,
            timeout=15
        )
        resp.raise_for_status()
        data = resp.json()
        
        articles = []
        for item in data.get("articles", [])[:limit]:
            published = parse_date(item.get("publishedAt"))
            article = self.normalize_article(
                url=item.get("url", ""),
                title=item.get("title", ""),
                published_at=published,
                raw={
                    "source_feed": "newsapi",
                    "description": item.get("description"),
                    "author": item.get("author"),
                    "source": item.get("source", {}).get("name")
                }
            )
            articles.append(article)
        
        return articles
