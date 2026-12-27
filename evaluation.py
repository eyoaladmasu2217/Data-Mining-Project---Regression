"""Grouped internal validation. All price predictions are geometric-scale estimates."""
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import sklearn
import statsmodels
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.metrics import r2_score
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor

from cleaned_and_audited import FEATURES, RULES, OUT, READY, CACHE, SOURCE, cohort

SEED = 42
TYPES = ["Developer", "Owner", "Unknown"]
REGIONS = ["Bole", "Yeka"]
METHOD = "Pooled + region"


def design(d):
    x = d[FEATURES].copy()
    for name in TYPES:
        x[name] = d.lister_type.eq(name).astype(int)
    return x.assign(Yeka=d.region.eq("Yeka").astype(int))


def folds(d, grouped=True):
    if grouped:
        cv = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
        for tr, te in cv.split(d, d.region, d.group_id):
            assert set(d.group_id.iloc[tr]).isdisjoint(d.group_id.iloc[te])
            yield tr, te
    else:
        yield from StratifiedKFold(5, shuffle=True, random_state=SEED).split(d, d.region)


def fit(x, y):
    return np.linalg.lstsq(np.c_[np.ones(len(x)), x], y, rcond=None)[0]


def predict(x, beta):
    return beta[0] + x @ beta[1:]


def metrics(y, p):
    actual, est = np.exp(y), np.exp(p)
    err = abs(est - actual)
    pct = err / actual
    return dict(log_r2=r2_score(y, p), price_r2=r2_score(actual, est),
                rmse_log=np.mean((y-p)**2)**.5, rmse_etb=np.mean(err**2)**.5,
                mae_etb=err.mean(), median_ae_etb=np.median(err),
                median_ape=100*np.median(pct),
                **{f"within_{k}": np.mean(pct <= k/100) for k in (10,20,30)})


def comparison_models():
    return {
        "Ridge": make_pipeline(StandardScaler(), Ridge(alpha=10)),
        "Random forest": RandomForestRegressor(n_estimators=100, min_samples_leaf=5, random_state=SEED),
        "Gradient boosting": GradientBoostingRegressor(max_depth=2, random_state=SEED),
    }


def evaluate(d, full=True, grouped=True, split=None, no_photo=False):
    frame = design(d)
    if no_photo:
        frame = frame.drop(columns="photo_count")
    x, y = frame.to_numpy(float), d.log_price.to_numpy()
    variants = {METHOD:x}
    if full:
        variants.update({"Area":x[:,[0,-1]], "Structure":x[:,[0,1,2,-1]],
                         "Separate (full interactions)":np.c_[x,x[:,:-1]*x[:,[-1]]],
                         "No photos":frame.drop(columns="photo_count").to_numpy(float),
                         "Curvature":np.c_[x,x[:,[0,1,2,5]]**2,x[:,0]*x[:,3]]})
    rows, stability = [], []
    for fold, (tr, te) in enumerate(split if split is not None else folds(d, grouped)):
        if np.intersect1d(tr, te).size or (grouped and
                not set(d.group_id.iloc[tr]).isdisjoint(d.group_id.iloc[te])):
            raise ValueError("Training and scoring partitions overlap")
        estimates = {}
        for name, a in variants.items():
            beta = fit(a[tr], y[tr])
            estimates[name] = predict(a, beta)
            if name == METHOD:
                stability.append(dict(fold=fold, **dict(zip(frame.columns,beta[1:]))))
        if full:
            estimates["Regional median"] = np.array([np.median(y[tr][x[tr,-1]==r]) for r in (0,1)])[x[:,-1].astype(int)]
            for name, model in comparison_models().items():
                estimates[name] = model.fit(x[tr],y[tr]).predict(x)
        for region in REGIONS:
            a = tr[d.region.iloc[tr].eq(region).to_numpy()]
            b = te[d.region.iloc[te].eq(region).to_numpy()]
            for name, p in estimates.items():
                training = metrics(y[a],p[a])
                validation = metrics(y[b],p[b])
                rows.append(dict(region=region,model=name,fold=fold,n=len(b),
                                 train_log_r2=training["log_r2"], **validation,
                                 train_mae_etb=training["mae_etb"], train_rmse_etb=training["rmse_etb"],
                                 log_r2_gap=training["log_r2"]-validation["log_r2"],
                                 mae_gap_etb=validation["mae_etb"]-training["mae_etb"]))
    return pd.DataFrame(rows), pd.DataFrame(stability)


