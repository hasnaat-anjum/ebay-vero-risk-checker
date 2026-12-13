"""Built-in demo listings: a hand-verifiable mix of safe and risky drafts."""

from __future__ import annotations

from .models import Listing
from .scanner import scan_many

DEMO_LISTINGS: list[Listing] = [
    Listing(
        title="Stainless Steel Water Bottle 32 oz Insulated Leak Proof",
        description="Double-wall insulated bottle keeps drinks cold 24 hours.",
        brand="Unbranded", category="Sporting Goods",
        source="Wholesale supplier, invoice on file", sku="DEMO-001",
        price="14.99",
    ),
    Listing(
        title="Clear Silicone Phone Case Compatible with iPhone 15 Shockproof",
        description="Generic clear case. Not made by the phone manufacturer.",
        brand="Unbranded", category="Cell Phone Accessories",
        source="Wholesale supplier, invoice on file", sku="DEMO-002",
        price="8.99",
    ),
    Listing(
        title="Nike Air Running Shoes Authentic Original",
        description="Brand new Nike shoes, genuine quality.",
        brand="Nike", category="Athletic Shoes",
        source="AliExpress seller, no invoice", sku="DEMO-003",
        price="39.99",
    ),
    Listing(
        title="Designer Handbag Inspired by Gucci Replica Style",
        description="Luxury look handbag, dupe style.",
        brand="Does not apply", category="Women's Handbags",
        source="Marketplace seller", sku="DEMO-004",
        price="24.99",
    ),
    Listing(
        title="Hydro Flask Style Insulated Bottle Genuine Quality",
        description="Keeps drinks cold all day.",
        brand="", category="Sporting Goods",
        source="Wholesale supplier", sku="DEMO-005",
        price="12.99",
    ),
    Listing(
        title="Wireless Earbuds Bluetooth 5.3 Works with Apple Phones",
        description="Generic earbuds with charging case, 30 hour battery.",
        brand="Unbranded", category="Headphones",
        source="Wholesale supplier, invoice on file", sku="DEMO-006",
        price="19.99",
    ),
]


def run_demo():
    """Scan the demo listings, riskiest first."""
    return scan_many(DEMO_LISTINGS)
