"""Check the worked example against the exported audits."""
import unittest
from pathlib import Path

import pandas as pd


class DuplicateWalkthrough(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parent
        audit = pd.read_csv(root / "results/duplicate_audit.csv")
        outcomes = pd.read_csv(root / "results/missing_data_audit.csv")
        cls.rows = audit.merge(outcomes, on=["id", "region"], validate="one_to_one").set_index("id")
        cls.model = set(pd.read_csv(root / "data/model_ready_bole_yeka.csv").id)

    def test_different_price_keeps_own_representative(self):
        group = self.rows.loc[self.rows.group_id == 1133110]
        self.assertEqual(group.representative_id.to_dict(),
                         {1133110: 1133110, 1254745: 1133110, 1254725: 1254725})
        self.assertEqual(group.outcome.to_dict(),
                         {1133110: "missing_photo", 1254745: "repeat", 1254725: "missing_photo"})

    def test_surviving_copy(self):
        self.assertEqual(self.rows.loc[4146084, "representative_id"], 4139755)
        self.assertIn(4139755, self.model)
        self.assertNotIn(4146084, self.model)

    def test_coverage(self):
        kept = self.rows[self.rows.decision != "remove_repeat"]
        self.assertEqual(kept.groupby("same_specs_and_price").size().to_dict(),
                         {False: 1795, True: 799})
        final = kept[kept.outcome == "retained"]
        self.assertEqual(set(final.index), self.model)
        self.assertEqual(final.same_specs_and_price.sum(), 338)
        self.assertEqual(final.group_id.duplicated(False).sum(), 68)
