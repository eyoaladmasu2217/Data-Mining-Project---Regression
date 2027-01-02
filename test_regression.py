"""Recalculate selection from fold scores without using test errors."""
import unittest
from pathlib import Path

import pandas as pd


class ModelComparison(unittest.TestCase):
    def test_selection(self):
        folder = Path(__file__).resolve().parent / "results/regression"
        folds = pd.read_csv(folder / "folds.csv")
        held = pd.read_csv(folder / "holdout.csv").set_index("region")
        grouped = pd.read_csv(folder / "grouped_validation.csv")
        self.assertEqual(len(folds), 40)
        for region, expected in {"Bole": 401, "Yeka": 100}.items():
            scores = folds[folds.region == region].pivot(
                index="fold", columns="candidate", values="validation · RMSE (log price)")
            self.assertEqual(scores.shape, (5, 4))
            self.assertFalse(scores.isna().any().any())
            winner = scores.mean().idxmin()
            self.assertEqual(winner, held.loc[region, "selected candidate"])
            self.assertEqual(held.loc[region, "test listings"], expected)
            self.assertTrue((scores[winner] < scores["Area-only linear"]).all())
            check = grouped[grouped.region == region].set_index("candidate")
            self.assertEqual(winner, check.grouped_rmse.idxmin())
