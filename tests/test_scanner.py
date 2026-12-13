import unittest

from ebay_vero_risk_checker.models import Listing
from ebay_vero_risk_checker.scanner import detect_brands, normalise, scan_listing, scan_many
from ebay_vero_risk_checker.scoring import grade_for_score, summarise


def scan(title, **kwargs):
    kwargs.setdefault("brand", "Unbranded")
    return scan_listing(Listing(title=title, **kwargs))


def codes(result):
    return {f.code for f in result.findings}


class NormaliseAndDetectTests(unittest.TestCase):
    def test_normalise_strips_accents(self):
        self.assertEqual(normalise("Pokémon Hermès"), "pokemon hermes")

    def test_normalise_apostrophe(self):
        self.assertEqual(normalise("Levi's"), "levis")

    def test_detect_alias_levis(self):
        self.assertEqual([b.name for b in detect_brands("Levis 501 jeans")], ["Levi's"])

    def test_detect_alias_pokemon_plain(self):
        self.assertEqual([b.name for b in detect_brands("Pokemon cards")], ["Pokémon"])

    def test_detect_alias_hydroflask_squashed(self):
        self.assertEqual([b.name for b in detect_brands("HydroFlask bottle")],
                         ["Hydro Flask"])

    def test_detect_alias_ray_ban_spaced(self):
        self.assertEqual([b.name for b in detect_brands("Ray Ban sunglasses")],
                         ["Ray-Ban"])

    def test_detect_alias_hello_kitty(self):
        self.assertEqual([b.name for b in detect_brands("Hello Kitty plush")],
                         ["Sanrio"])

    def test_word_boundary_no_partial(self):
        self.assertEqual(detect_brands("applewood smoked snacks"), [])

    def test_word_boundary_plural_not_matched(self):
        self.assertEqual(detect_brands("Nikes style trainers"), [])

    def test_detect_multiple(self):
        names = {b.name for b in detect_brands("Nike and Adidas shoes")}
        self.assertEqual(names, {"Nike", "Adidas"})


class ScoringTests(unittest.TestCase):
    def test_grade_boundaries(self):
        expected = {0: "Safe", 9: "Safe", 10: "Caution", 39: "Caution",
                    40: "High risk", 69: "High risk", 70: "Do not list",
                    100: "Do not list"}
        for score, grade in expected.items():
            self.assertEqual(grade_for_score(score), grade)

    def test_safe_generic_listing_scores_zero(self):
        result = scan("Stainless Steel Water Bottle 32 oz Insulated")
        self.assertEqual((result.score, result.grade), (0, "Safe"))
        self.assertEqual(result.findings, [])

    def test_high_risk_brand_title_claim_35(self):
        result = scan("Nike Running Shoes")
        self.assertEqual(result.score, 35)
        self.assertIn("brand_claim_title", codes(result))

    def test_medium_risk_brand_title_claim_22(self):
        result = scan("Hydro Flask Insulated Bottle")
        self.assertEqual(result.score, 22)

    def test_description_mention_high_18(self):
        result = scan("Running Shoes", description="Same style as Nike shoes")
        self.assertEqual(result.score, 18)
        self.assertIn("brand_mention_description", codes(result))

    def test_description_mention_medium_12(self):
        result = scan("Insulated Bottle", description="Similar to Hydro Flask")
        self.assertEqual(result.score, 12)

    def test_compatibility_mention_12(self):
        result = scan("Silicone Case Compatible with iPhone 15")
        self.assertEqual(result.score, 12)
        self.assertEqual(result.grade, "Caution")
        self.assertIn("compatibility_mention", codes(result))

    def test_fits_phrasing_is_compatibility(self):
        result = scan("Replacement Strap Fits Fitbit Charge 5")
        self.assertIn("compatibility_mention", codes(result))

    def test_claim_beats_compatibility_same_brand(self):
        result = scan("Nike Shoes Compatible with Nike Socks")
        self.assertIn("brand_claim_title", codes(result))
        self.assertNotIn("compatibility_mention", codes(result))

    def test_brand_field_declares_brand_15(self):
        result = scan("Running Shoes", brand="Nike")
        self.assertEqual(result.score, 15)
        self.assertIn("brand_field_declares_brand", codes(result))

    def test_brand_field_mismatch_does_not_apply(self):
        result = scan("Gucci Handbag", brand="Does not apply")
        self.assertIn("brand_field_mismatch", codes(result))
        self.assertEqual(result.score, 35 + 12)

    def test_brand_field_missing(self):
        result = scan("Gucci Handbag", brand="")
        self.assertIn("brand_field_missing", codes(result))
        self.assertEqual(result.score, 35 + 10)

    def test_multiple_brands_keyword_stuffing(self):
        result = scan("Nike Adidas Puma Running Shoes")
        self.assertIn("multiple_brands_title", codes(result))
        self.assertEqual(result.score, 100)  # capped

    def test_score_capped_at_100(self):
        result = scan("Nike Replica Authentic Original Genuine", brand="Nike",
                      source="Amazon")
        self.assertEqual(result.score, 100)
        self.assertEqual(result.grade, "Do not list")

    def test_title_too_long(self):
        result = scan("Generic " + "x" * 140)
        self.assertIn("title_too_long", codes(result))
        self.assertEqual(result.score, 5)

    def test_findings_sorted_by_points_desc(self):
        result = scan("Nike Shoes Authentic", source="Amazon")
        points = [f.points for f in result.findings]
        self.assertEqual(points, sorted(points, reverse=True))

    def test_every_finding_has_advice(self):
        result = scan("Nike Replica Shoes", brand="Does not apply",
                      source="Walmart")
        self.assertTrue(result.findings)
        for finding in result.findings:
            self.assertTrue(finding.advice)
            self.assertTrue(finding.message)


