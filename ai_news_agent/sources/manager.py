from typing import List, Dict, Any
from models.article import Article
from sources.base import BaseSource

# Import all sources
from sources.google_news import GoogleNewsSource
from sources.newsapi import NewsAPISource
from sources.gnews import GNewsSource
from sources.hacker_news import HackerNewsSource
from sources.reddit import RedditSource
from sources.arxiv import ArxivSource

class SourceManager:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sources: List[BaseSource] = []
        self._init_sources()
    
    def _init_sources(self):
        src_cfg = self.config.get("sources", {})
        
        # Google News
        if src_cfg.get("google_news", {}).get("enabled", True):
            self.sources.append(GoogleNewsSource(src_cfg.get("google_news", {})))
        
        # NewsAPI
        newsapi_cfg = src_cfg.get("newsapi", {})
        if newsapi_cfg.get("enabled", False):
            api_key = newsapi_cfg.get("api_key") or self._get_env_key(newsapi_cfg.get("api_key_env"))
            if api_key:
                newsapi_cfg["api_key"] = api_key
                self.sources.append(NewsAPISource(newsapi_cfg))
        
        # GNews
        gnews_cfg = src_cfg.get("gnews", {})
        if gnews_cfg.get("enabled", False):
            api_key = gnews_cfg.get("api_key") or self._get_env_key(gnews_cfg.get("api_key_env"))
            if api_key:
                gnews_cfg["api_key"] = api_key
                self.sources.append(GNewsSource(gnews_cfg))
        
        # Hacker News
        if src_cfg.get("hacker_news", {}).get("enabled", True):
            self.sources.append(HackerNewsSource(src_cfg.get("hacker_news", {})))
        
        # Reddit
        if src_cfg.get("reddit", {}).get("enabled", True):
            self.sources.append(RedditSource(src_cfg.get("reddit", {})))
        
        # arXiv
        if src_cfg.get("arxiv", {}).get("enabled", True):
            self.sources.append(ArxivSource(src_cfg.get("arxiv", {})))
    
    def _get_env_key(self, env_var: str) -> str:
        import os
        return os.getenv(env_var, "")
    
    def fetch_all(self) -> List[Article]:
        """Fetch from all enabled sources."""
        all_articles: List[Article] = []
        for source in self.sources:
            articles = source.safe_fetch()
            all_articles.extend(articles)
        print(f"[SourceManager] Total raw articles fetched: {len(all_articles)}")
        return all_articles
