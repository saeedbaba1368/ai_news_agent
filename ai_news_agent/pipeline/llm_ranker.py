import json
from typing import List, Optional
from models.article import Article

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

class LLMRanker:
    def __init__(self, model: str = "gpt-4o-mini", api_key: Optional[str] = None):
        self.model = model
        self.client = None
        if OpenAI and api_key:
            self.client = OpenAI(api_key=api_key)
    
    def score_article(self, article: Article, keywords: List[str] = None) -> int:
        """Score single article 1-10 for AI relevance."""
        if not self.client:
            # Fallback heuristic if no LLM
            return self._heuristic_score(article)
        
        prompt = self._build_score_prompt(article, keywords)
        
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert AI news curator. Score articles 1-10 for relevance to cutting-edge AI, LLMs, machine learning and related tech. Respond ONLY with a single integer from 1-10."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=5,
                temperature=0.1
            )
            content = resp.choices[0].message.content.strip()
            score = int(''.join(filter(str.isdigit, content)))
            return max(1, min(10, score))
        except Exception as e:
            print(f"[LLMRanker] Scoring error: {e}")
            return self._heuristic_score(article)
    
    def batch_score(self, articles: List[Article], keywords: List[str] = None, batch_size: int = 8) -> List[Article]:
        """Batch score articles. Returns updated articles with .score set."""
        if not self.client:
            for art in articles:
                art.score = self._heuristic_score(art)
            return articles
        
        scored = []
        for i in range(0, len(articles), batch_size):
            batch = articles[i : i + batch_size]
            try:
                prompt = self._build_batch_prompt(batch, keywords)
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are an expert AI news curator. For each article, score relevance 1-10. Output ONLY a JSON array of integers [score1, score2, ...] with same order as input."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=120,
                    temperature=0.0,
                    response_format={"type": "json_object"}
                )
                content = resp.choices[0].message.content.strip()
                scores = json.loads(content)
                if isinstance(scores, dict):
                    scores = scores.get("scores", scores.get("results", list(scores.values())[0]))
                
                for art, score in zip(batch, scores):
                    try:
                        score = int(score)
                        art.score = max(1, min(10, score))
                    except:
                        art.score = self._heuristic_score(art)
                    scored.append(art)
            except Exception as e:
                print(f"[LLMRanker] Batch scoring failed: {e}")
                for art in batch:
                    art.score = self._heuristic_score(art)
                    scored.append(art)
        
        print(f"[LLMRanker] Scored {len(scored)} articles")
        return scored
    
    def _heuristic_score(self, article: Article) -> int:
        """Simple fallback scoring."""
        score = 4
        text = (article.title or "").lower() + " " + (article.content or "")[:600].lower()
        
        high_value = ["gpt", "llm", "openai", "claude", "gemini", "llama", "anthropic", "deepmind", "multimodal", "agent", "transformer", "foundation model"]
        for kw in high_value:
            if kw in text:
                score += 2
        
        if any(kw in text for kw in ["research", "arxiv", "paper", "breakthrough", "sota"]):
            score += 1
        
        if article.source in ["arXiv", "Hacker News"]:
            score += 1
        
        return max(3, min(10, score))
    
    def _build_score_prompt(self, article: Article, keywords: List[str] = None) -> str:
        text = f"Title: {article.title}\nSource: {article.source}\n"
        if article.content:
            text += f"Content: {article.content[:900]}\n"
        if keywords:
            text += f"Target keywords: {', '.join(keywords)}\n"
        text += "Score 1-10:"
        return text
    
    def _build_batch_prompt(self, articles: List[Article], keywords: List[str] = None) -> str:
        lines = []
        for idx, art in enumerate(articles, 1):
            snippet = art.content[:650] if art.content else ""
            lines.append(f"{idx}. Title: {art.title}\n   Source: {art.source}\n   Snippet: {snippet}")
        prompt = "\n\n".join(lines)
        if keywords:
            prompt += f"\n\nTarget keywords: {', '.join(keywords)}"
        prompt += "\n\nReturn JSON array of scores only, e.g. [8, 5, 9, 3]"
        return prompt
