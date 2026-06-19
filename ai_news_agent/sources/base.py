from abc import ABC, abstractmethod
from typing import List
from models.article import Article
from datetime import datetime, timezone

class BaseSource(ABC):
    """Base class for all news sources."""
    
    name: str = "base"
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.enabled = self.config.get("enabled", True)
    
    @abstractmethod
    def fetch(self) -> List[Article]:
        """Fetch articles from the source. Return list of Article objects (partial)."""
        pass
    
    def normalize_article(self, 
                          url: str, 
                          title: str, 
                          source: str = None,
                          published_at: datetime = None,
                          raw: dict = None) -> Article:
        """Helper to create a normalized article object."""
        from utils.helpers import generate_fingerprint, normalize_url
        
        return Article(
            url=normalize_url(url),
            title=title.strip() if title else "",
            source=source or self.name,
            published_at=published_at,
            raw_metadata=raw or {},
            fetched_at=datetime.now(timezone.utc)
        )
    
    def safe_fetch(self) -> List[Article]:
        """Wrapper that never crashes the agent."""
        if not self.enabled:
            return []
        try:
            articles = self.fetch()
            print(f"[{self.name}] Fetched {len(articles)} articles")
            return articles
        except Exception as e:
            print(f"[{self.name}] ERROR: {str(e)[:120]}")
            return []
