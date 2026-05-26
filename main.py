"""
Local AI Shopping Assistant — interactive RAG chatbot CLI.

Usage:
    python main.py                    # chat with existing data (auto-ingest if empty)
    python main.py --refresh          # re-scrape and reload before chatting
    python main.py --query "Galaxy S24"  # scrape different product on first run
"""

import argparse
import logging

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from config import ANTHROPIC_API_KEY
from scraper import get_seed_products, scrape_ebay
from vectorstore import ProductVectorStore
from chatbot import ShoppingChatbot

console = Console()


def _load_products(store: ProductVectorStore, query: str, refresh: bool = False):
    if refresh:
        store.clear()

    console.print(f"\n[yellow]Fetching product data for '[bold]{query}[/bold]'...[/yellow]")

    with console.status("[cyan]Scraping eBay listings (this may take ~30s)...[/cyan]"):
        live = scrape_ebay(query, max_pages=3)

    if live:
        console.print(f"[green]✓ Scraped {len(live)} live eBay listings[/green]")
    else:
        console.print("[yellow]⚠ Live scrape returned nothing — using seed data only[/yellow]")

    seed = get_seed_products()
    all_products = live + seed

    with console.status(f"[cyan]Embedding {len(all_products)} products into ChromaDB...[/cyan]"):
        added = store.add_products(all_products)

    console.print(f"[green]✓ {added} new products embedded. Store: {store.count()} total[/green]")


def _print_welcome(store: ProductVectorStore):
    stats = store.stats()
    title = Text("🛍  Local AI Shopping Assistant", style="bold cyan")
    subtitle = Text(
        f"Real data · ChromaDB vector store · Claude RAG · {stats['total']} listings",
        style="dim",
    )
    console.print(Panel.fit(f"{title}\n{subtitle}", border_style="cyan"))

    console.print()
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="dim")
    table.add_column(style="white")
    table.add_row("Products", str(stats["total"]))
    table.add_row("Price range", f"${stats['price_min']:.0f} – ${stats['price_max']:.0f}")
    table.add_row("Sources", ", ".join(stats.get("sources", {}).keys()))
    console.print(table)


def _print_examples():
    console.print()
    console.print("[dim]Try asking:[/dim]")
    examples = [
        "Find me the best value iPhone 14 under $600",
        "What's the cheapest iPhone 14 Pro in good condition?",
        "Compare 128GB vs 256GB — is it worth the extra cost?",
        "Which condition should I buy for daily use?",
        "Show me all unlocked options under $500",
    ]
    for ex in examples:
        console.print(f"  [dim cyan]•[/dim cyan] [italic]{ex}[/italic]")
    console.print()
    console.print("[dim]Commands: [bold]reset[/bold] (clear history) · [bold]stats[/bold] · [bold]quit[/bold][/dim]\n")


def main():
    parser = argparse.ArgumentParser(description="AI Shopping Assistant")
    parser.add_argument("--refresh", action="store_true", help="Re-scrape products before chatting")
    parser.add_argument("--query", default="iPhone 14", help="Product to search (default: iPhone 14)")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)

    if not ANTHROPIC_API_KEY:
        console.print("[red bold]Error:[/red bold] ANTHROPIC_API_KEY is not set.")
        console.print("Create a [cyan].env[/cyan] file with ANTHROPIC_API_KEY=sk-ant-... and retry.")
        return

    store = ProductVectorStore()

    if store.count() == 0 or args.refresh:
        _load_products(store, args.query, refresh=args.refresh)
    else:
        console.print(f"[green]✓ Using existing database ({store.count()} products)[/green]")

    _print_welcome(store)
    _print_examples()

    chatbot = ShoppingChatbot(store)

    while True:
        try:
            user_input = Prompt.ask("[bold cyan]You[/bold cyan]")
        except (KeyboardInterrupt, EOFError):
            break

        user_input = user_input.strip()
        if not user_input:
            continue

        cmd = user_input.lower()
        if cmd in ("quit", "exit", "q"):
            break

        if cmd == "reset":
            chatbot.reset()
            console.print("[yellow]Conversation history cleared.[/yellow]")
            continue

        if cmd == "stats":
            stats = store.stats()
            table = Table(title="Store Stats", header_style="bold cyan")
            table.add_column("Metric")
            table.add_column("Value")
            for k, v in stats.items():
                if k != "sources":
                    table.add_row(k, str(v))
            for src, cnt in stats.get("sources", {}).items():
                table.add_row(f"source: {src}", str(cnt))
            console.print(table)
            continue

        console.print()
        console.print("[bold green]Assistant[/bold green]: ", end="")
        chatbot.chat(user_input)
        console.print()

    console.print("[dim]Goodbye![/dim]")


if __name__ == "__main__":
    main()
