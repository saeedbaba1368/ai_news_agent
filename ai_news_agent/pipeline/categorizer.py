import json
from typing import List, Dict, Optional
from models.article import Article

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

CATEGORIES = [
    "LLM & Foundation Models",
    "Research & Papers",
    "AI Agents & Automation",
    "Computer Vision & Multimodal",
    "AI Ethics, Safety & Policy",
    "Industry & Applications",
    "Tools & Frameworks",
    "Startups & Funding",
    "Hardware & Infrastructure"
]

class Categorizer:
    def __init__(self, model: str = "gpt-4o-mini", api_key: Optional[str] = None):
        self.model = model
        self.client = None
        if OpenAI and api_key:
            self.client = OpenAI(api_key=api_key)
    
    def categorize(self, article: Article) -> List[str]:
        """Categorize a single article."""
        if not self.client:
            return self._heuristic_categorize(article)
        
        prompt = f"""Classify this AI news article into up to 2 of the following categories:
{CATEGORIES}

Title: {article.title}
Content: {(article.content or article.summary or '')[:800]}

Return ONLY a JSON list like: ["LLM & Foundation Models", "Industry & Applications"]"""
        
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a precise AI news classifier. Only use the provided category names."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=60,
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            content = resp.choices[0].message.content.strip()
            cats = json.loads(content)
            if isinstance(cats, dict):
                cats = cats.get("categories", cats.get("results", []))
            return [c for c in cats if c in CATEGORIES][:2]
        except Exception:
            return self._heuristic_categorize(article)
    
    def batch_categorize(self, articles: List[Article], batch_size: int = 10) -> List[Article]:
        processed = []
        for i in range(0, len(articles), batch_size):
            batch = articles[i:i+batch_size]
            if not self.client:
                for art in batch:
                    art.categories = self._heuristic_categorize(art)
                processed.extend(batch)
                continue
            
            try:
                prompt = self._build_batch_prompt(batch)
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "Categorize AI articles. Return JSON with key 'results' containing a list of category lists matching input order."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=300,
                    temperature=0.1,
                    response_format={"type": "json_object"}
                )
                data = json.loads(resp.choices[0].message.content)
                results = data.get("results", [])
                
                for art, cats in zip(batch, results):
                    if isinstance(cats, list):
                        art.categories = [c for c in cats if c in CATEGORIES][:2]
                    else:
                        art.categories = self._heuristic_categorize(art)
                    processed.append(art)
            except Exception as e:
                print(f"[Categorizer] Batch error: {e}")
                for art in batch:
                    art.categories = self._heuristic_categorize(art)
                    processed.append(art)
        
        print(f"[Categorizer] Categorized {len(processed)} articles")
        return processed
    
    def _heuristic_categorize(self, article: Article) -> List[str]:
        text = (article.title + " " + (article.content or "") + " " + (article.summary or "")).lower()
        cats = []
        
        if any(x in text for x in ["llm", "gpt", "claude", "llama", "gemini", "foundation model"]):
            cats.append("LLM & Foundation Models")
        if any(x in text for x in ["arxiv", "paper", "research", "study", "model", "sota"]):
            cats.append("Research & Papers")
        if any(x in text for x in ["agent", "automation", "tool use", "multi-agent"]):
            cats.append("AI Agents & Automation")
        if any(x in text for x in ["vision", "image", "video", "multimodal", "clip", "dall"]):
            cats.append("Computer Vision & Multimodal")
        if any(x in text for x in ["ethics", "safety", "alignment", "policy", "regulation", "bias"]):
            cats.append("AI Ethics, Safety & Policy")
        if any(x in text for x in ["startup", "funding", "acquired", "valuation"]):
            cats.append("Startups & Funding")
        if any(x in text for x in ["gpu", "chip", "hardware", "inference", "training"]):
            cats.append("Hardware & Infrastructure")
        if any(x in text for x in ["framework", "library", "tool", "huggingface", "langchain"]):
            cats.append("Tools & Frameworks")
        
        if not cats:
            cats = ["Industry & Applications"]
        
        return cats[:2]
