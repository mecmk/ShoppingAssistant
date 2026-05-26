from dataclasses import dataclass, asdict, field
import hashlib
import re


@dataclass
class Product:
    id: str
    title: str
    price: float
    condition: str
    source: str
    url: str
    storage: str = ""
    color: str = ""
    carrier: str = ""

    def to_text(self) -> str:
        parts = [f"Product: {self.title}", f"Price: ${self.price:.2f}", f"Condition: {self.condition}", f"Source: {self.source}"]
        if self.storage:
            parts.append(f"Storage: {self.storage}")
        if self.color:
            parts.append(f"Color: {self.color}")
        if self.carrier:
            parts.append(f"Carrier: {self.carrier}")
        return " | ".join(parts)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["price"] = float(d["price"])
        return d


def make_product_id(title: str, source: str, price: float) -> str:
    raw = f"{title.lower().strip()}{source.lower()}{price:.2f}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def extract_storage(title: str) -> str:
    m = re.search(r"(\d+)\s*(?:GB|TB)", title, re.IGNORECASE)
    return f"{m.group(1)}GB" if m else ""


def extract_color(title: str) -> str:
    colors = ["Midnight", "Starlight", "Blue", "Purple", "Red", "Black", "White", "Yellow", "Green", "Pink", "Gold", "Silver", "Alpine Green", "Deep Purple"]
    for c in colors:
        if c.lower() in title.lower():
            return c
    return ""


def extract_carrier(title: str) -> str:
    title_l = title.lower()
    if "unlocked" in title_l or "factory unlocked" in title_l:
        return "Unlocked"
    if "at&t" in title_l or "att" in title_l:
        return "AT&T"
    if "verizon" in title_l:
        return "Verizon"
    if "t-mobile" in title_l or "tmobile" in title_l:
        return "T-Mobile"
    if "sprint" in title_l:
        return "Sprint"
    return ""
