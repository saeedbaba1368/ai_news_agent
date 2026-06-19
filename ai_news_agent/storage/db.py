import sqlite3
import json
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pathlib import Path
from models.article import Article

class NewsDatabase:
    def __init__(self, db_path: str = "data/news.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        cursor = self.conn.cursor()
        
        # Main articles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                source TEXT NOT NULL,
                published_at TEXT,
                content TEXT,
                summary TEXT,
                score INTEGER,
                categories TEXT,  -- JSON array
                fingerprint TEXT,
                raw_metadata TEXT,  -- JSON
                fetched_at TEXT DEFAULT (datetime('now'))
            )
        """)
        
        # Indexes for fast lookup
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_url ON articles(url)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fingerprint ON articles(fingerprint)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_published ON articles(published_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_score ON articles(score)")
        
        # Optional history/dedup table (can be used for longer term)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS article_history (
                id INTEGER PRIMARY KEY,
                url TEXT,
                fingerprint TEXT,
                title TEXT,
                first_seen TEXT DEFAULT (datetime('now'))
            )
        """)
        
        self.conn.commit()

    def article_exists(self, url: str, fingerprint: Optional[str] = None) -> bool:
        """Check if article is already in DB by URL or fingerprint."""
        cursor = self.conn.cursor()
        
        # Primary: by URL
        cursor.execute("SELECT 1 FROM articles WHERE url = ?", (url,))
        if cursor.fetchone():
            return True
            
        # Fallback: by fingerprint
        if fingerprint:
            cursor.execute("SELECT 1 FROM articles WHERE fingerprint = ?", (fingerprint,))
            if cursor.fetchone():
                return True
        
        return False

    def insert_article(self, article: Article) -> bool:
        """Insert article. Returns True on success (not duplicate)."""
        if self.article_exists(article.url, article.fingerprint):
            return False
            
        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO articles 
                (url, title, source, published_at, content, summary, score, 
                 categories, fingerprint, raw_metadata, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article.url,
                article.title,
                article.source,
                article.published_at.isoformat() if article.published_at else None,
                article.content,
                article.summary,
                article.score,
                json.dumps(article.categories),
                article.fingerprint,
                json.dumps(article.raw_metadata),
                (article.fetched_at or datetime.now(timezone.utc)).isoformat()
            ))
            self.conn.commit()
            
            # Also log to history
            cursor.execute("""
                INSERT OR IGNORE INTO article_history (url, fingerprint, title)
                VALUES (?, ?, ?)
            """, (article.url, article.fingerprint, article.title))
            self.conn.commit()
            
            return True
        except sqlite3.IntegrityError:
            return False

    def get_recent_articles(self, hours: int = 48, limit: int = 100) -> List[Article]:
        """Get recent articles for context."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM articles 
            WHERE published_at IS NOT NULL
            ORDER BY published_at DESC 
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        articles = []
        for row in rows:
            art_dict = dict(row)
            if art_dict.get("categories"):
                art_dict["categories"] = json.loads(art_dict["categories"])
            if art_dict.get("raw_metadata"):
                art_dict["raw_metadata"] = json.loads(art_dict["raw_metadata"])
            articles.append(Article.from_dict(art_dict))
        return articles

    def get_articles_by_score(self, min_score: int = 6, limit: int = 50) -> List[Article]:
        """Get top scored articles."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM articles 
            WHERE score >= ? 
            ORDER BY score DESC, published_at DESC 
            LIMIT ?
        """, (min_score, limit))
        
        rows = cursor.fetchall()
        articles = []
        for row in rows:
            art_dict = dict(row)
            if art_dict.get("categories"):
                art_dict["categories"] = json.loads(art_dict["categories"])
            if art_dict.get("raw_metadata"):
                art_dict["raw_metadata"] = json.loads(art_dict["raw_metadata"])
            articles.append(Article.from_dict(art_dict))
        return articles

    def count_articles(self) -> int:
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM articles")
        return cursor.fetchone()[0]

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
