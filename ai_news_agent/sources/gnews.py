import requests
from typing import List
from sources.base import BaseSource
from models.article import Article
from utils.helpers import parse_date

class GNewsSource(BaseSource):
    name = "GNews"
    
    def fetch(self) -> List[Article]:
        api_key = self.config.get("api_key")
        if not api_key:
            raise ValueError("GNews API key not provided")
        
        query = self.config.get("query", "AI OR LLM")
        limit = min(self.config.get("limit", 20), 100)
        
        url = "https://gnews.io/api/v4/search"
        params = {
            "q": query,
            "lang": "en",
            "max": limit,
            "apikey": api_key
        }
        
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        
        articles = []
        for item in data.get("articles", []):
            published = parse_date(item.get("publishedAt"))
            article = self.normalize_article(
                url=item.get("url", ""),
                title=item.get("title", ""),
                published_at=published,
                raw={
                    "source_feed": "gnews",
                    "description": item.get("description"),
                    "content": item.get("content"),
                    "source": item.get("source", {}).get("name")
                }
            )
            articles.append(article)
        
        return articles
