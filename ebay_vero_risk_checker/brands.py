"""Built-in starter list of well-known brands commonly protected on eBay.

IMPORTANT: This is a small, hand-maintained *starter* list for pre-publish
self-checks. It is NOT eBay's VeRO (Verified Rights Owner) database, it is
not complete, and it is not legal advice. eBay's VeRO programme has
thousands of rights owners; absence of a brand here never means a listing
is safe. If a product is not genuine or you are not authorised to sell it
under that brand, do not list it.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Brand:
    """One protected brand in the starter list."""

    name: str
    category: str
    risk: str  # "high" or "medium" -- how aggressively the owner polices eBay
    aliases: tuple[str, ...] = ()

    def all_names(self) -> tuple[str, ...]:
        return (self.name,) + self.aliases


def _b(name, category, risk="high", aliases=()):
    return Brand(name=name, category=category, risk=risk, aliases=tuple(aliases))


# (name, category, risk, aliases). Aliases cover common misspellings,
# squashed spellings and product-line names sellers copy from suppliers.
BRANDS: tuple[Brand, ...] = (
    # --- Fashion, footwear and luxury -------------------------------------
    _b("Nike", "Fashion & Footwear", "high", ("Air Jordan", "Jordan Brand")),
    _b("Adidas", "Fashion & Footwear", "high", ("Adidas Originals",)),
    _b("Puma", "Fashion & Footwear", "medium"),
    _b("Reebok", "Fashion & Footwear", "medium"),
    _b("New Balance", "Fashion & Footwear", "medium"),
    _b("Levi's", "Fashion & Footwear", "high", ("Levis", "Levi Strauss")),
    _b("Louis Vuitton", "Luxury", "high"),
    _b("Gucci", "Luxury", "high"),
    _b("Chanel", "Luxury", "high"),
    _b("Prada", "Luxury", "high"),
    _b("Hermès", "Luxury", "high", ("Hermes",)),
    _b("Dior", "Luxury", "high", ("Christian Dior",)),
    _b("Burberry", "Luxury", "high"),
    _b("Versace", "Luxury", "high"),
    _b("Armani", "Luxury", "high", ("Giorgio Armani", "Emporio Armani")),
    _b("Ralph Lauren", "Fashion & Footwear", "high", ("Polo Ralph Lauren",)),
    _b("Tommy Hilfiger", "Fashion & Footwear", "medium"),
    _b("Calvin Klein", "Fashion & Footwear", "medium"),
    _b("Michael Kors", "Luxury", "high"),
    _b("Coach", "Luxury", "high"),
    _b("Kate Spade", "Luxury", "high"),
    _b("Tory Burch", "Luxury", "high"),
    _b("Ray-Ban", "Fashion & Footwear", "high", ("Ray Ban", "RayBan")),
    _b("Oakley", "Fashion & Footwear", "high"),
    _b("Supreme", "Fashion & Footwear", "high"),
    _b("Off-White", "Luxury", "high", ("Off White",)),
    _b("Balenciaga", "Luxury", "high"),
    _b("Saint Laurent", "Luxury", "high", ("YSL", "Yves Saint Laurent")),
    _b("Cartier", "Luxury", "high"),
    _b("Rolex", "Luxury", "high"),
    _b("Vans", "Fashion & Footwear", "medium"),
    _b("Converse", "Fashion & Footwear", "medium"),
    _b("Crocs", "Fashion & Footwear", "high"),
    _b("Skechers", "Fashion & Footwear", "medium"),
    _b("UGG", "Fashion & Footwear", "high", ("Ugg Boots",)),
    _b("Timberland", "Fashion & Footwear", "medium"),
    _b("Carhartt", "Fashion & Footwear", "medium"),
    _b("Dickies", "Fashion & Footwear", "medium"),
    # --- Electronics -------------------------------------------------------
    _b("Apple", "Electronics", "high", ("AirPods", "iPad", "MacBook", "Apple Watch")),
    _b("iPhone", "Electronics", "high"),
    _b("Samsung", "Electronics", "high", ("Galaxy Buds",)),
    _b("Sony", "Electronics", "high"),
    _b("Bose", "Electronics", "high"),
    _b("JBL", "Electronics", "medium"),
    _b("Beats", "Electronics", "high", ("Beats by Dre",)),
    _b("Dyson", "Electronics", "high"),
    _b("LG", "Electronics", "medium"),
    _b("Panasonic", "Electronics", "medium"),
    _b("Philips", "Electronics", "medium"),
    _b("HP", "Electronics", "medium", ("Hewlett Packard",)),
    _b("Dell", "Electronics", "medium"),
    _b("Lenovo", "Electronics", "medium"),
    _b("Microsoft", "Electronics", "high", ("Surface Pro",)),
    _b("Xbox", "Electronics", "high"),
    _b("PlayStation", "Electronics", "high", ("PS5", "PS4", "DualSense")),
    _b("Nintendo", "Electronics", "high", ("Nintendo Switch", "Joy-Con")),
    _b("GoPro", "Electronics", "high"),
    _b("DJI", "Electronics", "high"),
    _b("Canon", "Electronics", "medium"),
    _b("Nikon", "Electronics", "medium"),
    _b("Fitbit", "Electronics", "medium"),
    _b("Garmin", "Electronics", "medium"),
    _b("Logitech", "Electronics", "medium"),
    # --- Toys, characters and entertainment --------------------------------
    _b("Disney", "Toys & Entertainment", "high"),
    _b("LEGO", "Toys & Entertainment", "high"),
    _b("Pokémon", "Toys & Entertainment", "high", ("Pokemon", "Pokeball")),
    _b("Marvel", "Toys & Entertainment", "high"),
    _b("Star Wars", "Toys & Entertainment", "high"),
    _b("Barbie", "Toys & Entertainment", "high"),
    _b("Hot Wheels", "Toys & Entertainment", "medium"),
    _b("Fisher-Price", "Toys & Entertainment", "medium", ("Fisher Price",)),
    _b("Hasbro", "Toys & Entertainment", "medium"),
    _b("Mattel", "Toys & Entertainment", "medium"),
    _b("Sanrio", "Toys & Entertainment", "high", ("Hello Kitty",)),
    _b("Pixar", "Toys & Entertainment", "high"),
    _b("Warner Bros", "Toys & Entertainment", "medium"),
    _b("Harry Potter", "Toys & Entertainment", "high", ("Hogwarts",)),
    _b("Minecraft", "Toys & Entertainment", "high"),
    _b("Fortnite", "Toys & Entertainment", "high"),
    _b("Roblox", "Toys & Entertainment", "high"),
    _b("Paw Patrol", "Toys & Entertainment", "medium"),
    _b("Peppa Pig", "Toys & Entertainment", "medium"),
    _b("Bluey", "Toys & Entertainment", "medium"),
    # --- Beauty and personal care ------------------------------------------
    _b("Estée Lauder", "Beauty", "high", ("Estee Lauder",)),
    _b("L'Oréal", "Beauty", "high", ("LOreal", "L'Oreal", "Loreal")),
    _b("Maybelline", "Beauty", "medium"),
    _b("Revlon", "Beauty", "medium"),
    _b("Clinique", "Beauty", "high"),
    _b("Lancôme", "Beauty", "high", ("Lancome",)),
    _b("The Ordinary", "Beauty", "medium"),
    _b("CeraVe", "Beauty", "medium"),
    _b("Neutrogena", "Beauty", "medium"),
    _b("Oral-B", "Beauty", "medium", ("Oral B",)),
    _b("Gillette", "Beauty", "medium"),
    _b("Braun", "Beauty", "medium"),
    _b("Kylie Cosmetics", "Beauty", "high"),
    _b("Fenty Beauty", "Beauty", "high"),
    _b("Charlotte Tilbury", "Beauty", "high"),
    # --- Sports and outdoors ------------------------------------------------
    _b("The North Face", "Sports & Outdoors", "high", ("North Face", "TNF")),
    _b("Patagonia", "Sports & Outdoors", "high"),
    _b("Columbia", "Sports & Outdoors", "medium", ("Columbia Sportswear",)),
    _b("Under Armour", "Sports & Outdoors", "high"),
    _b("Lululemon", "Sports & Outdoors", "high"),
    _b("YETI", "Sports & Outdoors", "high"),
    _b("Hydro Flask", "Sports & Outdoors", "medium", ("HydroFlask",)),
    _b("Stanley", "Sports & Outdoors", "medium", ("Stanley Cup", "Stanley Quencher")),
    _b("Peloton", "Sports & Outdoors", "high"),
    _b("Wilson", "Sports & Outdoors", "medium"),
    _b("Spalding", "Sports & Outdoors", "medium"),
    _b("Callaway", "Sports & Outdoors", "medium"),
    _b("Titleist", "Sports & Outdoors", "medium"),
    _b("TaylorMade", "Sports & Outdoors", "medium", ("Taylor Made",)),
    _b("Trek", "Sports & Outdoors", "medium"),
    _b("Specialized", "Sports & Outdoors", "medium"),
    _b("Shimano", "Sports & Outdoors", "medium"),
    # --- Home, kitchen and tools -------------------------------------------
    _b("IKEA", "Home & Kitchen", "high"),
    _b("KitchenAid", "Home & Kitchen", "high", ("Kitchen Aid",)),
    _b("Ninja", "Home & Kitchen", "medium"),
    _b("Instant Pot", "Home & Kitchen", "medium"),
    _b("Keurig", "Home & Kitchen", "medium"),
    _b("Nespresso", "Home & Kitchen", "high"),
    _b("Vitamix", "Home & Kitchen", "medium"),
    _b("Cuisinart", "Home & Kitchen", "medium"),
    _b("Weber", "Home & Kitchen", "medium"),
    _b("Traeger", "Home & Kitchen", "medium"),
    _b("Milwaukee", "Tools", "high", ("Milwaukee Tool",)),
    _b("DeWalt", "Tools", "high", ("De Walt",)),
    _b("Makita", "Tools", "medium"),
    _b("Bosch", "Tools", "medium"),
    _b("Snap-on", "Tools", "high", ("Snap On",)),
    # --- Automotive ----------------------------------------------------------
    _b("John Deere", "Automotive", "high"),
    _b("Caterpillar", "Automotive", "medium"),
    _b("Harley-Davidson", "Automotive", "high", ("Harley Davidson",)),
    _b("Ford", "Automotive", "medium"),
    _b("Toyota", "Automotive", "medium"),
    _b("BMW", "Automotive", "high"),
    _b("Mercedes-Benz", "Automotive", "high", ("Mercedes Benz", "Mercedes")),
    _b("Audi", "Automotive", "high"),
    _b("Tesla", "Automotive", "high"),
    _b("Jeep", "Automotive", "medium"),
    # --- Food and drink ------------------------------------------------------
    _b("Starbucks", "Food & Drink", "high"),
    _b("Coca-Cola", "Food & Drink", "high", ("Coca Cola",)),
    _b("Pepsi", "Food & Drink", "medium"),
    _b("Red Bull", "Food & Drink", "high"),
    _b("Monster Energy", "Food & Drink", "medium"),
)

STARTER_LIST_NOTICE = (
    "Starter list only: this built-in brand list is a small self-check aid, "
    "not eBay's VeRO database, not complete, and not legal advice. "
    "If a product is not genuine or you are not authorised to sell it under "
    "that brand, do not list it."
)


def brand_count() -> int:
    return len(BRANDS)


def categories() -> list[str]:
    return sorted({b.category for b in BRANDS})


def search_brands(query: str = "", category: str = "") -> list[Brand]:
    """Return brands matching a free-text query and/or category (case-insensitive)."""
    q = query.strip().lower()
    c = category.strip().lower()
    out = []
    for brand in BRANDS:
        if c and brand.category.lower() != c:
            continue
        if q and q not in brand.name.lower() and not any(
            q in alias.lower() for alias in brand.aliases
        ):
            continue
        out.append(brand)
    return out
