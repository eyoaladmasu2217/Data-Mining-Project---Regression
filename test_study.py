import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

import evaluation as ev
from backfill_photos import extract_photo_count
from cleaned_and_audited import candidates, identities, READY, OUT
from redact_contacts import mask_contacts
from scrape_all_jiji_properties import fetch


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = pd.read_csv(READY)

    def test_duplicate_evidence(self):
        d = self.d.iloc[[0]*5].copy().reset_index(drop=True)
        d["id"] = range(5)
        d["details_text"] = ["a sufficiently long description with several distinctive words"]*3+["",""]
        d.loc[1,"bathrooms"] += 1
        ids, drop = identities(d)
        self.assertEqual(drop.tolist(),[False,False,True,False,False])
        self.assertEqual(ids[0],ids[1])
        self.assertNotEqual(ids[3],ids[4])

    def test_eligibility(self):
        raw = pd.DataFrame([dict(id=i,region="Bole",title=title,slug_category="houses-apartments-for-sale",
            price_etb=15000000,details_text="120 m² apartment with storage and installment plan",
            Bedrooms=2,Bathrooms=2,Furnishing="Furnished",**{"Listing by":"Agent"})
            for i,title in enumerate(["2bdrm Apartment in Bole","Studio Apartment in Bole","Villa in Bole"])])
        d,_,_ = candidates(raw)
        self.assertEqual(d.id.tolist(),[0])
        self.assertEqual(d.iloc[0].area_sqm,120)
        self.assertEqual(d.iloc[0].mentions_payment,1)
        self.assertEqual(d.iloc[0].mentions_offplan,0)

    def test_redaction_and_photos(self):
        self.assertEqual(mask_contacts("call +251 911 111 111"),"call [phone removed]")
        html = '<script id="__NUXT_DATA__">[{"id":1,"count_images":2},20,9]</script>'
        self.assertEqual(extract_photo_count(html,20),9)
        self.assertIsNone(extract_photo_count(html,21))

    @patch("scrape_all_jiji_properties.time.sleep")
    def test_collection(self,sleep):
        session = Mock()
        session.get.return_value.json.side_effect = [{},{"adverts_list":{"adverts":[]}}]
        self.assertEqual(fetch(session,{}),[])
        sleep.assert_called_once()

    def test_cohort(self):
        d = self.d
        self.assertTrue(d.id.is_unique and d.notna().all().all())
        self.assertTrue((d.area_sqm/d.bedrooms).between(15,150).all())
        self.assertTrue((d.bathrooms<=d.bedrooms+2).all())
        self.assertFalse(set(ev.design(d)) & {"log_price","price_etb","group_id","id"})
        pd.testing.assert_frame_equal(pd.read_csv("jiji_bole_yeka_clean.csv"),d)
        for r,g in d.groupby("region"):
            pd.testing.assert_frame_equal(pd.read_csv(f"jiji_{r.lower()}_clean.csv"),g.reset_index(drop=True))

    def test_fold_integrity(self):
        d = self.d
        f = pd.read_csv(OUT/"listing_price_flags.csv")
        self.assertEqual(set(d.id),set(f.id))
        self.assertTrue(f.id.is_unique)
        self.assertEqual(f.groupby("group_id").fold.nunique().max(),1)
        self.assertTrue((f.covered == f.price_etb.between(f.lower,f.upper)).all())
        for fold,(tr,te) in enumerate(ev.folds(d)):
            self.assertEqual(set(f.loc[f.fold==fold,"id"]),set(d.iloc[te].id))

    def test_development_isolation(self):
        dev, train, test = ev.development_split(self.d)
        saved = pd.read_csv(OUT/"partitions.csv").set_index("id").development_fold
        self.assertEqual(set(saved[saved == -1].index), set(self.d.iloc[test].id))
        for i, (tr, val) in enumerate(ev.folds(dev)):
            self.assertEqual(set(saved[saved == i].index), set(dev.iloc[val].id))
            self.assertTrue(set(dev.group_id).isdisjoint(self.d.iloc[test].group_id))
        with self.assertRaises(ValueError):
            ev.evaluate(self.d, full=False, split=[(train, train[:1])])

    def test_holdout_prices_cannot_change_fit(self):
        _, train, test = ev.development_split(self.d)
        changed = self.d.copy()
        changed.loc[test, "log_price"] += np.log(3)
        changed.loc[test, "price_etb"] *= 3
        args = dict(full=False, split=[(train, test)])
        original, coefficients = ev.evaluate(self.d, **args)
        altered, new_coefficients = ev.evaluate(changed, **args)
        pd.testing.assert_frame_equal(coefficients, new_coefficients)
        np.testing.assert_allclose(original.train_mae_etb, altered.train_mae_etb)
        self.assertTrue((altered.mae_etb > original.mae_etb).all())

    def test_model(self):
        m = json.loads((OUT/"pricing_model.json").read_text())
        x = ev.design(self.d)
        self.assertEqual(list(m["coefficients"]),["Intercept",*x.columns])
        np.testing.assert_allclose(list(m["coefficients"].values()),ev.fit(x,self.d.log_price))
        for p,expected in m["sha256"].items():
            payload = Path(p).read_bytes()
            variants = [payload,payload.replace(b"\r\n",b"\n"),payload.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")]
            self.assertIn(expected,[ev.hashlib.sha256(v).hexdigest() for v in variants])


if __name__ == "__main__":
    unittest.main()
