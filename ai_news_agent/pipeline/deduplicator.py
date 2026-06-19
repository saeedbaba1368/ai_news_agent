from typing import List, Set
from models.article import Article
from utils.helpers import generate_fingerprint, fuzzy_title_match, normalize_url

class Deduplicator:
    def __init__(self, db, history_days: int = 7):
        self.db = db
        self.history_days = history_days
        self.seen_urls: Set[str] = set()
        self.seen_fingerprints: Set[str] = set()
        self.seen_titles: List[str] = []
        
        # Load existing from DB for this run
        self._load_existing()
    
    def _load_existing(self):
        """Load recent articles to avoid duplicates."""
        try:
            recent = self.db.get_recent_articles(hours=self.history_days * 24, limit=500)
            for a in recent:
                if a.url:
                    self.seen_urls.add(normalize_url(a.url))
                if a.fingerprint:
                    self.seen_fingerprints.add(a.fingerprint)
                if a.title:
                    self.seen_titles.append(a.title)
        except Exception:
            pass
    
    def is_duplicate(self, article: Article) -> bool:
        norm_url = normalize_url(article.url)
        
        # 1. Exact URL
        if norm_url in self.seen_urls:
            return True
        
        # 2. Fingerprint
        fp = article.fingerprint or generate_fingerprint(article.title)
        if fp in self.seen_fingerprints:
            return True
        
        # 3. Fuzzy title match against seen
        for seen_title in self.seen_titles[-300:]:  # limit for speed
            if fuzzy_title_match(article.title, seen_title):
                return True
        
        return False
    
    def filter(self, articles: List[Article]) -> List[Article]:
        """Remove duplicates."""
        unique = []
        for article in articles:
            if not article.url or not article.title:
                continue
            
            # Generate fingerprint if missing
            if not article.fingerprint:
                article.fingerprint = generate_fingerprint(article.title)
            
            if not self.is_duplicate(article):
                norm_url = normalize_url(article.url)
                self.seen_urls.add(norm_url)
                self.seen_fingerprints.add(article.fingerprint)
                self.seen_titles.append(article.title)
                unique.append(article)
        
        print(f"[Deduplicator] {len(unique)} unique articles after dedup")
        return unique