class ClaimWordTests(unittest.TestCase):
    def test_replica_is_critical_40(self):
        result = scan("Designer Replica Handbag")
        self.assertEqual(result.score, 40)
        finding = result.findings[0]
        self.assertEqual(finding.severity, "critical")

    def test_inspired_by_is_critical(self):
        result = scan("Handbag Inspired by Luxury Design")
        self.assertIn("claim_word_inspired_by", codes(result))

    def test_dupe_is_critical(self):
        result = scan("Luxury Dupe Perfume Bottle")
        self.assertIn("claim_word_dupe", codes(result))

    def test_knockoff_is_critical(self):
        result = scan("Knockoff Sunglasses")
        self.assertIn("claim_word_knockoff", codes(result))

    def test_authentic_claim_15(self):
        result = scan("Authentic Leather Wallet")
        self.assertEqual(result.score, 15)

    def test_oem_claim_15(self):
        result = scan("OEM Replacement Charger")
        self.assertEqual(result.score, 15)

    def test_wholesale_lot_8(self):
        result = scan("Wholesale Lot of Phone Cases")
        self.assertEqual(result.score, 8)

    def test_claim_word_in_description_found(self):
        result = scan("Leather Wallet", description="100% genuine leather")
        self.assertIn("claim_word_genuine", codes(result))
        finding = [f for f in result.findings
                   if f.code == "claim_word_genuine"][0]
        self.assertEqual(finding.field, "description")


class SourceTests(unittest.TestCase):
    def test_amazon_source_flagged_20(self):
        result = scan("Water Bottle", source="Amazon")
        self.assertEqual(result.score, 20)
        self.assertIn("retail_source", codes(result))

    def test_aliexpress_source_flagged(self):
        result = scan("Water Bottle", source="AliExpress seller")
        self.assertIn("retail_source", codes(result))

    def test_wholesale_source_not_flagged(self):
        result = scan("Water Bottle", source="Wholesale supplier, invoice on file")
        self.assertEqual(result.score, 0)


class CustomListTests(unittest.TestCase):
    def test_blocklist_term_flagged_40(self):
        result = scan_listing(Listing(title="Acme Widgets Pro", brand="Unbranded"),
                              blocklist=["Acme"])
        self.assertEqual(result.score, 40)
        self.assertIn("custom_blocklist", codes(result))

    def test_allowlist_suppresses_brand_claim(self):
        result = scan_listing(Listing(title="Nike Running Shoes", brand="Nike"),
                              allowlist=["Nike"])
        self.assertEqual(result.score, 0)
        self.assertIn("allowlisted_brand", codes(result))

    def test_allowlist_does_not_suppress_replica(self):
        result = scan_listing(Listing(title="Nike Replica Shoes", brand="Nike"),
                              allowlist=["Nike"])
        self.assertGreaterEqual(result.score, 40)
        self.assertIn("claim_word_replica", codes(result))


class BatchTests(unittest.TestCase):
    def test_scan_many_ranks_riskiest_first(self):
        listings = [Listing(title="Generic Bottle", brand="Unbranded"),
                    Listing(title="Nike Replica Shoes", brand="Nike"),
                    Listing(title="Case Compatible with iPhone 15",
                            brand="Unbranded")]
        results = scan_many(listings)
        self.assertEqual([r.score for r in results],
                         sorted([r.score for r in results], reverse=True))
        self.assertEqual(results[-1].score, 0)

    def test_summarise_counts(self):
        results = scan_many([
            Listing(title="Generic Bottle", brand="Unbranded"),
            Listing(title="Nike Replica Shoes", brand="Nike"),
        ])
        summary = summarise(results)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["by_grade"]["Safe"], 1)
        self.assertEqual(summary["max_score"], results[0].score)

    def test_result_round_trip_dict(self):
        result = scan("Nike Shoes")
        clone = type(result).from_dict(result.to_dict())
        self.assertEqual(clone.score, result.score)
        self.assertEqual(clone.listing.title, "Nike Shoes")
        self.assertEqual(len(clone.findings), len(result.findings))


if __name__ == "__main__":
    unittest.main()
