"""Command-line interface.

Exit codes
----------
0  success; no listing scored High risk or worse
1  usage / file error (message printed to stderr)
3  success, but at least one scanned listing is High risk or Do not list
   (so scripts/CI can block publishing automatically)
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .brands import STARTER_LIST_NOTICE, brand_count, categories, search_brands
from .demo import run_demo
from .importers import import_csv_file
from .models import Listing
from .reports import render
from .scanner import scan_listing, scan_many
from .store import Store

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_HIGH_RISK = 3
FORMATS = ("terminal", "markdown", "html", "json", "csv")


def _add_format(parser: argparse.ArgumentParser, default: str = "terminal"):
    parser.add_argument("--format", choices=FORMATS, default=default,
                        help="output format (default: %(default)s)")
    parser.add_argument("--output", metavar="FILE",
                        help="write the report to FILE instead of stdout")


def _emit(text: str, output: str | None) -> None:
    if output:
        with open(output, "w", encoding="utf-8") as handle:
            handle.write(text if text.endswith("\n") else text + "\n")
        print(f"Report written to {output}")
    else:
        print(text)


def _exit_for(results) -> int:
    return EXIT_HIGH_RISK if any(r.is_high_risk for r in results) else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ebay-vero-risk-checker",
        description="Audit eBay listing drafts for VeRO trademark-takedown "
                    "and dropshipping-policy risk before you publish. "
                    + STARTER_LIST_NOTICE,
    )
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    parser.add_argument("--store", metavar="FILE",
                        help="JSON store file for history and custom lists "
                             "(default: ~/.ebay-vero-risk-checker/store.json)")
    sub = parser.add_subparsers(dest="command", metavar="command")

    p = sub.add_parser("scan", help="scan one listing from flags")
    p.add_argument("--title", required=True, help="listing title")
    p.add_argument("--description", default="", help="listing description")
    p.add_argument("--brand", default="", help="Brand item specific")
    p.add_argument("--category", default="", help="eBay category")
    p.add_argument("--source", default="",
                   help="supplier/source note (never published)")
    p.add_argument("--sku", default="", help="your SKU / custom label")
    p.add_argument("--price", default="", help="listing price (kept as text)")
    p.add_argument("--no-save", action="store_true",
                   help="do not save this scan to history")
    _add_format(p)

    p = sub.add_parser("check-title", help="quick check of a title only")
    p.add_argument("title", help="the title text to check")
    _add_format(p)

    p = sub.add_parser("import", help="batch-scan listings from a CSV file")
    p.add_argument("csv_file", help="CSV with a title column "
                                     "(description/brand/category/source/"
                                     "sku/price columns optional)")
    p.add_argument("--no-save", action="store_true",
                   help="do not save these scans to history")
    _add_format(p)

    p = sub.add_parser("report", help="report on scans saved in history")
    p.add_argument("--limit", type=int, default=50,
                   help="most recent N scans to include (default: 50)")
    _add_format(p, default="markdown")

    p = sub.add_parser("history", help="list recent saved scans")
    p.add_argument("--limit", type=int, default=20,
                   help="how many scans to show (default: 20)")

    sub.add_parser("stats", help="summary counts over saved scan history")

    p = sub.add_parser("brands", help="list/search the starter brand list")
    p.add_argument("--search", default="", help="text to search in names/aliases")
    p.add_argument("--category", default="",
                   help="filter by category, e.g. 'Luxury'")

    for name in ("blocklist", "allowlist"):
        p = sub.add_parser(name, help=f"manage your custom {name}")
        actions = p.add_subparsers(dest="action", metavar="action")
        add = actions.add_parser("add", help=f"add a term to the {name}")
        add.add_argument("term", help="brand/keyword to add")
        remove = actions.add_parser("remove", help=f"remove a term from the {name}")
        remove.add_argument("term", help="brand/keyword to remove")
        actions.add_parser("list", help=f"show the {name}")

    p = sub.add_parser("demo", help="scan the built-in demo listings")
    _add_format(p)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return EXIT_ERROR

    store = Store(args.store)

    try:
        if args.command == "scan":
            listing = Listing(title=args.title, description=args.description,
                              brand=args.brand, category=args.category,
                              source=args.source, sku=args.sku,
                              price=args.price)
            result = scan_listing(listing, store.blocklist(), store.allowlist())
            if not args.no_save:
                store.add_results([result])
            _emit(render([result], args.format), args.output)
            return _exit_for([result])

        if args.command == "check-title":
            result = scan_listing(Listing(title=args.title),
                                  store.blocklist(), store.allowlist())
            _emit(render([result], args.format), args.output)
            return _exit_for([result])

        if args.command == "import":
            imported = import_csv_file(args.csv_file)
            for error in imported.errors:
                print(f"warning: {error}", file=sys.stderr)
            if not imported.listings:
                print("error: no usable listings in CSV "
                      f"({imported.skipped} skipped, "
                      f"{imported.duplicates} duplicates).", file=sys.stderr)
                return EXIT_ERROR
            results = scan_many(imported.listings, store.blocklist(),
                                store.allowlist())
            if not args.no_save:
                store.add_results(results)
            print(f"Imported {len(results)} listing(s); "
                  f"{imported.skipped} skipped, "
                  f"{imported.duplicates} duplicate(s) removed.",
                  file=sys.stderr)
            _emit(render(results, args.format), args.output)
            return _exit_for(results)

        if args.command == "report":
            results = store.history(limit=args.limit)
            if not results:
                print("No scans in history yet. Run 'scan', 'import' or 'demo' "
                      "first (demo does not save).", file=sys.stderr)
                return EXIT_ERROR
            results.sort(key=lambda r: -r.score)
            _emit(render(results, args.format), args.output)
            return _exit_for(results)

        if args.command == "history":
            results = store.history(limit=args.limit)
            if not results:
                print("No scans saved yet.")
                return EXIT_OK
            for r in results:
                print(f"{r.scanned_at or '-'}  {r.score:>3}/100  "
                      f"{r.grade:<12} {r.listing.title}")
            return EXIT_OK

        if args.command == "stats":
            s = store.stats()
            g = s["by_grade"]
            print(f"Saved scans: {s['total']}")
            print(f"Safe: {g['Safe']}  Caution: {g['Caution']}  "
                  f"High risk: {g['High risk']}  Do not list: {g['Do not list']}")
            print(f"Average score: {s['average_score']}  Max: {s['max_score']}")
            print(f"Custom blocklist terms: {s['blocklist_size']}  "
                  f"Allowlist terms: {s['allowlist_size']}")
            return EXIT_OK

        if args.command == "brands":
            found = search_brands(args.search, args.category)
            print(f"Starter brand list: {brand_count()} brands "
                  f"({len(found)} shown). Categories: "
                  f"{', '.join(categories())}")
            for brand in found:
                aliases = f" (aliases: {', '.join(brand.aliases)})" \
                    if brand.aliases else ""
                print(f"- {brand.name} [{brand.category}, {brand.risk} risk]"
                      f"{aliases}")
            print(STARTER_LIST_NOTICE)
            return EXIT_OK

        if args.command in ("blocklist", "allowlist"):
            if not args.action:
                print(f"Usage: {args.command} add|remove|list TERM",
                      file=sys.stderr)
                return EXIT_ERROR
            if args.action == "list":
                terms = store.blocklist() if args.command == "blocklist" \
                    else store.allowlist()
                if not terms:
                    print(f"Your {args.command} is empty.")
                for term in terms:
                    print(f"- {term}")
                return EXIT_OK
            if args.action == "add":
                added = store.add_term(args.command, args.term)
                print(f"{'Added' if added else 'Already present'}: "
                      f"{args.term} ({args.command})")
                return EXIT_OK
            removed = store.remove_term(args.command, args.term)
            print(f"{'Removed' if removed else 'Not found'}: "
                  f"{args.term} ({args.command})")
            return EXIT_OK if removed else EXIT_ERROR

        if args.command == "demo":
            results = run_demo()
            _emit(render(results, args.format), args.output)
            return _exit_for(results)

    except FileNotFoundError as exc:
        print(f"error: file not found: {exc.filename}", file=sys.stderr)
        return EXIT_ERROR
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    parser.print_help()
    return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
