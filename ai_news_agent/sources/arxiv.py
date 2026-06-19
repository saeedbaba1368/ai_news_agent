import feedparser
from typing import List
from sources.base import BaseSource
from models.article import Article
from utils.helpers import parse_date

class ArxivSource(BaseSource):
    name = "arXiv"
    
    def fetch(self) -> List[Article]:
        categories = self.config.get("categories", ["cs.AI", "cs.LG"])
        limit = self.config.get("limit", 15)
        
        # arXiv RSS feed
        cat_str = "+OR+".join(categories)
        rss_url = f"http://export.arxiv.org/rss/{cat_str}"
        
        feed = feedparser.parse(rss_url)
        articles = []
        
        for entry in feed.entries[:limit]:
            title = entry.get("title", "")
            # Remove arXiv tags like [cs.AI]
            title = title.split(" [")[0].strip()
            
            link = entry.get("link", "")
            # arXiv link may point to abstract; prefer pdf if wanted
            if "arxiv.org/abs/" in link:
                pdf_link = link.replace("/abs/", "/pdf/") + ".pdf"
            else:
                pdf_link = link
            
            published = parse_date(entry.get("published"))
            
            article = self.normalize_article(
                url=link,
                title=title,
                published_at=published,
                raw={
                    "source_feed": "arxiv",
                    "categories": entry.get("arxiv_primary_category", {}).get("term"),
                    "summary": entry.get("summary", ""),
                    "pdf_url": pdf_link,
                    "authors": [a.get("name") for a in entry.get("authors", [])]
                }
            )
            articles.append(article)
        
        return articles
