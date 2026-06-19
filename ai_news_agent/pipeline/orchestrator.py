from typing import List, Optional, Dict, Any
from datetime import datetime, timezone

from models.article import Article
from storage.db import NewsDatabase
from pipeline.deduplicator import Deduplicator
from pipeline.keyword_filter import KeywordFilter
from pipeline.extractor import FullTextExtractor
from pipeline.llm_ranker import LLMRanker
from pipeline.summarizer import LLMSummarizer
from pipeline.categorizer import Categorizer

class Pipeline:
    def __init__(self, config: Dict[str, Any], db: NewsDatabase, openai_key: Optional[str] = None):
        self.config = config
        self.db = db
        
        # Pipeline settings
        pipeline_cfg = config.get("pipeline", {})
        self.batch_size = pipeline_cfg.get("batch_size", 10)
        self.use_llm = pipeline_cfg.get("use_llm", True) and bool(openai_key)
        self.min_score = config.get("general", {}).get("min_score", 6)
        
        # Components
        keywords = config.get("general", {}).get("keywords", [])
        self.keyword_filter = KeywordFilter(keywords)
        
        self.dedup = Deduplicator(db, history_days=config.get("storage", {}).get("dedup_days", 7))
        
        self.extractor = FullTextExtractor()
        
        self.ranker = LLMRanker(
            model=pipeline_cfg.get("llm_model", "gpt-4o-mini"),
            api_key=openai_key
        )
        
        self.summarizer = LLMSummarizer(
            model=pipeline_cfg.get("llm_model", "gpt-4o-mini"),
            api_key=openai_key
        )
        
        self.categorizer = Categorizer(
            model=pipeline_cfg.get("llm_model", "gpt-4o-mini"),
            api_key=openai_key
        )
        
        self.openai_key = openai_key
    
    def run(self, articles: List[Article]) -> List[Article]:
        """Run the full pipeline on raw articles. Returns high quality processed articles."""
        if not articles:
            return []
        
        print(f"\n=== PIPELINE START: {len(articles)} raw articles ===")
        
        # 1. Deduplication
        articles = self.dedup.filter(articles)
        
        # 2. DB history check (already partly done in dedup + we check again on insert)
        # Filter out any that exist in DB already
        filtered = []
        for a in articles:
            if not self.db.article_exists(a.url, a.fingerprint):
                filtered.append(a)
        articles = filtered
        print(f"[Pipeline] {len(articles)} after DB history check")
        
        if not articles:
            return []
        
        # 3. Keyword pre-filter
        articles = self.keyword_filter.filter(articles)
        if not articles:
            return []
        
        # 4. Full text extraction
        articles = self.extractor.enrich_articles(articles)
        
        # 5. LLM relevance ranking
        if self.use_llm:
            articles = self.ranker.batch_score(articles, keywords=self.keyword_filter.keywords, batch_size=self.batch_size)
        else:
            for a in articles:
                a.score = self.ranker._heuristic_score(a)
        
        # Filter by score
        articles = [a for a in articles if (a.score or 0) >= self.min_score]
        print(f"[Pipeline] {len(articles)} articles passed min_score={self.min_score}")
        
        if not articles:
            return []
        
        # 6. LLM summarization
        if self.use_llm:
            articles = self.summarizer.batch_summarize(articles, batch_size=self.batch_size)
        else:
            for a in articles:
                a.summary = self.summarizer._fallback_summary(a)
        
        # 7. Categorization
        articles = self.categorizer.batch_categorize(articles, batch_size=self.batch_size)
        
        # Sort by score descending
        articles.sort(key=lambda x: x.score or 0, reverse=True)
        
        # Final filter: only persist high quality ones
        final_articles = []
        for article in articles:
            success = self.db.insert_article(article)
            if success:
                final_articles.append(article)
        
        print(f"[Pipeline] {len(final_articles)} new articles saved to DB")
        print("=== PIPELINE COMPLETE ===\n")
        
        return final_articles