def sensitivity(pool):
    photos = pd.read_csv(CACHE)
    rows = []
    for name, options in [
        ("primary",{}),("wider",dict(unit=[20000,500000],price=[500000,750000000])),
        ("narrower",dict(unit=[60000,250000],price=[3000000,150000000])),
        ("broad key",dict(mode="broad")),("no removal",dict(mode="none"))]:
        d, _, kept = cohort(pool,photos,**options)
        variants = [(name,d,False)]
        if name == "primary":
            variants += [("linked without photos",d,True),("all without photos",kept,True)]
        for label, sub, omit in variants:
            cv,_ = evaluate(sub,full=False,no_photo=omit)
            x = design(sub)
            if omit:
                x = x.drop(columns="photo_count")
            b = fit(x,sub.log_price)
            for region,g in cv.groupby("region"):
                rows.append(dict(scenario=label,region=region,n=g.n.sum(),log_r2=g.log_r2.mean(),
                                 mae_etb=g.mae_etb.mean(),**dict(zip(x.columns,b[1:]))))
    result = pd.DataFrame(rows)
    result.to_csv(OUT/"sensitivity.csv",index=False)
    return result


def development_split(d):
    train, test = next(folds(d))
    dev = d.iloc[train].reset_index(drop=True)
    return dev, train, test


def benchmark(d):
    dev, train, test = development_split(d)
    splits = list(folds(dev))
    scores, _ = evaluate(dev, split=splits)
    scores.to_csv(OUT/"development_folds.csv",index=False)
    scores.groupby(["region","model"]).mean(numeric_only=True).drop(
        columns=["fold","n"]).to_csv(OUT/"development_comparison.csv")
    assignments = np.full(len(d), -1)
    for i, (_, val) in enumerate(splits):
        assignments[train[val]] = i
    pd.DataFrame(dict(id=d.id, development_fold=assignments)).to_csv(OUT/"partitions.csv", index=False)
    protocol = dict(seed=SEED, splitter="StratifiedGroupKFold", folds=len(splits),
        shuffle=True, strata="region", group="group_id", holdout_code=-1,
        development_rows=len(dev), holdout_rows=len(test), fixed_model=METHOD,
        target="log_price", columns=list(design(dev)), solver="numpy.linalg.lstsq with intercept, rcond=None",
        preprocessing="cleaned_and_audited.py and design(), Ridge scaler fitted within each training fold",
        rules=RULES, sklearn=sklearn.__version__,
        comparison_parameters={k:m.get_params() for k,m in comparison_models().items()})
    (OUT/"validation_protocol.json").write_text(json.dumps(protocol, indent=2, default=str), encoding="utf8")
    # Only the fixed specification is scored here. Later rotating CV is descriptive.
    holdout, _ = evaluate(d,full=False,split=[(train,test)])
    holdout.to_csv(OUT/"holdout.csv",index=False)
    cv, stability = evaluate(d)
    random, _ = evaluate(d,full=False,grouped=False)
    random["model"] = "Pooled random rows"
    cv = pd.concat([cv,random])
    cv.to_csv(OUT/"fold_scores.csv",index=False)
    stability.to_csv(OUT/"coefficient_stability.csv", index=False)
    means = cv.groupby(["region","model"]).mean(numeric_only=True).drop(columns=["fold","n"])
    means["sd_log_r2"] = cv.groupby(["region","model"]).log_r2.std()
    means.to_csv(OUT/"model_performance.csv")
    return means


def calibrate(d):
    """Inner grouped predictions set three regional widths without outer test labels."""
    x, y = design(d).to_numpy(float), d.log_price.to_numpy()
    pred = np.zeros(len(y))
    for tr, te in folds(d):
        pred[te] = predict(x[te],fit(x[tr],y[tr]))
    bands = {}
    for r in REGIONS:
        ix = d.region.eq(r).to_numpy()
        cuts = np.quantile(pred[ix],[1/3,2/3])
        bins = np.searchsorted(cuts,pred[ix],side="right")
        errors = abs(y[ix]-pred[ix])
        widths = [float(np.quantile(errors[bins==k],.8,method="higher")) for k in range(3)]
        bands[r] = dict(cuts=cuts.tolist(),widths=widths,sd=float(np.std(y[ix]-pred[ix],ddof=1)))
    return bands


