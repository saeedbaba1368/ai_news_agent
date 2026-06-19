import trafilatura
import requests
from typing import Optional
from models.article import Article

class FullTextExtractor:
    def __init__(self, timeout: int = 15):
        self.timeout = timeout
    
    def extract(self, article: Article) -> Optional[str]:
        """Extract full readable text from article URL using trafilatura."""
        if not article.url:
            return None
        
        try:
            # First try trafilatura's built-in fetch + extract
            downloaded = trafilatura.fetch_url(article.url, timeout=self.timeout)
            if downloaded:
                text = trafilatura.extract(
                    downloaded,
                    include_comments=False,
                    include_tables=False,
                    favor_precision=True
                )
                if text and len(text) > 150:
                    return text.strip()
            
            # Fallback: manual fetch
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            resp = requests.get(article.url, headers=headers, timeout=self.timeout, allow_redirects=True)
            if resp.status_code == 200:
                text = trafilatura.extract(resp.text)
                if text and len(text) > 150:
                    return text.strip()
        
        except Exception as e:
            # Silent fail - keep what we have
            pass
        
        # Fallback to any raw metadata summary
        if article.raw_metadata:
            for key in ["summary", "description", "content"]:
                val = article.raw_metadata.get(key)
                if val and len(str(val)) > 120:
                    return str(val)[:2000]
        
        return None
    
    def enrich_articles(self, articles: list[Article]) -> list[Article]:
        """Enrich multiple articles with full text."""
        enriched = []
        for i, article in enumerate(articles):
            if not article.content:
                text = self.extract(article)
                if text:
                    article.content = text[:8000]  # Cap length
            enriched.append(article)
        
        print(f"[Extractor] Enriched {sum(1 for a in enriched if a.content)} articles with full text")
        return enriched
