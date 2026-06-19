import os
import requests
from typing import List
from models.article import Article

def deliver_telegram(articles: List[Article], bot_token: str = None, chat_id: str = None):
    """Send Telegram message via Bot API."""
    if not bot_token:
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not chat_id:
        chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not bot_token or not chat_id:
        print("[Telegram] Bot token or chat ID not configured")
        return
    
    if not articles:
        return
    
    header = f"🧠 *AI News Digest* — {len(articles)} articles\n\n"
    message = header
    
    for i, art in enumerate(articles[:10], 1):
        score = art.score or 0
        emoji = "🔥" if score >= 8 else "📈" if score >= 6 else ""
        
        msg_line = f"{i}. {emoji} [{art.title}]({art.url})\n"
        if art.summary:
            msg_line += f"   _{art.summary[:140]}…_\n"
        msg_line += f"   `{art.source}` • Score: {score}/10\n\n"
        
        if len(message) + len(msg_line) > 3800:
            break
        message += msg_line
    
    message += "_via AI News Agent_"
    
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    
    try:
        resp = requests.post(url, json=payload, timeout=15)
        if resp.status_code == 200:
            print(f"[Telegram] Delivered {len(articles)} articles")
        else:
            print(f"[Telegram] Failed: {resp.text}")
    except Exception as e:
        print(f"[Telegram] Error: {e}")
