import json
from typing import List, Optional, Dict, Any
from models.article import Article

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

class LLMSummarizer:
    def __init__(self, model: str = "gpt-4o-mini", api_key: Optional[str] = None):
        self.model = model
        self.client = None
        if OpenAI and api_key:
            self.client = OpenAI(api_key=api_key)
    
    def summarize(self, article: Article) -> Optional[str]:
        """Generate a concise summary (1-3 sentences)."""
        if not self.client:
            return self._fallback_summary(article)
        
        prompt = self._build_prompt(article)
        
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert technical writer. Provide a clear, neutral 2-3 sentence summary of the AI news article. Focus on key facts, claims, and implications. No hype."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=180,
                temperature=0.3
            )
            summary = resp.choices[0].message.content.strip()
            return summary
        except Exception as e:
            print(f"[LLMSummarizer] Error: {e}")
            return self._fallback_summary(article)
    
    def batch_summarize(self, articles: List[Article], batch_size: int = 6) -> List[Article]:
        """Batch summarize articles and return updated list."""
        processed = []
        
        for i in range(0, len(articles), batch_size):
            batch = articles[i:i+batch_size]
            
            if not self.client:
                for art in batch:
                    art.summary = self._fallback_summary(art)
                processed.extend(batch)
                continue
            
            try:
                prompt = self._build_batch_prompt(batch)
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are an expert summarizer. For each article return a short 1-3 sentence summary. Return JSON array of strings in the exact same order: [\"summary1\", \"summary2\", ...]"},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=900,
                    temperature=0.3,
                    response_format={"type": "json_object"}
                )
                content = resp.choices[0].message.content.strip()
                summaries = json.loads(content)
                if isinstance(summaries, dict):
                    summaries = list(summaries.values())[0] if summaries else []
                
                for art, summ in zip(batch, summaries):
                    art.summary = summ.strip() if isinstance(summ, str) else self._fallback_summary(art)
                    processed.append(art)
            except Exception as e:
                print(f"[LLMSummarizer] Batch error: {e}")
                for art in batch:
                    art.summary = self._fallback_summary(art)
                    processed.append(art)
        
        return processed
    
    def _fallback_summary(self, article: Article) -> str:
        """Simple extractive fallback."""
        if article.content:
            text = article.content[:700]
            # Naive first sentences
            sentences = [s.strip() for s in text.split(". ") if len(s.strip()) > 30]
            return ". ".join(sentences[:3]) + "."
        return article.title + " (no summary available)"
    
    def _build_prompt(self, article: Article) -> str:
        text = f"Title: {article.title}\n"
        if article.content:
            text += f"Content excerpt:\n{article.content[:1600]}"
        return text
    
    def _build_batch_prompt(self, articles: List[Article]) -> str:
        lines = []
        for idx, art in enumerate(articles, 1):
            snippet = (art.content or "")[:700]
            lines.append(f"Article {idx}:\nTitle: {art.title}\nText: {snippet}")
        return "\n\n---\n\n".join(lines) + "\n\nReturn ONLY the JSON array of summaries."
