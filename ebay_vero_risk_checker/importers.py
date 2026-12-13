"""CSV batch import with forgiving header aliases and de-duplication."""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field

from .models import Listing

# Normalised header -> Listing field. Headers are normalised by lowercasing
# and removing every non-alphanumeric character, so "Item Title",
# "item_title" and "ITEMTITLE" all land on the same alias.
HEADER_ALIASES: dict[str, str] = {
    "title": "title", "itemtitle": "title", "listingtitle": "title",
    "producttitle": "title", "name": "title", "productname": "title",
    "description": "description", "desc": "description",
    "itemdescription": "description", "productdescription": "description",
    "brand": "brand", "brandname": "brand", "manufacturer": "brand",
    "category": "category", "cat": "category", "ebaycategory": "category",
    "source": "source", "supplier": "source", "sourcenote": "source",
    "suppliername": "source", "sourcedfrom": "source",
    "sku": "sku", "customlabel": "sku", "itemsku": "sku", "seller sku": "sku",
    "price": "price", "listingprice": "price", "saleprice": "price",
    "startprice": "price",
}


def normalise_header(header: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (header or "").lower())


@dataclass
class ImportResult:
    listings: list[Listing] = field(default_factory=list)
    skipped: int = 0        # rows with no usable title
    duplicates: int = 0     # rows dropped by SKU/title de-duplication
    errors: list[str] = field(default_factory=list)


def parse_csv_text(text: str) -> ImportResult:
    """Parse CSV text into listings. Bad rows are skipped and counted."""
    result = ImportResult()
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        result.errors.append("CSV has no header row.")
        return result
    field_map: dict[str, str] = {}
    for header in reader.fieldnames:
        target = HEADER_ALIASES.get(normalise_header(header))
        if target and target not in field_map.values():
            field_map[header] = target
    if "title" not in field_map.values():
        result.errors.append(
            "CSV needs a title column (title / item title / product name). "
            f"Found headers: {', '.join(reader.fieldnames)}"
        )
        return result

    seen_keys: set[str] = set()
    for line_no, row in enumerate(reader, start=2):
        values = {target: (row.get(header) or "").strip()
                  for header, target in field_map.items()}
        title = values.get("title", "")
        if not title:
            result.skipped += 1
            result.errors.append(f"Line {line_no}: skipped (empty title).")
            continue
        dedup_key = ("sku:" + values["sku"].lower()) if values.get("sku") \
            else ("title:" + re.sub(r"\s+", " ", title.lower()))
        if dedup_key in seen_keys:
            result.duplicates += 1
            continue
        seen_keys.add(dedup_key)
        result.listings.append(Listing(
            title=title,
            description=values.get("description", ""),
            brand=values.get("brand", ""),
            category=values.get("category", ""),
            source=values.get("source", ""),
            sku=values.get("sku", ""),
            price=values.get("price", ""),
        ))
    return result


def import_csv_file(path: str) -> ImportResult:
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        return parse_csv_text(handle.read())
