# eBay VeRO Risk Checker

Audit your eBay listing drafts for **VeRO (Verified Rights Owner) trademark
takedown risk** and dropshipping-policy signals *before* you publish — the
full listing (title, description, Brand item specific, category and your
supplier/source note), not just the title.

> **Demand / gap:** dropshippers lose listings — and sometimes whole
> accounts — to VeRO takedowns when copied supplier copy references
> protected brands. Free checkers usually scan titles only, while the
> thorough checks are bundled inside paid dropshipping SaaS (AutoDS,
> Yaballe-style suites). This is a free, offline, no-API-key CLI that audits
> the complete listing draft and tells you exactly what to fix.

## Who it helps

- eBay dropshippers importing supplier copy that may carry brand names
- New sellers who do not yet know which words trigger VeRO reports
  (`replica`, `inspired by`, `dupe`, `authentic`, `OEM`, …)
- Sellers batch-checking a spreadsheet of listing drafts before upload
- Anyone who wants a pre-publish gate in a script (exit code `3` when a
  listing is High risk or worse)

## How it works

Every listing gets a **risk score 0–100** and a grade:

| Score | Grade | Meaning |
| ---: | --- | --- |
| 0–9 | Safe | No meaningful VeRO signals found by the starter checks |
| 10–39 | Caution | Fix the findings, then re-scan before listing |
| 40–69 | High risk | Likely takedown territory — do not list as-is |
| 70–100 | Do not list | Counterfeit/unauthorised signals — do not list |

Checks include:

- **145 well-known brands** (starter list) with category, risk level and
  aliases/misspellings — `Levis` → Levi's, `Pokemon` → Pokémon,
  `HydroFlask` → Hydro Flask. Matching is word-boundary, alias-aware and
  accent-insensitive.
- **Brand claim vs compatibility:** "Nike Running Shoes" scores far higher
  than "Case Compatible with iPhone 15". Compatibility wording is flagged
  at low severity with guidance to keep it only when it is true, in plain
  text, with no logos.
- **Risky claim words** with severities: `replica`, `counterfeit`,
  `knockoff`, `dupe`, `inspired by`, `fake`, `1:1`, `AAA quality`
  (critical); `authentic`, `genuine`, `original`, `OEM`, `official`
  (high); `licensed`, `wholesale lot` (medium); `NWT` (low).
- **Brand item specific checks:** declaring a protected brand, an empty
  Brand field under a branded title, and the classic
  "title says Gucci, Brand says *Does not apply*" mismatch.
- **Retail-source signal:** a source note naming Amazon, Walmart,
  AliExpress, Temu, etc. flags eBay's dropshipping policy (fulfil from a
  wholesale supplier, not another retailer/marketplace).
- **Keyword stuffing** (3+ brands claimed in one title) and titles over
  eBay's 140-character cap.
- Every finding carries **exact fix advice**, plus truthful rewrite
  suggestions for generic/compatible products. For replica/counterfeit
  signals the only suggestion is **do not list** — this tool never helps
  disguise counterfeits.

## Quick start

No dependencies — Python 3.10+ standard library only, no API key, works
offline.

```bash
git clone https://github.com/hasnaat-anjum/ebay-vero-risk-checker.git
cd ebay-vero-risk-checker

# 1. See it work on built-in demo listings
python3 -m ebay_vero_risk_checker demo

# 2. Scan one listing draft
python3 -m ebay_vero_risk_checker scan \
  --title "Nike Air Running Shoes Authentic Original" \
  --brand "Nike" --source "AliExpress seller"

# 3. Quick title-only check
python3 -m ebay_vero_risk_checker check-title "Case Compatible with iPhone 15"

# 4. Batch-scan a CSV of drafts (riskiest first)
python3 -m ebay_vero_risk_checker import examples/sample-listings.csv \
  --format markdown --output report.md
```

Demo output summary (6 built-in listings, riskiest first):

