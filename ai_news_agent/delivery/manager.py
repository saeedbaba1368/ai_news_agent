from typing import List, Dict, Any
from models.article import Article
from delivery.console import deliver_console
from delivery.slack import deliver_slack
from delivery.telegram import deliver_telegram
from delivery.email import deliver_email

class DeliveryManager:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.delivery_cfg = config.get("delivery", {})
    
    def deliver(self, articles: List[Article]):
        if not articles:
            print("[Delivery] No articles to deliver.")
            return
        
        # Always deliver to console
        if self.delivery_cfg.get("console", {}).get("enabled", True):
            deliver_console(articles)
        
        # Slack
        if self.delivery_cfg.get("slack", {}).get("enabled", False):
            webhook = self.delivery_cfg.get("slack", {}).get("webhook_url") or None
            deliver_slack(articles, webhook_url=webhook)
        
        # Telegram
        if self.delivery_cfg.get("telegram", {}).get("enabled", False):
            deliver_telegram(articles)
        
        # Email
        if self.delivery_cfg.get("email", {}).get("enabled", False):
            email_cfg = self.delivery_cfg.get("email", {})
            deliver_email(
                articles,
                smtp_host=email_cfg.get("smtp_host"),
                from_email=email_cfg.get("from_email"),
                to_email=email_cfg.get("to_email"),
                username=email_cfg.get("username"),
                password=email_cfg.get("password")
            )
