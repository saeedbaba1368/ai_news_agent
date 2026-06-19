from typing import List
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.markdown import Markdown
from models.article import Article

console = Console()

def deliver_console(articles: List[Article], title: str = "AI News Digest"):
    """Print a beautiful formatted news digest to console using Rich."""
    if not articles:
        console.print("[yellow]No new articles to display.[/yellow]")
        return
    
    console.print("\n")
    console.rule(f"[bold cyan]{title}[/bold cyan] • {len(articles)} articles", style="cyan")
    
    # Group by category
    grouped = {}
    for art in articles:
        cats = art.categories or ["Uncategorized"]
        for cat in cats:
            if cat not in grouped:
                grouped[cat] = []
            grouped[cat].append(art)
    
    for category, cat_articles in sorted(grouped.items()):
        console.print(f"\n[bold magenta]▶ {category}[/bold magenta] ({len(cat_articles)})")
        
        for i, article in enumerate(cat_articles[:8], 1):  # Limit per category for console
            score_color = "green" if (article.score or 0) >= 8 else "yellow" if (article.score or 0) >= 6 else "red"
            
            panel_content = f"[bold]{article.title}[/bold]\n"
            
            if article.summary:
                panel_content += f"\n[dim]{article.summary}[/dim]\n"
            
            meta = f"[dim]{article.source}"
            if article.published_at:
                meta += f" • {article.published_at.strftime('%b %d')}"
            if article.score:
                meta += f" • Score: [{score_color}]{article.score}/10[/]"
            meta += "[/dim]"
            panel_content += meta
            
            if article.url:
                panel_content += f"\n[link={article.url}]🔗 Read more[/link]"
            
            console.print(Panel(
                panel_content,
                border_style="bright_black",
                padding=(0, 1),
                width=100
            ))
    
    console.print("\n[dim]Powered by AI News Agent • All sources deduplicated & ranked[/dim]\n")
