"""
Standalone ingestion script — scrape products and load them into the vector store.

Usage:
    python ingest.py                        # iPhone 14, 3 pages, keep existing data
    python ingest.py --query "Samsung S24"  # different product
    python ingest.py --pages 5              # scrape more pages
    python ingest.py --clear                # wipe and rebuild
    python ingest.py --seed-only            # load seed data without scraping
"""

import argparse
import logging

from rich.console import Console
from rich.table import Table

from scraper import get_seed_products, scrape_ebay
from vectorstore import ProductVectorStore

console = Console()


def main():
    parser = argparse.ArgumentParser(description="Ingest products into the vector store")
    parser.add_argument("--query", default="iPhone 14", help="eBay search query")
    parser.add_argument("--pages", type=int, default=3, help="eBay pages to scrape (default: 3)")
    parser.add_argument("--clear", action="store_true", help="Clear existing data before ingesting")
    parser.add_argument("--seed-only", action="store_true", help="Skip scraping, load seed data only")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)

    store = ProductVectorStore()

    if args.clear:
        store.clear()
        console.print("[yellow]Cleared existing vector store.[/yellow]")

    products = []

    if not args.seed_only:
        console.print(f"[cyan]Scraping eBay for:[/cyan] [bold]{args.query}[/bold] ({args.pages} pages)")
        with console.status("Scraping..."):
            products = scrape_ebay(args.query, max_pages=args.pages)

        if products:
            console.print(f"[green]Scraped {len(products)} live listings.[/green]")
        else:
            console.print("[yellow]Live scrape returned no results (eBay may be blocking). Using seed data.[/yellow]")

    seed = get_seed_products()
    console.print(f"[cyan]Adding {len(seed)} seed products...[/cyan]")
    products.extend(seed)

    with console.status(f"Embedding {len(products)} products and writing to ChromaDB..."):
        added = store.add_products(products)

    stats = store.stats()
    table = Table(title="Vector Store Summary", show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")
    table.add_row("Total products", str(stats["total"]))
    table.add_row("Newly added", str(added))
    table.add_row("Price range", f"${stats['price_min']:.0f} – ${stats['price_max']:.0f}")
    table.add_row("Average price", f"${stats['price_avg']:.2f}")
    for src, cnt in stats.get("sources", {}).items():
        table.add_row(f"  {src}", str(cnt))

    console.print(table)


if __name__ == "__main__":
    main()
