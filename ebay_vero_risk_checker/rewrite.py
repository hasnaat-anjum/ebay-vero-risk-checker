"""Truthful rewrite suggestions.

Suggestions only ever help describe a *generic or genuinely compatible*
product honestly. If a listing signals counterfeit/replica goods, the only
suggestion is "do not list" -- this module never helps disguise a fake.
"""

from __future__ import annotations

import re

from .models import Listing, ScanResult
from .scanner import CLAIM_WORDS, detect_brands, normalise

CRITICAL_CODES = {
    "claim_word_replica", "claim_word_counterfeit", "claim_word_knockoff",
    "claim_word_knock_off", "claim_word_dupe", "claim_word_inspired_by",
    "claim_word_fake", "claim_word_11", "claim_word_aaa_quality",
    "custom_blocklist",
}


def has_critical_signal(result: ScanResult) -> bool:
    return any(f.code in CRITICAL_CODES for f in result.findings)


def clean_title(title: str, keep_compatibility: bool = True) -> str:
    """Remove brand claims and risky claim words from a title.

    Brand names inside a true compatibility phrase ("compatible with X")
    are kept when ``keep_compatibility`` is true; every other brand mention
    and every risky claim phrase is removed. The result is a starting point
    the seller must finish with an honest generic descriptor.
    """
    cleaned = title
    for brand in detect_brands(title):
        for name in brand.all_names():
            # Protect "compatible with <brand>" / "for <brand>" phrases.
            protected = []

            def _protect(match: re.Match) -> str:
                protected.append(match.group(0))
                return f"\x00{len(protected) - 1}\x00"

            if keep_compatibility:
                compat = re.compile(
                    r"(compatible with|works with|fits|replacement for|"
                    r"designed for|case for|cover for|for)\s+"
                    + re.escape(name) + r"(?![A-Za-z0-9])",
                    re.IGNORECASE,
                )
                cleaned = compat.sub(_protect, cleaned)
            pattern = re.compile(
                r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])",
                re.IGNORECASE,
            )
            cleaned = pattern.sub("", cleaned)
            for i, text in enumerate(protected):
                cleaned = cleaned.replace(f"\x00{i}\x00", text)
    for phrase, _severity, _points, _advice in CLAIM_WORDS:
        pattern = re.compile(
            r"(?<![A-Za-z0-9])" + re.escape(phrase) + r"(?![A-Za-z0-9])",
            re.IGNORECASE,
        )
        cleaned = pattern.sub("", cleaned)
    cleaned = re.sub(r"\s*[-|/]\s*(?=[-|/]|$)", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -|/")
    return cleaned


def rewrite_suggestions(listing: Listing, result: ScanResult) -> list[str]:
    """Plain-English fix list for one scanned listing."""
    if has_critical_signal(result):
        return [
            "DO NOT LIST: this listing signals replica/counterfeit-style "
            "goods or a term on your own blocklist. No rewrite makes that "
            "acceptable -- remove the product from your store plan.",
        ]
    suggestions: list[str] = []
    if result.grade == "Safe":
        suggestions.append(
            "No VeRO signals found by the starter checks. Still confirm the "
            "product, photos and packaging carry no brand you are not "
            "authorised to sell before publishing."
        )
        return suggestions

    cleaned = clean_title(listing.title)
    if cleaned and normalise(cleaned) != normalise(listing.title):
        suggestions.append(
            f"Generic title starting point: \"{cleaned}\" -- finish it with "
            f"the product's own generic descriptor (material, size, use), "
            f"not another brand's name."
        )
    codes = {f.code for f in result.findings}
    if "compatibility_mention" in codes:
        suggestions.append(
            "Keep any 'compatible with' wording only if it is factually "
            "true, in plain text, with a line such as 'Generic replacement "
            "part -- not made by the original manufacturer.'"
        )
    if "brand_field_declares_brand" in codes or "brand_field_mismatch" in codes \
            or "brand_field_missing" in codes:
        suggestions.append(
            "Set the Brand item specific to 'Unbranded' for a generic "
            "product, or to the real brand only for genuine stock with "
            "invoices on file."
        )
    if "retail_source" in codes:
        suggestions.append(
            "Move sourcing to a wholesale supplier under your own agreement "
            "and write original copy; do not fulfil eBay orders from a "
            "retailer/marketplace."
        )
    if any(code.startswith("claim_word_") for code in codes):
        suggestions.append(
            "Delete authenticity claim words (authentic/genuine/original/"
            "OEM/official) unless you can prove them with invoices."
        )
    suggestions.append(
        "Re-scan after editing; aim for Safe (0-9) before publishing. If "
        "the item itself carries a protected brand and is not genuine/"
        "authorised, do not list it at all."
    )
    return suggestions
