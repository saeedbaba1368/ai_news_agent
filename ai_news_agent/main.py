#!/usr/bin/env python3
"""
AI News Agent
A robust, modular news aggregator focused on AI/LLM/ML topics.
"""

import os
import sys
import yaml
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from sources.manager import SourceManager
from storage.db import NewsDatabase
from pipeline.orchestrator import Pipeline
from delivery.manager import DeliveryManager
from models.article import Article

def load_config() -> dict:
    """Load configuration from YAML + environment overrides."""
    config_path = Path(__file__).parent / "config" / "config.yaml"
    
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    
    # Load environment variables
    load_dotenv()
    
    # Inject API keys from environment
    sources_cfg = config.setdefault("sources", {})
    
    # NewsAPI
    if sources_cfg.get("newsapi", {}).get("enabled"):
        key = os.getenv(sources_cfg["newsapi"].get("api_key_env", "NEWSAPI_KEY"))
        if key:
            sources_cfg["newsapi"]["api_key"] = key
    
    # GNews
    if sources_cfg.get("gnews", {}).get("enabled"):
        key = os.getenv(sources_cfg["gnews"].get("api_key_env", "GNEWS_API_KEY"))
        if key:
            sources_cfg["gnews"]["api_key"] = key
    
    return config

def main():
    print("=" * 60)
    print("🧠 AI NEWS AGENT")
    print(f"   Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Load config
    config = load_config()
    general_cfg = config.get("general", {})
    
    # OpenAI key for LLM features
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("⚠️  OPENAI_API_KEY not found. LLM ranking/summarization will use heuristic fallbacks.")
    
    # Initialize components
    db_path = config.get("storage", {}).get("db_path", "data/news.db")
    db = NewsDatabase(db_path)
    
    print(f"📦 Database: {db_path} ({db.count_articles()} articles stored)")
    
    # 1. FETCH from sources
    print("\n📡 FETCHING FROM SOURCES...")
    source_manager = SourceManager(config)
    raw_articles = source_manager.fetch_all()
    
    if not raw_articles:
        print("No articles fetched from any source.")
        db.close()
        return
    
    # 2. RUN PIPELINE
    pipeline = Pipeline(config, db, openai_key=openai_key)
    processed_articles = pipeline.run(raw_articles)
    
    if not processed_articles:
        print("\n✅ No new high-quality AI articles found today.")
        db.close()
        return
    
    # 3. DELIVER
    print(f"\n📬 DELIVERING {len(processed_articles)} articles...")
    delivery = DeliveryManager(config)
    delivery.deliver(processed_articles)
    
    # Final stats
    print("\n" + "=" * 60)
    print(f"✅ Done. {len(processed_articles)} new articles delivered.")
    print(f"📊 Total articles in DB: {db.count_articles()}")
    print("=" * 60)
    
    db.close()

if __name__ == "__main__":
    main()
