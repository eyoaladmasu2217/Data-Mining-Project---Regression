"""Supplementary audits on the fixed study data."""
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_fscore_support

from evaluation import design, fit, OUT, READY, SOURCE


def review(d):
    labels = pd.read_csv("text_review.csv").set_index("id")
    pred = d.set_index("id").loc[labels.index, labels.columns]
    values = precision_recall_fscore_support(labels,pred,average=None,zero_division=0)
    table = pd.DataFrame(values,index=["precision","recall","f1","positives"],columns=pred.columns).T
    table.to_csv(OUT/"text_review_scores.csv")
    print(table)


def bootstrap(d, draws=500):
    rng = np.random.default_rng(42)
    rows = []
    for region, g in d.groupby("region"):
        x = design(g).drop(columns="Yeka")
        blocks = list(g.groupby("group_id").indices.values())
        matrix, y = x.to_numpy(), g.log_price.to_numpy()
        samples = []
        for _ in range(draws):
            ix = np.concatenate([blocks[i] for i in rng.integers(len(blocks),size=len(blocks))])
            b = fit(matrix[ix],y[ix])[1:]
            b[np.ptp(matrix[ix],axis=0)==0] = np.nan
            samples.append(b)
        for k,name in enumerate(x):
            values = np.array(samples)[:,k]
            lo,med,hi = np.nanquantile(values,[.025,.5,.975])
            rows.append([region,name,np.isfinite(values).sum(),lo,med,hi])
    pd.DataFrame(rows,columns=["region","term","estimable_draws","low","median","high"]).to_csv(
        OUT/"regional_bootstrap.csv",index=False)


def privacy_scan():
    # Count patterns independently of the primary masker without printing source text.
    raw = pd.read_csv(SOURCE)
    for col in ["title","details_text","url"]:
        text = raw[col].fillna("")
        possible = text.str.contains(r"(?<!\d)(?:\+?251|0)?[. ()-]*[79](?:[. ()-]*\d){8}(?!\d)")
        mail = text.str.contains(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
        print(col, "possible phone patterns", int(possible.sum()), "email patterns", int(mail.sum()))


if __name__ == "__main__":
    data = pd.read_csv(READY)
    review(data)
    bootstrap(data)
    privacy_scan()