def flags(d):
    x, y = design(d).to_numpy(float), d.log_price.to_numpy()
    rows = []
    for fold,(tr,te) in enumerate(folds(d)):
        bands = calibrate(d.iloc[tr])
        for r,b in bands.items():
            ix = te[d.region.iloc[te].eq(r).to_numpy()]
            p = predict(x[ix],fit(x[tr],y[tr]))
            level = np.searchsorted(b["cuts"],p,side="right")
            w = np.take(b["widths"],level)
            diff = y[ix]-p
            z = diff/b["sd"]
            rows.append(d.iloc[ix].assign(fold=fold,level=level+1,predicted_price=np.exp(p),
                lower=np.exp(p-w),upper=np.exp(p+w),z=z,covered=abs(diff)<=w,
                old_rule_covered=abs(z)<=1.281551566,
                flag=np.select([abs(z)>3,diff>w,diff< -w],["check","above","below"],default="within")))
    f = pd.concat(rows).sort_index()
    f.to_csv(OUT/"listing_price_flags.csv",index=False)
    summaries = []
    f["size"] = pd.cut(f.area_sqm,[0,100,200,600])
    f["overall"] = "all"
    for col in ["overall","level","size","furnishing","property_type"]:
        for (r,key),g in f.groupby(["region",col],observed=True):
            summaries.append(dict(region=r,dimension=col,category=str(key),n=len(g),
                coverage=g.covered.mean(),fixed=g.old_rule_covered.mean(),
                **metrics(g.log_price.to_numpy(),np.log(g.predicted_price.to_numpy()))))
    pd.DataFrame(summaries).to_csv(OUT/"coverage.csv",index=False)
    return f


def export(d, f):
    x = design(d)
    beta = fit(x,d.log_price)
    cv = pd.read_csv(OUT/"model_performance.csv")
    bands = calibrate(d)
    model = dict(version=2,period="December 2026",method=METHOD,seed=SEED,
        validation="5 grouped folds, regional error tertiles",python=platform.python_version(),
        libraries=dict(sklearn=sklearn.__version__,statsmodels=statsmodels.__version__,
                       numpy=np.__version__,pandas=pd.__version__),
        sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in
                [READY,SOURCE,CACHE,"cleaned_and_audited.py","evaluation.py","uv.lock"]},
        rules=RULES,check_z=3,coefficients=dict(zip(["Intercept",*x.columns],beta)),
        regions=bands,examples=[])
    for r,g in d.groupby("region"):
        score = cv[(cv.region==r)&(cv.model==METHOD)].iloc[0]
        bands[r].update(n=len(g), r2=score.log_r2, mape=score.median_ape,
            coverage=f.loc[f.region==r,"covered"].mean(),
            ranges={k:[float(g[k].min()),float(g[k].max())] for k in
                    ["area_sqm","bedrooms","bathrooms","photo_count"]},
            support={f"{int(b)}-{int(t)}-{int(a)}":len(part) for (b,t,a),part in
                     g.groupby(["bedrooms","is_penthouse_duplex",g.area_sqm//50])})
    for _,g in d.groupby(["region","furnishing","lister_type"]):
        i = g.index[0]
        row = d.loc[i]
        model["examples"].append(dict(region=row.region,price=int(row.price_etb),
            furnishing=row.furnishing,lister_type=row.lister_type,
            area_sqm=float(row.area_sqm),bedrooms=int(row.bedrooms),bathrooms=int(row.bathrooms),
            photo_count=int(row.photo_count),offplan=bool(row.mentions_offplan),
            payment=bool(row.mentions_payment),penthouse=bool(row.is_penthouse_duplex),
            title_deed=bool(row.has_title_deed),amenity=bool(row.mentions_amenity),
            expected=float(np.exp(predict(x.iloc[[i]].to_numpy(),beta)[0]))))
    (OUT/"pricing_model.json").write_text(json.dumps(model,indent=2,allow_nan=False),encoding="utf8")
    return model
