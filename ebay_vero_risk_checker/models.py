"""Data models for listings, findings and scan results."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Listing:
    """One eBay listing draft, as a dropshipper would paste/import it."""

    title: str
    description: str = ""
    brand: str = ""          # eBay "Brand" item specific
    category: str = ""
    source: str = ""         # supplier / source note (never published)
    sku: str = ""
    price: str = ""          # kept as text so money is never re-rounded

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Listing":
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: str(v) for k, v in data.items() if k in known})


@dataclass
class Finding:
    """One risk signal found in a listing, with exact fix advice."""

    code: str
    severity: str            # critical | high | medium | low | info
    points: int
    message: str
    advice: str
    field: str = ""          # title | description | brand | source | listing
    evidence: str = ""       # the exact text that triggered the finding

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ScanResult:
    listing: Listing
    score: int               # 0-100
    grade: str               # Safe | Caution | High risk | Do not list
    findings: list[Finding] = field(default_factory=list)
    brands_detected: list[str] = field(default_factory=list)
    scanned_at: str = ""

    @property
    def is_high_risk(self) -> bool:
        return self.score >= 40

    def to_dict(self) -> dict:
        return {
            "listing": self.listing.to_dict(),
            "score": self.score,
            "grade": self.grade,
            "brands_detected": list(self.brands_detected),
            "findings": [f.to_dict() for f in self.findings],
            "scanned_at": self.scanned_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ScanResult":
        return cls(
            listing=Listing.from_dict(data.get("listing", {})),
            score=int(data.get("score", 0)),
            grade=str(data.get("grade", "Safe")),
            findings=[Finding(**f) for f in data.get("findings", [])],
            brands_detected=list(data.get("brands_detected", [])),
            scanned_at=str(data.get("scanned_at", "")),
        )
