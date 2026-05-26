"""
Scrape product listings from eBay with realistic seed data as fallback.
Polite scraping: 2s delay between pages, respects timeouts.
"""

import re
import time
import logging
from typing import List, Optional

import requests
from bs4 import BeautifulSoup

from models import Product, make_product_id, extract_storage, extract_color, extract_carrier

logger = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def scrape_ebay(query: str, max_pages: int = 3) -> List[Product]:
    products: List[Product] = []

    for page in range(1, max_pages + 1):
        params = {
            "_nkw": query,
            "_sacat": "9355",  # Cell Phones & Smartphones
            "LH_BIN": "1",     # Buy It Now only
            "_pgn": page,
            "_ipg": "60",
            "rt": "nc",
        }
        try:
            resp = requests.get(
                "https://www.ebay.com/sch/i.html",
                params=params,
                headers=_HEADERS,
                timeout=15,
            )
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.warning(f"eBay page {page} request failed: {e}")
            break

        soup = BeautifulSoup(resp.text, "lxml")
        items = soup.select("li.s-item")
        logger.info(f"Page {page}: found {len(items)} raw items")

        parsed = [_parse_item(item) for item in items]
        valid = [p for p in parsed if p is not None]
        products.extend(valid)
        logger.info(f"Page {page}: kept {len(valid)} valid products")

        if len(items) < 20:
            break

        time.sleep(2)

    logger.info(f"eBay scrape complete: {len(products)} products")
    return products


def _parse_item(item) -> Optional[Product]:
    try:
        # Title — try multiple selectors since eBay's HTML structure can vary
        title_el = (
            item.select_one("div.s-item__title span")
            or item.select_one("span.s-item__title")
            or item.select_one(".s-item__title")
        )
        if not title_el:
            return None
        title = title_el.get_text(strip=True)
        if not title or "Shop on eBay" in title:
            return None

        # Price
        price_el = item.select_one("span.s-item__price")
        if not price_el:
            return None
        price_text = price_el.get_text(strip=True)
        m = re.search(r"\$([0-9,]+\.?\d*)", price_text)
        if not m:
            return None
        price = float(m.group(1).replace(",", ""))
        if price < 50 or price > 2500:
            return None

        # Condition
        cond_el = item.select_one("span.SECONDARY_INFO") or item.select_one(".s-item__condition")
        condition = cond_el.get_text(strip=True) if cond_el else "Unknown"

        # URL (strip tracking params)
        url_el = item.select_one("a.s-item__link")
        url = url_el.get("href", "").split("?")[0] if url_el else ""

        return Product(
            id=make_product_id(title, "eBay", price),
            title=title,
            price=price,
            condition=condition,
            source="eBay",
            url=url,
            storage=extract_storage(title),
            color=extract_color(title),
            carrier=extract_carrier(title),
        )
    except Exception as e:
        logger.debug(f"Item parse error: {e}")
        return None


# ---------------------------------------------------------------------------
# Seed data — realistic iPhone 14 listings covering many price/condition combos
# Used when scraping fails or to supplement live data.
# ---------------------------------------------------------------------------

