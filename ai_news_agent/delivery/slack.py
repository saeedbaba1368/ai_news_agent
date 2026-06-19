from typing import List
import requests
import os
from models.article import Article

def deliver_slack(articles: List[Article], webhook_url: str = None):
    """Send formatted Slack blocks."""
    if not webhook_url:
        webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("[Slack] No webhook URL configured")
        return
    
    if not articles:
        return
    
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🧠 AI News Digest"
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*{len(articles)} new high-quality AI articles*"
            }
        },
        {"type": "divider"}
    ]
    
    for article in articles[:12]:
        score = article.score or 0
        emoji = "🔥" if score >= 8 else "📈" if score >= 6 else "📰"
        
        text = f"{emoji} *<{article.url}|{article.title}>*\n"
        if article.summary:
            text += f"_{article.summary[:180]}…_\n"
        text += f"_{article.source}_ • Score: {score}/10"
        
        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": text}
        })
        
        if len(blocks) > 42:  # Slack block limit
            break
    
    blocks.append({"type": "divider"})
    blocks.append({
        "type": "context",
        "elements": [{"type": "mrkdwn", "text": "AI News Agent • Powered by rich pipeline"}]
    })
    
    try:
        resp = requests.post(webhook_url, json={"blocks": blocks}, timeout=10)
        resp.raise_for_status()
        print(f"[Slack] Delivered {len(articles)} articles successfully")
    except Exception as e:
        print(f"[Slack] Error sending: {e}")
