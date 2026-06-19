import hashlib
import re
from datetime import datetime, timezone
from typing import Optional
from rapidfuzz import fuzz

def generate_fingerprint(text: str) -> str:
    """Create a normalized fingerprint for deduplication."""
    if not text:
        return ""
    # Lowercase, remove non-alphanum, collapse spaces
    cleaned = re.sub(r'[^a-z0-9\s]', '', text.lower().strip())
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return hashlib.md5(cleaned.encode()).hexdigest()[:16]

def fuzzy_title_match(title1: str, title2: str, threshold: int = 85) -> bool:
    """Check if two titles are similar using fuzzy matching."""
    if not title1 or not title2:
        return False
    score = fuzz.ratio(title1.lower(), title2.lower())
    return score >= threshold

def normalize_url(url: str) -> str:
    """Normalize URL for dedup (strip query params, trailing slash, etc.)"""
    if not url:
        return ""
    # Remove common tracking params
    url = re.sub(r'[?&](utm_|fbclid|ref|source|campaign)=[^&]+', '', url)
    url = url.rstrip('/')
    return url.lower()

def parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parse various date formats to UTC datetime."""
    if not date_str:
        return None
    from dateutil import parser
    try:
        dt = parser.parse(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None

def is_recent(dt: Optional[datetime], hours: int = 48) -> bool:
    """Check if datetime is within the last N hours."""
    if not dt:
        return True
    now = datetime.now(timezone.utc)
    delta = (now - dt).total_seconds() / 3600
    return delta <= hours