_SEED = [
    # (title, price, condition, source, url)
    ("Apple iPhone 14 128GB Midnight Unlocked - Factory Unlocked Excellent", 529.99, "Excellent - Refurbished", "Back Market", "https://backmarket.com/p/iphone-14-128gb-midnight"),
    ("Apple iPhone 14 128GB Blue AT&T - Good Condition", 449.00, "Good", "eBay", "https://ebay.com/itm/seed_001"),
    ("Apple iPhone 14 256GB Starlight Unlocked - Like New Open Box", 574.99, "Like New", "eBay", "https://ebay.com/itm/seed_002"),
    ("Apple iPhone 14 128GB Purple T-Mobile - Excellent", 499.00, "Excellent", "Swappa", "https://swappa.com/listing/seed_003"),
    ("Apple iPhone 14 128GB (PRODUCT)RED Verizon - Good+", 430.00, "Good", "eBay", "https://ebay.com/itm/seed_004"),
    ("Apple iPhone 14 256GB Midnight Unlocked - Excellent Condition", 589.00, "Excellent", "Swappa", "https://swappa.com/listing/seed_005"),
    ("Apple iPhone 14 512GB Blue Unlocked - Like New", 649.99, "Like New", "Back Market", "https://backmarket.com/p/iphone-14-512gb-blue"),
    ("Apple iPhone 14 128GB Yellow Unlocked - New Sealed Box", 599.00, "New", "eBay", "https://ebay.com/itm/seed_006"),
    ("Apple iPhone 14 256GB Purple Unlocked - Very Good", 545.00, "Very Good", "Decluttr", "https://decluttr.com/seed_007"),
    ("Apple iPhone 14 128GB Starlight AT&T - Fair Condition", 380.00, "Fair", "eBay", "https://ebay.com/itm/seed_008"),
    ("Apple iPhone 14 Plus 128GB Midnight Unlocked - Good", 519.99, "Good", "Back Market", "https://backmarket.com/p/iphone-14-plus-128gb"),
    ("Apple iPhone 14 Plus 256GB Blue Unlocked - Excellent", 599.00, "Excellent", "Swappa", "https://swappa.com/listing/seed_009"),
    ("Apple iPhone 14 Pro 128GB Deep Purple Unlocked - Excellent", 699.00, "Excellent", "Swappa", "https://swappa.com/listing/seed_010"),
    ("Apple iPhone 14 Pro 256GB Space Black Unlocked - Like New", 789.00, "Like New", "Back Market", "https://backmarket.com/p/iphone-14-pro-256gb"),
    ("Apple iPhone 14 Pro Max 128GB Gold Unlocked - Good", 749.00, "Good", "eBay", "https://ebay.com/itm/seed_011"),
    ("Apple iPhone 14 Pro Max 256GB Deep Purple Unlocked - Excellent", 849.00, "Excellent", "Swappa", "https://swappa.com/listing/seed_012"),
    ("Apple iPhone 14 128GB Midnight Unlocked - Refurbished Good", 410.00, "Good - Refurbished", "Amazon Renewed", "https://amazon.com/renewed/seed_013"),
    ("Apple iPhone 14 256GB Red Unlocked - Very Good Condition", 555.00, "Very Good", "eBay", "https://ebay.com/itm/seed_014"),
    ("Apple iPhone 14 128GB Starlight Unlocked No Face ID Issue", 310.00, "For Parts/Not Working", "eBay", "https://ebay.com/itm/seed_015"),
    ("Apple iPhone 14 128GB Blue Unlocked - Brand New Sealed", 699.99, "New", "eBay", "https://ebay.com/itm/seed_016"),
    ("Apple iPhone 14 256GB Midnight Unlocked - Good Battery 89%", 490.00, "Good", "Swappa", "https://swappa.com/listing/seed_017"),
    ("Apple iPhone 14 128GB Yellow Sprint Unlocked - Excellent", 485.00, "Excellent", "eBay", "https://ebay.com/itm/seed_018"),
    ("Apple iPhone 14 512GB Starlight Unlocked - Excellent", 659.00, "Excellent", "Swappa", "https://swappa.com/listing/seed_019"),
    ("Apple iPhone 14 Pro 128GB Silver Unlocked - Good Condition", 669.00, "Good", "Back Market", "https://backmarket.com/p/iphone-14-pro-128gb-silver"),
    ("Apple iPhone 14 256GB Purple AT&T - Very Good", 525.00, "Very Good", "eBay", "https://ebay.com/itm/seed_020"),
]


def get_seed_products() -> List[Product]:
    products = []
    for title, price, condition, source, url in _SEED:
        products.append(Product(
            id=make_product_id(title, source, price),
            title=title,
            price=price,
            condition=condition,
            source=source,
            url=url,
            storage=extract_storage(title),
            color=extract_color(title),
            carrier=extract_carrier(title),
        ))
    return products
