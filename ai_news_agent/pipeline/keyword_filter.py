from typing import List
from models.article import Article
import re

class KeywordFilter:
    def __init__(self, keywords: List[str]):
        self.keywords = [k.lower() for k in keywords]
        self.pattern = re.compile(
            r'\b(' + '|'.join(re.escape(k) for k in self.keywords) + r')\b', 
            re.IGNORECASE
        )
    
    def is_relevant(self, article: Article) -> bool:
        """Fast pre-filter using title + any early metadata."""
        text = (article.title or "") + " " + str(article.raw_metadata.get("summary", ""))
        text = text.lower()
        return bool(self.pattern.search(text))
    
    def filter(self, articles: List[Article]) -> List[Article]:
        """Filter articles to only those matching keywords."""
        filtered = [a for a in articles if self.is_relevant(a)]
        print(f"[KeywordFilter] {len(filtered)} / {len(articles)} passed keyword pre-filter")
        return filtered
