import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from ebay_vero_risk_checker.brands import BRANDS, brand_count, categories, search_brands
from ebay_vero_risk_checker.cli import main
from ebay_vero_risk_checker.models import Listing
from ebay_vero_risk_checker.scanner import scan_listing
from ebay_vero_risk_checker.store import Store


class BrandListTests(unittest.TestCase):
    def test_at_least_120_brands(self):
        self.assertGreaterEqual(brand_count(), 120)

    def test_brand_names_unique(self):
        names = [b.name.lower() for b in BRANDS]
        self.assertEqual(len(names), len(set(names)))

    def test_risk_levels_valid(self):
        self.assertTrue(all(b.risk in ("high", "medium") for b in BRANDS))

    def test_every_brand_has_category(self):
        self.assertTrue(all(b.category for b in BRANDS))
        self.assertGreaterEqual(len(categories()), 8)

    def test_search_by_name(self):
        self.assertEqual([b.name for b in search_brands("nike")], ["Nike"])

    def test_search_by_alias(self):
        self.assertEqual([b.name for b in search_brands("hydroflask")],
                         ["Hydro Flask"])

    def test_search_by_category(self):
        luxury = search_brands(category="Luxury")
        self.assertTrue(luxury)
        self.assertTrue(all(b.category == "Luxury" for b in luxury))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "store.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_history_round_trip_and_persistence(self):
        store = Store(self.path)
        store.add_results([scan_listing(Listing(title="Nike Shoes", brand="Nike"))])
        reopened = Store(self.path)
        history = reopened.history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].listing.title, "Nike Shoes")

    def test_backup_file_created_on_second_save(self):
        store = Store(self.path)
        store.add_term("blocklist", "Acme")
        store.add_term("blocklist", "Globex")
        backup = self.path.with_suffix(".json.bak")
        self.assertTrue(backup.exists())
        self.assertEqual(json.loads(backup.read_text())["blocklist"], ["Acme"])

    def test_corrupt_store_recovers_from_backup(self):
        store = Store(self.path)
        store.add_term("allowlist", "Nike")
        store.add_term("allowlist", "Adidas")  # .bak now holds ["Nike"]
        self.path.write_text("{not json", encoding="utf-8")
        recovered = Store(self.path)
        self.assertEqual(recovered.allowlist(), ["Nike"])

    def test_add_duplicate_term_returns_false(self):
        store = Store(self.path)
        self.assertTrue(store.add_term("blocklist", "Acme"))
        self.assertFalse(store.add_term("blocklist", "acme"))

    def test_remove_term(self):
        store = Store(self.path)
        store.add_term("blocklist", "Acme")
        self.assertTrue(store.remove_term("blocklist", "ACME"))
        self.assertFalse(store.remove_term("blocklist", "Acme"))
        self.assertEqual(store.blocklist(), [])

    def test_add_empty_term_raises(self):
        with self.assertRaises(ValueError):
            Store(self.path).add_term("blocklist", "  ")

    def test_stats(self):
        store = Store(self.path)
        store.add_results([
            scan_listing(Listing(title="Generic Bottle", brand="Unbranded")),
            scan_listing(Listing(title="Nike Replica Shoes", brand="Nike")),
        ])
        stats = store.stats()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["by_grade"]["Safe"], 1)
        self.assertEqual(stats["high_risk_or_worse"], 1)


def run_cli(argv):
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = str(Path(self.tmp.name) / "store.json")

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *argv):
        return run_cli(["--store", self.store, *argv])

    def test_no_command_is_error(self):
        code, out, _ = self.cli()
        self.assertEqual(code, 1)
        self.assertIn("usage:", out.lower())

    def test_scan_safe_exit_0(self):
        code, out, _ = self.cli("scan", "--title", "Generic Water Bottle",
                                "--brand", "Unbranded")
        self.assertEqual(code, 0)
        self.assertIn("0/100 Safe", out)

    def test_scan_high_risk_exit_3(self):
        code, out, _ = self.cli("scan", "--title", "Nike Replica Shoes",
                                "--brand", "Nike")
        self.assertEqual(code, 3)
        self.assertIn("Do not list", out)

    def test_scan_no_save_keeps_history_empty(self):
        self.cli("scan", "--title", "Generic Bottle", "--no-save")
        code, out, _ = self.cli("history")
        self.assertEqual(code, 0)
        self.assertIn("No scans saved yet", out)

    def test_check_title(self):
        code, out, _ = self.cli("check-title",
                                "Case Compatible with iPhone 15")
        self.assertEqual(code, 0)
        self.assertIn("12/100 Caution", out)

    def test_demo_exit_3_and_summary(self):
        code, out, _ = self.cli("demo")
        self.assertEqual(code, 3)
        self.assertIn("1 Safe, 2 Caution, 1 High risk, 2 Do not list", out)

    def test_brands_search(self):
        code, out, _ = self.cli("brands", "--search", "levis")
        self.assertEqual(code, 0)
        self.assertIn("Levi's", out)
        self.assertIn("not legal advice", out)

    def test_blocklist_add_list_remove(self):
        code, out, _ = self.cli("blocklist", "add", "Acme")
        self.assertEqual(code, 0)
        self.assertIn("Added", out)
        code, out, _ = self.cli("blocklist", "list")
        self.assertIn("Acme", out)
        # Blocklisted term now affects scans.
        code, out, _ = self.cli("scan", "--title", "Acme Widget",
                                "--brand", "Unbranded")
        self.assertEqual(code, 3)
        code, out, _ = self.cli("blocklist", "remove", "Acme")
        self.assertEqual(code, 0)
        code, out, _ = self.cli("blocklist", "list")
        self.assertIn("empty", out)

    def test_allowlist_affects_scan(self):
        self.cli("allowlist", "add", "Nike")
        code, out, _ = self.cli("scan", "--title", "Nike Running Shoes",
                                "--brand", "Nike")
        self.assertEqual(code, 0)
        self.assertIn("allowlist", out)

    def test_import_csv_and_report(self):
        csv_path = Path(self.tmp.name) / "listings.csv"
        csv_path.write_text(
            "title,brand,sku\nGeneric Bottle,Unbranded,B-1\n"
            "Nike Shoes,Nike,N-1\n,Unbranded,BAD\n", encoding="utf-8")
        code, out, err = self.cli("import", str(csv_path))
        self.assertEqual(code, 3)  # Nike title claim 35 + brand field 15 = 50
        self.assertIn("Imported 2 listing(s); 1 skipped", err)
        code, out, _ = self.cli("report", "--format", "markdown")
        self.assertIn("# eBay VeRO Risk Checker report", out)
        code, out, _ = self.cli("stats")
        self.assertIn("Saved scans: 2", out)

    def test_import_missing_file_error(self):
        code, _, err = self.cli("import", str(Path(self.tmp.name) / "nope.csv"))
        self.assertEqual(code, 1)
        self.assertIn("file not found", err)

    def test_report_without_history_error(self):
        code, _, err = self.cli("report")
        self.assertEqual(code, 1)
        self.assertIn("No scans in history", err)

    def test_scan_json_format(self):
        code, out, _ = self.cli("scan", "--title", "Generic Bottle",
                                "--format", "json", "--no-save")
        payload = json.loads(out)
        self.assertEqual(payload["summary"]["total"], 1)
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
