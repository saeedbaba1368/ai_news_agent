from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
import json

@dataclass
class Article:
    url: str
    title: str
    source: str
    published_at: Optional[datetime] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    score: Optional[int] = None  # 1-10
    categories: List[str] = field(default_factory=list)
    fingerprint: Optional[str] = None
    raw_metadata: Dict[str, Any] = field(default_factory=dict)
    fetched_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        data = {
            "url": self.url,
            "title": self.title,
            "source": self.source,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "content": self.content,
            "summary": self.summary,
            "score": self.score,
            "categories": self.categories,
            "fingerprint": self.fingerprint,
            "raw_metadata": self.raw_metadata,
            "fetched_at": self.fetched_at.isoformat() if self.fetched_at else None,
        }
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Article":
        if data.get("published_at"):
            data["published_at"] = datetime.fromisoformat(data["published_at"])
        if data.get("fetched_at"):
            data["fetched_at"] = datetime.fromisoformat(data["fetched_at"])
        return cls(**data)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
