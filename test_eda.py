import unittest

import pandas as pd

from eda_summary import ROOT, summarise


class ExplorationTests(unittest.TestCase):
    def test_regional_medians_and_band_counts(self):
        ads = pd.read_csv(ROOT / "data/model_ready_bole_yeka.csv")
        regions, cells = summarise(ads)
        self.assertEqual(regions.median_price_etb.to_dict(), {"Bole": 18000000, "Yeka": 15000000})
        self.assertEqual(regions.median_area_sqm.to_dict(), {"Bole": 145, "Yeka": 126})
        self.assertEqual(cells.listings.sum(), (ads.bedrooms <= 4).sum())
        self.assertTrue(cells.median_price_etb.isna().equals(cells.listings < 10))
        self.assertTrue((regions.log_price_skew.abs() < regions.price_skew.abs()).all())

    def test_repeated_ad_rejected(self):
        sample = pd.read_csv(ROOT / "data/model_ready_bole_yeka.csv", nrows=1)
        with self.assertRaisesRegex(ValueError, "one row"):
            summarise(pd.concat([sample, sample]))
