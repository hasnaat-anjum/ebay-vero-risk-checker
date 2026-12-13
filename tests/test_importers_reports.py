import json
import unittest

from ebay_vero_risk_checker.demo import run_demo
from ebay_vero_risk_checker.importers import normalise_header, parse_csv_text
from ebay_vero_risk_checker.models import Listing
from ebay_vero_risk_checker.reports import render
from ebay_vero_risk_checker.rewrite import clean_title, rewrite_suggestions
from ebay_vero_risk_checker.scanner import scan_listing

CSV_BASIC = (
    "title,description,brand,category,source,sku,price\n"
    "Generic Bottle,Keeps cold,Unbranded,Sporting Goods,Wholesale,SKU-1,9.99\n"
    "Nike Shoes,Running,Nike,Shoes,Amazon,SKU-2,49.99\n"
)


class ImporterTests(unittest.TestCase):
    def test_basic_import(self):
        result = parse_csv_text(CSV_BASIC)
        self.assertEqual(len(result.listings), 2)
        self.assertEqual(result.skipped, 0)
        self.assertEqual(result.listings[0].sku, "SKU-1")
        self.assertEqual(result.listings[0].price, "9.99")

    def test_header_aliases(self):
        text = ("Item Title,Product Description,Brand Name,Supplier,"
                "Custom Label,Sale Price\n"
                "Generic Mug,Ceramic,Unbranded,Wholesale Co,MUG-1,7.50\n")
        result = parse_csv_text(text)
        listing = result.listings[0]
        self.assertEqual(listing.title, "Generic Mug")
        self.assertEqual(listing.description, "Ceramic")
        self.assertEqual(listing.source, "Wholesale Co")
        self.assertEqual(listing.sku, "MUG-1")
        self.assertEqual(listing.price, "7.50")

    def test_normalise_header(self):
        self.assertEqual(normalise_header("Item Title"), "itemtitle")
        self.assertEqual(normalise_header("item_title"), "itemtitle")

    def test_empty_title_row_skipped_and_counted(self):
        text = "title,sku\n,SKU-1\nGeneric Mug,MUG-1\n"
        result = parse_csv_text(text)
        self.assertEqual(len(result.listings), 1)
        self.assertEqual(result.skipped, 1)
        self.assertTrue(result.errors)

    def test_duplicate_sku_removed(self):
        text = "title,sku\nGeneric Mug,MUG-1\nOther Mug,MUG-1\n"
        result = parse_csv_text(text)
        self.assertEqual(len(result.listings), 1)
        self.assertEqual(result.duplicates, 1)

    def test_duplicate_title_removed_without_sku(self):
        text = "title\nGeneric Mug\ngeneric   mug\n"
        result = parse_csv_text(text)
        self.assertEqual(len(result.listings), 1)
        self.assertEqual(result.duplicates, 1)

    def test_missing_title_column_is_error(self):
        result = parse_csv_text("foo,bar\n1,2\n")
        self.assertEqual(result.listings, [])
        self.assertTrue(any("title column" in e for e in result.errors))

    def test_quoted_commas_in_title(self):
        text = 'title,sku\n"Bottle, Insulated, 32 oz",B-1\n'
        result = parse_csv_text(text)
        self.assertEqual(result.listings[0].title, "Bottle, Insulated, 32 oz")

    def test_empty_csv_is_error(self):
        result = parse_csv_text("")
        self.assertEqual(result.listings, [])
        self.assertTrue(result.errors)


class RewriteTests(unittest.TestCase):
    def test_clean_title_removes_brand_and_claims(self):
        self.assertEqual(clean_title("Nike Air Running Shoes Authentic Original"),
                         "Air Running Shoes")

    def test_clean_title_keeps_compatibility(self):
        cleaned = clean_title("Clear Case Compatible with iPhone 15")
        self.assertIn("Compatible with iPhone", cleaned)

    def test_clean_title_removes_replica(self):
        self.assertNotIn("Replica", clean_title("Replica Designer Handbag"))

    def test_critical_listing_only_suggestion_is_do_not_list(self):
        listing = Listing(title="Gucci Replica Handbag", brand="Unbranded")
        tips = rewrite_suggestions(listing, scan_listing(listing))
        self.assertEqual(len(tips), 1)
        self.assertIn("DO NOT LIST", tips[0])

    def test_safe_listing_suggestion(self):
        listing = Listing(title="Generic Bottle", brand="Unbranded")
        tips = rewrite_suggestions(listing, scan_listing(listing))
        self.assertIn("No VeRO signals", tips[0])

    def test_risky_listing_gets_generic_title_tip(self):
        listing = Listing(title="Nike Running Shoes", brand="Nike")
        tips = rewrite_suggestions(listing, scan_listing(listing))
        self.assertTrue(any("Generic title" in t for t in tips))


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.results = run_demo()

    def test_demo_numbers(self):
        scores = sorted((r.score for r in self.results), reverse=True)
        self.assertEqual(scores, [100, 100, 47, 12, 12, 0])
        grades = [r.grade for r in self.results]
        self.assertEqual(grades.count("Safe"), 1)
        self.assertEqual(grades.count("Caution"), 2)
        self.assertEqual(grades.count("High risk"), 1)
        self.assertEqual(grades.count("Do not list"), 2)

    def test_terminal_report(self):
        text = render(self.results, "terminal")
        self.assertIn("6 listing(s): 1 Safe, 2 Caution, 1 High risk, "
                      "2 Do not list", text)
        self.assertIn("average score 45.2, max 100", text)
        self.assertIn("not legal advice", text)

    def test_markdown_report(self):
        text = render(self.results, "markdown")
        self.assertIn("# eBay VeRO Risk Checker report", text)
        self.assertIn("| 100 | Do not list |", text)

    def test_html_report_self_contained_and_escaped(self):
        listing = Listing(title="<script>alert(1)</script> Bottle",
                          brand="Unbranded")
        text = render([scan_listing(listing)], "html")
        self.assertIn("<!DOCTYPE html>", text)
        self.assertNotIn("<script>alert(1)</script>", text)
        self.assertIn("&lt;script&gt;", text)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)

    def test_json_report(self):
        payload = json.loads(render(self.results, "json"))
        self.assertEqual(payload["summary"]["total"], 6)
        self.assertEqual(payload["summary"]["average_score"], 45.2)
        self.assertEqual(len(payload["results"]), 6)

    def test_csv_report(self):
        text = render(self.results, "csv")
        lines = text.strip().splitlines()
        self.assertEqual(len(lines), 7)  # header + 6 rows
        self.assertTrue(lines[0].startswith("score,grade,sku,title"))

    def test_unknown_format_raises(self):
        with self.assertRaises(ValueError):
            render(self.results, "pdf")


if __name__ == "__main__":
    unittest.main()