```
6 listing(s): 1 Safe, 2 Caution, 1 High risk, 2 Do not list | average score 45.2, max 100
[STOP] 100/100 Do not list -- Designer Handbag Inspired by Gucci Replica Style
[STOP] 100/100 Do not list -- Nike Air Running Shoes Authentic Original
[!!]    47/100 High risk   -- Hydro Flask Style Insulated Bottle Genuine Quality
[!]     12/100 Caution     -- Clear Silicone Phone Case Compatible with iPhone 15 Shockproof
[!]     12/100 Caution     -- Wireless Earbuds Bluetooth 5.3 Works with Apple Phones
[OK]     0/100 Safe        -- Stainless Steel Water Bottle 32 oz Insulated Leak Proof
```

## Commands

| Command | What it does |
| --- | --- |
| `scan --title ... [--description --brand --category --source --sku --price]` | Scan one listing; saves to history unless `--no-save` |
| `check-title "TITLE"` | Quick title-only check |
| `import FILE.csv` | Batch scan; header aliases (`Item Title`, `Supplier`, `Custom Label`, …), bad rows skipped + counted, duplicates removed by SKU/title |
| `report [--limit N]` | Report over saved scan history |
| `history [--limit N]` | List recent saved scans |
| `stats` | Grade counts, average/max score, list sizes |
| `brands [--search TEXT] [--category NAME]` | Browse/search the starter brand list |
| `blocklist add\|remove\|list TERM` | Your own always-flag terms (persisted) |
| `allowlist add\|remove\|list TERM` | Brands you are authorised to sell (persisted) |
| `demo` | Scan the built-in demo listings |

`scan`, `check-title`, `import`, `report` and `demo` accept
`--format terminal|markdown|html|json|csv` and `--output FILE`. The HTML
report is self-contained (inline CSS, no external assets). Use
`--store FILE` to choose the JSON store (default
`~/.ebay-vero-risk-checker/store.json`); writes are atomic and keep a
`.bak` of the previous save.

### Exit codes

| Code | Meaning |
| ---: | --- |
| 0 | Success; nothing scored High risk or worse |
| 1 | Usage / file error |
| 3 | Success, but at least one listing is High risk / Do not list — block publishing |

## CSV format

Only a title column is required. Recognised columns (aliases in brackets):
`title` (item title, product name), `description` (desc), `brand`
(brand name, manufacturer), `category`, `source` (supplier, source note),
`sku` (custom label), `price` (sale price). See
[`examples/sample-listings.csv`](examples/sample-listings.csv) and the
generated [`examples/sample-report.md`](examples/sample-report.md)
(8 listings: 2 Safe, 2 Caution, 1 High risk, 3 Do not list).

## Project structure

```
ebay_vero_risk_checker/
  brands.py     145-brand starter list (category, risk, aliases)
  models.py     Listing / Finding / ScanResult dataclasses
  scanner.py    brand/claim/source detection and scoring
  scoring.py    score bands, grades, batch summary
  rewrite.py    truthful generic/compatibility rewrite suggestions
  importers.py  CSV import with header aliases + de-duplication
  reports.py    terminal / Markdown / HTML / JSON / CSV reports
  store.py      atomic JSON store (history, blocklist, allowlist)
  demo.py       built-in demo listings
  cli.py        argparse CLI (subcommands above)
tests/          93 unittest tests
examples/       sample CSV + generated Markdown report
```

## Run the tests

```bash
python3 -m unittest discover -s tests -v
# Ran 93 tests ... OK
```

## Disclaimer — read this

The built-in brand list is a **small starter list for self-checks**. It is
**not eBay's VeRO database, not complete, and not legal advice.** eBay's
VeRO programme has thousands of rights owners; a brand missing from this
list, or a "Safe" score, never guarantees a listing is compliant. Photos,
packaging and the product itself can infringe even when the text is clean.

The compliance rule is simple: **if a product is not genuine, or you are
not authorised to sell it under that brand, do not list it.** Rewrite
suggestions in this tool are only for describing genuinely generic or
truthfully compatible products. Keep supplier invoices and authorisations
on file for any branded stock you sell.

## Technologies

Python 3.10+ (standard library only: `argparse`, `csv`, `json`, `re`,
`unicodedata`, `dataclasses`, `unittest`). No API key, no network calls.

## License

MIT — see [LICENSE](LICENSE). Built by
[Hasnaat Anjum](https://github.com/hasnaat-anjum).
