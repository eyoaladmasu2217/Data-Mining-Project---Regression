"""Cleaning-only contract tests. Run with python -m unittest -v test_cleaning."""
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from cleaned_and_audited import (
    classify_offers, property_evidence, require_fields, room_counts,
    text_features, validate_clean,
)


ROOT = Path(__file__).resolve().parent


class RuleTests(unittest.TestCase):
    def test_offers_and_landmarks(self):
        cases = [
            ("Apartment in Bole", "Kitchen, store and laundry", "candidate"),
            ("2bdrm Apartment in Yeka", "Near a shop and office", "candidate"),
            ("Apartment in Bole", "Behind Getu Commercial", "candidate"),
            ("Apartment in Yeka", "Office space for sale", "commercial_offer"),
            ("Apartment in Bole", "ሱቅ ለሽያጭ", "commercial_offer"),
            ("Apartment in Bole", "Ideal for rental income", "candidate"),
            ("Apartment in Yeka", "For sale & rent", "rental_offer"),
            ("Apartment in Bole", "Available to rent or purchase", "rental_offer"),
            ("Apartment in Bole", "ይከራያል", "rental_offer"),
            ("Furnished Studio Apartment in Bole", "", "studio"),
            ("House in Apartment Village", "", "other_or_unclear"),
            ("Apartment building for sale", "", "other_or_unclear"),
            ("Furnished 3bdrm Apartment | Luxury", "", "candidate"),
        ]
        frame = pd.DataFrame(cases, columns=["title", "details_text", "expected"])
        got = classify_offers(frame.assign(id=frame.index, region="Bole"))
        self.assertEqual(got.decision.tolist(), frame.expected.tolist())

    def test_description_context(self):
        text = pd.Series([
            "Behind Abem condominium", "40/60 ኮንዶ", "በኮንዶሚንየም ዋጋ",
            "Near a villa", "Villa with private garden", "G+12 building",
            "G+1 duplex apartment", "G+2 house", "Apartment at condominium price",
        ])
        titles = pd.Series(["Apartment in Bole"] * len(text))
        flags = property_evidence(text, titles)
        self.assertEqual(flags.index[flags.house].tolist(), [4, 7])
        self.assertEqual(flags.index[flags.condo].tolist(), [1])

    def test_feature_evidence(self):
        text = pd.Series([
            "Smart digital parking", "Digital map", "ዲጂታል ካርታ", "Generator and lift",
            "Payment plan available", "Under construction", "Fully finished with installments",
            "100% completed", "Ready for immediate handover", "ሊፍት",
        ])
        f = text_features(text)
        for key, expected in {
            "has_title_deed": [1, 2], "mentions_amenity": [3, 9],
            "payment_wording": [4, 6], "construction_wording": [5],
            "mentions_offplan": [4, 5], "completion_wording": [6, 7, 8],
        }.items():
            with self.subTest(key=key):
                self.assertEqual(f.index[f[key].eq(1)].tolist(), expected)

    def test_counts_and_required_fields(self):
        result = room_counts(pd.Series(["3 bedrooms", 2.0, "1 bathroom", 1.5, "-1", None, "2 or 3"]))
        np.testing.assert_allclose(result, [3, 2, 1, np.nan, np.nan, np.nan, np.nan])
        with self.assertRaisesRegex(ValueError, "photo_count"):
            require_fields(pd.DataFrame({"id": [1]}), {"id", "photo_count"}, "cache")


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pd.read_csv(ROOT / "model_ready_bole_yeka.csv")
        for key in ["scope_audit", "missing_data_audit", "outlier_audit", "duplicate_audit",
                    "text_features", "cleaning_funnel"]:
            setattr(cls, key, pd.read_csv(ROOT / "results" / (key + ".csv")))

    def test_exports(self):
        validate_clean(self.data)
        self.assertEqual(self.data.region.value_counts().to_dict(), {"Bole": 1603, "Yeka": 399})
        pd.testing.assert_frame_equal(self.data, pd.read_csv(ROOT / "jiji_bole_yeka_clean.csv"))
        for region, subset in self.data.groupby("region"):
            actual = pd.read_csv(ROOT / f"jiji_{region.lower()}_clean.csv")
            pd.testing.assert_frame_equal(subset.reset_index(drop=True), actual)

    def test_reject_corrupt_rows(self):
        for field, value in [("bedrooms", 1.5), ("lister_type", "unrecognised"),
                             ("area_sqm", 0), ("log_price", 0), ("photo_count", -1),
                             ("mentions_amenity", 2), ("is_furnished", 2)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_clean(self.data.head(2).assign(**{field: value}))

    def test_audit_chain(self):
        s, m, o = self.scope_audit, self.missing_data_audit, self.outlier_audit
        d, w = self.duplicate_audit, self.text_features
        for table in [s, m, o, d, w]:
            self.assertTrue(table.id.is_unique)
            self.assertFalse({"url", "title", "details_text", "text_blob"} & set(table))
        self.assertEqual(set(s.loc[s.decision.eq("candidate"), "id"]), set(m.id))
        self.assertEqual(set(m.loc[m.outcome.ne("missing_core"), "id"]), set(o.id))
        self.assertEqual(set(o.loc[o.first_exclusion.eq("passed"), "id"]), set(d.id))
        self.assertEqual(set(d.loc[d.decision.ne("remove_repeat"), "id"]), set(w.id))
        self.assertEqual(set(m.loc[m.outcome.eq("retained"), "id"]), set(self.data.id))
        self.assertEqual(set(m.loc[m.photo_status.eq("ok"), "id"]), set(self.data.id))

    def test_duplicate_review_and_photo_links(self):
        d = self.duplicate_audit
        self.assertTrue({3478409, 633253}.issubset(self.data.id))
        self.assertTrue(set(d.representative_id).issubset(self.text_features.id))
        self.assertFalse(set(d.loc[d.decision.eq("remove_repeat"), "id"]) & set(self.data.id))
        cache = pd.read_csv(ROOT / "photo_counts_cache.csv").set_index("id")
        self.assertTrue(cache.index.is_unique)
        expected = cache.loc[self.data.id, "photo_count"]
        np.testing.assert_array_equal(expected, self.data.photo_count)
        missing = self.missing_data_audit.query("photo_status == 'not_looked_up'")
        self.assertFalse(set(missing.id) & set(cache.index))

    def test_snapshot_text_flags(self):
        w = self.text_features.set_index("id")
        combined = (w.construction_wording | w.payment_wording) & (1 - w.completion_wording)
        np.testing.assert_array_equal(combined, w.mentions_offplan)
        for field in ["mentions_offplan", "has_title_deed", "mentions_amenity"]:
            np.testing.assert_array_equal(w.loc[self.data.id, field], self.data[field])

    def test_funnel(self):
        f = self.cleaning_funnel
        self.assertEqual(f.iloc[0].rows, 22968)
        self.assertEqual(f.iloc[-1].rows, len(self.data))
        np.testing.assert_array_equal(f["rows removed"], -f.rows.diff().fillna(0))
        self.assertTrue(f.rows.is_monotonic_decreasing)
        self.assertTrue((f.Bole + f.Yeka).iloc[1:].eq(f.rows.iloc[1:]).all())


if __name__ == "__main__":
    unittest.main()
