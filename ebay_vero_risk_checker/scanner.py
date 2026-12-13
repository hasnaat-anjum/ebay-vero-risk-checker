"""The scanner: finds VeRO / dropshipping-policy risk signals in a listing.

Design notes
------------
* Matching is word-boundary, alias-aware and accent-insensitive, so
  "Levis", "Levi's", "Pokemon" and "Pokémon" all match the same brand.
* A brand mentioned only in compatibility phrasing ("compatible with X",
  "case for X", "fits X") is scored much lower than a listing that claims
  to *be* the brand -- but it is still flagged, because compatibility
  wording is only acceptable when it is true and uses no logos.
* This tool never helps disguise counterfeits. Replica/dupe/knockoff
  language is a critical finding whose only advice is: do not list.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone

from .brands import BRANDS, Brand
from .models import Finding, Listing, ScanResult
from .scoring import clamp_score, grade_for_score

# --------------------------------------------------------------------------
# Text normalisation / matching helpers
# --------------------------------------------------------------------------

def normalise(text: str) -> str:
    """Lowercase, strip accents and apostrophes for matching.

    "Levi's" -> "levis", "Pokémon" -> "pokemon", "Hermès" -> "hermes".
    """
    decomposed = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return stripped.lower().replace("’", "'").replace("'", "")


def _alias_pattern(alias: str) -> re.Pattern:
    """Word-boundary regex for one brand name/alias on normalised text."""
    norm = normalise(alias).strip()
    # Spaces and hyphens are interchangeable: "ray-ban" == "ray ban".
    parts = [re.escape(p) for p in re.split(r"[\s\-]+", norm) if p]
    body = r"[\s\-]+".join(parts)
    return re.compile(r"(?<![a-z0-9])" + body + r"(?![a-z0-9])")


# Pre-compiled patterns: brand -> [(alias, pattern), ...]
_BRAND_PATTERNS: list[tuple[Brand, list[tuple[str, re.Pattern]]]] = [
    (brand, [(alias, _alias_pattern(alias)) for alias in brand.all_names()])
    for brand in BRANDS
]

# Phrases that turn a brand mention into a compatibility statement when
# they appear immediately before the brand name.
COMPATIBILITY_PREFIXES = (
    "compatible with", "compatibility with", "works with", "work with",
    "fits", "fit for", "replacement for", "designed for", "made for",
    "case for", "cover for", "charger for", "cable for", "strap for",
    "band for", "mount for", "holder for", "for",
)

# Risky claim words: (phrase, severity, points, advice)
CLAIM_WORDS: tuple[tuple[str, str, int, str], ...] = (
    ("replica", "critical", 40,
     "Replica goods infringe trademarks. Do not list this product."),
    ("counterfeit", "critical", 40,
     "Counterfeit goods are illegal to sell. Do not list this product."),
    ("knockoff", "critical", 40,
     "Knockoff goods infringe trademarks. Do not list this product."),
    ("knock off", "critical", 40,
     "Knockoff goods infringe trademarks. Do not list this product."),
    ("dupe", "critical", 40,
     "'Dupe' marketing trades on another brand's reputation. Do not list "
     "it as a copy of a protected brand."),
    ("inspired by", "critical", 40,
     "'Inspired by <brand>' still uses the brand to sell the item and is a "
     "classic VeRO takedown trigger. Do not list it this way."),
    ("fake", "critical", 40,
     "Anything described as fake must not be listed."),
    ("1:1", "critical", 40,
     "'1:1' copy language signals a counterfeit. Do not list this product."),
    ("aaa quality", "critical", 40,
     "'AAA quality' is counterfeit-market language. Do not list this product."),
    ("authentic", "high", 15,
     "Only claim 'authentic' for genuine stock you can prove with invoices "
     "from an authorised supplier. Otherwise remove the word -- and if the "
     "item is not genuine, do not list it."),
    ("genuine", "high", 15,
     "Only claim 'genuine' for stock you can prove with invoices. Otherwise "
     "remove the word -- and if the item is not genuine, do not list it."),
    ("original", "high", 15,
     "'Original' implies genuine branded stock. Remove it unless the item "
     "really is the genuine branded product with proof of purchase."),
    ("oem", "high", 15,
     "'OEM' implies the original manufacturer made it. Remove it unless "
     "that is verifiably true."),
    ("official", "high", 15,
     "'Official' implies authorisation by the brand. Remove it unless you "
     "are an authorised seller."),
    ("licensed", "medium", 10,
     "Only claim a licence you actually hold; remove the word otherwise."),
    ("wholesale lot", "medium", 8,
     "Bulk 'wholesale lot' branding copy is a common copied-supplier signal; "
     "rewrite the listing in your own words for the exact item sold."),
    ("brand new with tags", "low", 4,
     "Tags/NWT claims on branded goods attract rights-owner checks; keep "
     "only if true and provable."),
    ("nwt", "low", 4,
     "NWT claims on branded goods attract rights-owner checks; keep only "
     "if true and provable."),
)

# Retail / marketplace sources that signal retail arbitrage dropshipping,
# which eBay's dropshipping policy prohibits (you must buy from a wholesale
# supplier, not another retailer/marketplace).
RETAIL_SOURCES: tuple[str, ...] = (
    "amazon", "walmart", "aliexpress", "ali express", "temu", "target",
    "costco", "best buy", "bestbuy", "ebay", "etsy", "shein", "dhgate",
    "wish.com", "alibaba retail",
)

GENERIC_BRAND_VALUES = {"", "unbranded", "generic", "does not apply", "n/a", "na", "none"}


def _mentions(text_norm: str, brand: Brand, patterns) -> list[tuple[int, str]]:
    """All (start, alias) mentions of a brand in normalised text."""
    found: list[tuple[int, str]] = []
    for alias, pattern in patterns:
        for match in pattern.finditer(text_norm):
            found.append((match.start(), alias))
    return sorted(found)


def _is_compatibility_context(text_norm: str, start: int) -> bool:
    """True if the mention at ``start`` is phrased as compatibility."""
    window = text_norm[max(0, start - 40):start].rstrip()
    for prefix in COMPATIBILITY_PREFIXES:
        if window.endswith(prefix):
            # The prefix itself must start at a word boundary.
            before = window[: -len(prefix)]
            if not before or not before[-1].isalnum():
                return True
    return False


def detect_brands(text: str) -> list[Brand]:
    """Brands (from the starter list) mentioned anywhere in ``text``."""
    norm = normalise(text)
    return [brand for brand, pats in _BRAND_PATTERNS if _mentions(norm, brand, pats)]


# --------------------------------------------------------------------------
# Main scan
# --------------------------------------------------------------------------

def scan_listing(
    listing: Listing,
    blocklist: tuple[str, ...] | list[str] = (),
    allowlist: tuple[str, ...] | list[str] = (),
) -> ScanResult:
    """Scan one listing and return score, grade and findings with fixes.

    ``blocklist``: extra brand/keyword names the user always wants flagged.
    ``allowlist``: brands the user is authorised to sell; their brand
    findings are downgraded to an informational note (claim-word and
    source findings still apply).
    """
    findings: list[Finding] = []
    title_norm = normalise(listing.title)
    desc_norm = normalise(listing.description)
    brand_field_norm = normalise(listing.brand).strip()
    allow_norm = {normalise(a).strip() for a in allowlist}
    detected: list[str] = []
    title_claim_brands: list[Brand] = []

    def is_allowed(brand: Brand) -> bool:
        return any(normalise(name).strip() in allow_norm for name in brand.all_names())

    for brand, patterns in _BRAND_PATTERNS:
        title_hits = _mentions(title_norm, brand, patterns)
        desc_hits = _mentions(desc_norm, brand, patterns)
        brand_field_hit = bool(brand_field_norm) and any(
            pattern.search(brand_field_norm) for _, pattern in patterns
        )
        if not (title_hits or desc_hits or brand_field_hit):
            continue
        detected.append(brand.name)

        if is_allowed(brand):
            findings.append(Finding(
                code="allowlisted_brand", severity="info", points=0,
                message=f"{brand.name} is on your allowlist (authorised brand).",
                advice="Keep supplier invoices/authorisation on file in case "
                       "eBay or the rights owner asks for proof.",
                field="listing", evidence=brand.name,
            ))
            continue

        title_claims = [h for h in title_hits
                        if not _is_compatibility_context(title_norm, h[0])]
        title_compat = [h for h in title_hits
                        if _is_compatibility_context(title_norm, h[0])]
        desc_claims = [h for h in desc_hits
                       if not _is_compatibility_context(desc_norm, h[0])]
        desc_compat = [h for h in desc_hits
                       if _is_compatibility_context(desc_norm, h[0])]

        if title_claims:
            title_claim_brands.append(brand)
            points = 35 if brand.risk == "high" else 22
            findings.append(Finding(
                code="brand_claim_title",
                severity="high" if brand.risk == "high" else "medium",
                points=points,
                message=f"Title presents the item as {brand.name} "
                        f"({brand.category}, {brand.risk}-risk rights owner).",
                advice=f"Only list under {brand.name} if the item is genuine "
                       f"and you hold invoices from an authorised supplier. "
                       f"If it is a generic product, remove {brand.name} from "
                       f"the title and describe the product itself; use "
                       f"'compatible with {brand.name}' only if that is true.",
                field="title", evidence=title_claims[0][1],
            ))
        if desc_claims and not title_claims:
            points = 18 if brand.risk == "high" else 12
            findings.append(Finding(
                code="brand_mention_description",
                severity="medium", points=points,
                message=f"Description mentions {brand.name} outside a "
                        f"compatibility statement (copied supplier copy is a "
                        f"common cause).",
                advice=f"Remove {brand.name} from the description unless the "
                       f"item is genuine/authorised, or rephrase as a true "
                       f"compatibility statement with no logos.",
                field="description", evidence=desc_claims[0][1],
            ))
        if (title_compat or desc_compat) and not title_claims and not desc_claims:
            findings.append(Finding(
                code="compatibility_mention", severity="low", points=12,
                message=f"{brand.name} is mentioned only as compatibility "
                        f"('compatible with / for / fits').",
                advice="Compatibility wording is lower risk, but keep it only "
                       "if it is factually true, use the brand name in plain "
                       "text only (no logos/packaging photos), and make clear "
                       "your product is not made by that brand.",
                field="title" if title_compat else "description",
                evidence=(title_compat or desc_compat)[0][1],
            ))
        if brand_field_hit:
            findings.append(Finding(
                code="brand_field_declares_brand", severity="medium", points=15,
                message=f"Brand item specific declares {brand.name}.",
                advice=f"Set Brand to {brand.name} only for genuine stock with "
                       f"invoices. For a generic product set Brand to "
                       f"'Unbranded' and remove the brand from title/photos.",
                field="brand", evidence=listing.brand,
            ))

    # Brand-field mismatch: title claims a brand, Brand specific says otherwise.
    if title_claim_brands and brand_field_norm in GENERIC_BRAND_VALUES:
        names = ", ".join(b.name for b in title_claim_brands)
        if brand_field_norm == "does not apply":
            findings.append(Finding(
                code="brand_field_mismatch", severity="medium", points=12,
                message=f"Title claims {names} but Brand is 'Does not apply' "
                        f"-- a mismatch rights owners and eBay flag.",
                advice="Make the title and Brand specific agree: either it is "
                       "genuine branded stock (declare it, keep invoices) or "
                       "it is generic (remove the brand from the title).",
                field="brand", evidence=listing.brand,
            ))
        elif brand_field_norm == "":
            findings.append(Finding(
                code="brand_field_missing", severity="medium", points=10,
                message=f"Title claims {names} but the Brand item specific "
                        f"is empty.",
                advice="Fill in Brand honestly: the real brand for genuine "
                       "stock, or 'Unbranded' after removing brand claims "
                       "from the title.",
                field="brand", evidence="",
            ))

    # Keyword stuffing: several different brands claimed in one title.
    if len(title_claim_brands) >= 3:
        findings.append(Finding(
            code="multiple_brands_title", severity="medium", points=10,
            message=f"Title claims {len(title_claim_brands)} different brands "
                    f"({', '.join(b.name for b in title_claim_brands)}) -- "
                    f"keyword stuffing that attracts VeRO reports.",
            advice="One listing, one product: remove every brand you are not "
                   "genuinely selling.",
            field="title", evidence=listing.title,
        ))

    # Risky claim words (title + description).
    combined = f"{title_norm} {desc_norm}"
    for phrase, severity, points, advice in CLAIM_WORDS:
        pattern = _alias_pattern(phrase)
        if pattern.search(combined):
            field_name = "title" if pattern.search(title_norm) else "description"
            findings.append(Finding(
                code="claim_word_" + phrase.replace(" ", "_").replace(":", ""),
                severity=severity, points=points,
                message=f"Risky claim wording found: '{phrase}'.",
                advice=advice, field=field_name, evidence=phrase,
            ))

    # Retail-source dropshipping signal.
    source_norm = normalise(listing.source)
    for retailer in RETAIL_SOURCES:
        if _alias_pattern(retailer).search(source_norm):
            findings.append(Finding(
                code="retail_source", severity="high", points=20,
                message=f"Source note names retailer/marketplace "
                        f"'{retailer.title()}' -- buying from another retailer "
                        f"to fulfil eBay orders breaks eBay's dropshipping "
                        f"policy, and copied retail copy often carries brand "
                        f"claims with it.",
                advice="Source from a wholesale supplier under your own "
                       "agreement, keep invoices, and write your own listing "
                       "copy instead of copying the retailer's.",
                field="source", evidence=retailer,
            ))
            break

    # Custom blocklist.
    for term in blocklist:
        term_norm = normalise(term).strip()
        if not term_norm:
            continue
        if _alias_pattern(term).search(f"{title_norm} {desc_norm} {brand_field_norm}"):
            findings.append(Finding(
                code="custom_blocklist", severity="critical", points=40,
                message=f"Matches your custom blocklist term '{term}'.",
                advice="You flagged this term yourself: do not list until you "
                       "have reviewed it.",
                field="listing", evidence=term,
            ))
            if term not in detected:
                detected.append(term)

    # Title length (eBay titles are capped at 140 characters).
    if len(listing.title) > 140:
        findings.append(Finding(
            code="title_too_long", severity="low", points=5,
            message=f"Title is {len(listing.title)} characters; eBay caps "
                    f"titles at 140, so it will be cut off.",
            advice="Shorten the title to 140 characters or fewer, keeping "
                   "the most important generic keywords first.",
            field="title", evidence=listing.title[:60],
        ))

    score = clamp_score(sum(f.points for f in findings))
    findings.sort(key=lambda f: -f.points)
    return ScanResult(
        listing=listing,
        score=score,
        grade=grade_for_score(score),
        findings=findings,
        brands_detected=sorted(set(detected)),
        scanned_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )


def scan_many(listings, blocklist=(), allowlist=()) -> list[ScanResult]:
    """Scan a batch and return results ranked riskiest first."""
    results = [scan_listing(item, blocklist, allowlist) for item in listings]
    return sorted(results, key=lambda r: (-r.score, r.listing.title.lower()))
