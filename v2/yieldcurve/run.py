"""Run every v2 analysis and write the tables behind the thesis.

    cd v2 && python -m yieldcurve.run
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import roc_auc_score

from .data import ROOT, build, v1_full
from .models import (LABEL_DELAY, MODELS, block_ci, fast_auc, metrics, shift_p,
                     walk_forward, youden)
from .replicate import grid, ladder, table

OUT = ROOT / "v2/results"
PRIMARY = dict(target="CEPR", spread="S_DEU", h=12)  # horizon from Moneta (2005), not the best scoring
PERIODS = {"1970-2026": (None, None), "1970-1998": (None, "1998-12"),
           "1999-2026": ("1999-01", None), "2006-2026": ("2006-01", None)}


def lagged(df, spread, target, h):
    """Spread now against the state h months later, indexed by the later month."""
    d = pd.DataFrame({"s": -df[spread].shift(h), "y": df[target]}).dropna()
    return d


def spells(flag: pd.Series):
    c = (flag != flag.shift()).cumsum()
    return [(g.index[0], g.index[-1]) for _, g in flag.groupby(c) if g.iloc[0] == 1]


def months(a, b):
    return (b.year - a.year) * 12 + b.month - a.month


def horizon_table(df):
    rows = []
    for t in ("CEPR", "OECD"):
        for s in ("S_DEU", "S_EA"):
            for name, (a, b) in PERIODS.items():
                for h in range(25):
                    d = lagged(df, s, t, h)[a:b]
                    rows.append((t, s, name, h, roc_auc_score(d.y, d.s)))
    return pd.DataFrame(rows, columns=["target", "spread", "period", "h", "auc"])


def inference(df):
    rows = []
    for t in ("CEPR", "OECD"):
        for s in ("S_DEU", "S_EA"):
            for name, (a, b) in PERIODS.items():
                d = lagged(df, s, t, 12)[a:b]
                lo, hi = block_ci(d.y, d.s)
                rows.append((t, s, name, len(d), d.y.mean(), roc_auc_score(d.y, d.s),
                             lo, hi, shift_p(d.y, d.s)))
    return pd.DataFrame(rows, columns=["target", "spread", "period", "n", "base",
                                       "auc", "lo", "hi", "p_shift"])


def era_gap(d, split="1999-01", n=2000, block=36):
    """AUC before the split minus AUC after, each era block-bootstrapped on its own."""
    rng, eras = np.random.default_rng(0), (d[d.index < split], d[d.index >= split])

    def draw(e):
        T = len(e)
        while True:
            i = ((rng.integers(0, T, T // block + 1)[:, None] + np.arange(block)) % T).ravel()[:T]
            y = e.y.to_numpy()[i]
            if 0 < y.sum() < T:
                return fast_auc(y, e.s.to_numpy()[i])
    a, b = (roc_auc_score(e.y, e.s) for e in eras)
    g = np.array([draw(eras[0]) - draw(eras[1]) for _ in range(n)])
    return a, b, a - b, *np.percentile(g, [2.5, 97.5])


def robustness(df):
    """Does the before/after-1999 result depend on one modelling choice?"""
    base = lagged(df, "S_DEU", "CEPR", 12)
    covid = (base.index >= "2020-01") & (base.index <= "2020-06")
    smooth = df.assign(S=df["S_DEU"].rolling(3).mean())
    y = df["CEPR"].dropna()
    ahead = pd.concat([y.shift(-k) for k in range(1, 13)], axis=1).max(axis=1, skipna=False)
    within = pd.DataFrame({"s": -df["S_DEU"], "y": ahead}).dropna()
    # keep only origins that are not already in recession: the question that matters
    fresh = within[y.reindex(within.index) == 0]
    cases = {"Baseline: German spread, 12 months ahead": base,
             "Without the COVID recession": base[~covid],
             "6 months ahead": lagged(df, "S_DEU", "CEPR", 6),
             "18 months ahead": lagged(df, "S_DEU", "CEPR", 18),
             "Three-month average spread": lagged(smooth, "S", "CEPR", 12),
             "Recession at any time in the next 12 months": within,
             "Same, only months not already in recession": fresh,
             "Euro-area spread": lagged(df, "S_EA", "CEPR", 12),
             "French spread": lagged(df, "S_FRA", "CEPR", 12),
             "OECD growth slowdowns": lagged(df, "S_DEU", "OECD", 12)}
    return pd.DataFrame([(k, *era_gap(d)) for k, d in cases.items()],
                        columns=["case", "auc_before", "auc_since", "gap", "lo", "hi"])


def one(df, features, target, h, model, last=None):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p = walk_forward(df, features, target, h, model, last=last)
    r = metrics(p, model in ("Logit", "Probit"))
    r["auc_lo"], r["auc_hi"] = block_ci(p["actual"], p["score"])
    return dict(target=target, features="+".join(features), h=h, model=model,
                last=last or "", **r), p


def frozen(df):
    """The question v1.0 left open: train on what was known in January 2018, then wait."""
    rows, series = [], []
    origin = pd.Timestamp("2018-01")
    for model in MODELS:
        d = pd.DataFrame({"x": df["S_DEU"], "y": df["CEPR"].shift(-12)}).dropna()
        when = d.index + pd.DateOffset(months=12)
        tr = d[when <= origin - pd.DateOffset(months=LABEL_DELAY)]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = MODELS[model]().fit(tr[["x"]].to_numpy(), tr["y"].to_numpy(int))
        thr = 0 if model == "Inversion rule" else youden(tr["y"], m.score(tr[["x"]].to_numpy()))
        te = d[d.index >= origin]
        s = m.score(te[["x"]].to_numpy())
        w = (s > 0) if model == "Inversion rule" else (s >= thr)
        y = te["y"].to_numpy(int)
        rows.append((model, len(te), int(y.sum()), int(w.sum()), int((w & (y == 1)).sum()),
                     int((w & (y == 0)).sum()), roc_auc_score(y, s)))
        for t, si, wi, yi in zip(te.index, s, w, y):
            series.append((model, t + pd.DateOffset(months=12), si, thr, int(wi), yi))
    return (pd.DataFrame(rows, columns=["model", "months", "recession_months", "warnings",
                                        "hits", "false_alarms", "auc"]),
            pd.DataFrame(series, columns=["model", "month", "score", "threshold", "warn",
                                          "actual"]))


def episodes(df):
    """Every German inversion of three months or more, and what came next."""
    inv = spells((df["S_DEU"] < 0).astype(int))
    rec = spells(df["CEPR"].dropna().astype(int))
    merged = []
    for a, b in inv:  # join episodes less than 12 months apart
        if merged and months(merged[-1][1], a) < 12:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    rows = []
    for a, b in merged:
        n = int((df.loc[a:b, "S_DEU"] < 0).sum())
        if n < 3:
            continue
        nxt = [r for r in rec if r[1] >= a and months(a, r[0]) <= 36]
        rows.append((f"{a:%Y-%m}", f"{b:%Y-%m}", n, df.loc[a:b, "S_DEU"].min(),
                     f"{nxt[0][0]:%Y-%m}" if nxt else "none",
                     months(a, nxt[0][0]) if nxt else np.nan))
    return pd.DataFrame(rows, columns=["first", "last", "months_inverted", "deepest",
                                       "next_recession", "lead_months"])


def value_table(preds):
    """Is acting on the warning cheaper than always or never acting?

    A missed recession month costs `ratio`, a false alarm costs 1. Value is 1 for
    a perfect forecast and 0 for the better of the two blanket policies.
    """
    rows = []
    for m, p in preds.items():
        for name, start in (("1990-2026", "1990-01"), ("1999-2026", "1999-01")):
            q = p[p["month"] >= start]
            y, w = q["actual"] == 1, q["warn"] == 1
            for ratio in (1, 2, 5, 10, 20):
                cost = ratio * (y & ~w).sum() + (~y & w).sum()
                blanket = min(ratio * y.sum(), (~y).sum())
                rows.append((m, name, ratio, 1 - cost / blanket))
    return pd.DataFrame(rows, columns=["model", "period", "ratio", "value"])


def live(df):
    """A dated forecast that later data can prove wrong."""
    d = pd.DataFrame({"x": df["S_DEU"], "y": df["CEPR"].shift(-12)}).dropna()
    now = df["S_DEU"].last_valid_index()
    tr = d[d.index + pd.DateOffset(months=12) <= now - pd.DateOffset(months=LABEL_DELAY)]
    m = MODELS["Logit"]().fit(tr[["x"]].to_numpy(), tr["y"].to_numpy(int))
    p = float(m.score(np.array([[df["S_DEU"][now]]]))[0])
    thr = float(youden(tr["y"], m.score(tr[["x"]].to_numpy())))
    return dict(made_on="2026-12-30", spread_month=f"{now:%Y-%m}",
                spread=round(float(df["S_DEU"][now]), 2),
                forecast_month=f"{now + pd.DateOffset(months=12):%Y-%m}",
                event="CEPR-EABCN euro-area recession month", model="Logit",
                probability=round(p, 3), warning_level=round(thr, 3), warning=p >= thr)


def auc_gap(a, b, block=36, n=2000):
    """Walk-forward AUC of model a minus model b, with a paired block bootstrap."""
    rng, y = np.random.default_rng(0), a["actual"].to_numpy()
    sa, sb, T, g = a["score"].to_numpy(), b["score"].to_numpy(), len(a), []
    for _ in range(n):
        i = ((rng.integers(0, T, T // block + 1)[:, None] + np.arange(block)) % T).ravel()[:T]
        if 0 < y[i].sum() < T:
            g.append(fast_auc(y[i], sa[i]) - fast_auc(y[i], sb[i]))
    return [roc_auc_score(y, sa) - roc_auc_score(y, sb), *np.percentile(g, [2.5, 97.5])]


def main():
    OUT.mkdir(exist_ok=True)
    df = build()
    df.round(4).to_csv(ROOT / "v2/data/dataset.csv")
    tabs = {"replication": table(), "ladder": ladder(), "horizons": horizon_table(df),
            "inference": inference(df), "episodes": episodes(df),
            "grid": grid(), "robustness": robustness(df)}
    jobs = [([s], t, h, m, None) for t in ("CEPR", "OECD") for s in ("S_DEU", "S_EA")
            for h in (6, 12) for m in MODELS]
    jobs += [(f, "CEPR", 12, m, "2017-10") for f in (["S_DEU"], ["S_DEU", "G_DEU"])
             for m in ("SVM", "Logit")]
    res = Parallel(n_jobs=-1)(delayed(one)(df, *j) for j in jobs)
    tabs["walkforward"] = pd.DataFrame([r for r, _ in res])
    preds = {(j[1], "+".join(j[0]), j[2], j[3], j[4]): p for j, (_, p) in zip(jobs, res)}
    main_ = {m: preds["CEPR", "S_DEU", 12, m, None] for m in MODELS}
    tabs["predictions"] = pd.concat([p.assign(model=m) for m, p in main_.items()])
    tabs["value"] = value_table(main_)
    tabs["frozen"], tabs["frozen_series"] = frozen(df)
    for k, v in tabs.items():
        v.round(4).to_csv(OUT / f"{k}.csv", index=False)
    v = v1_full()["Recession"]
    same = {m: bool((main_[m]["warn"].to_numpy() == main_["Logit"]["warn"].to_numpy()).all())
            for m in ("SVM", "Probit")}
    facts = dict(primary=PRIMARY, same_warnings_as_logit=same,
                 svm_minus_logit=auc_gap(main_["SVM"], main_["Logit"]),
                 svm_minus_inversion=auc_gap(main_["SVM"], main_["Inversion rule"]),
                 oecd_vintage_changed_months=int((v != df["OECD"].reindex(v.index)).sum()),
                 cepr_share=float(df["CEPR"].mean()), oecd_share_v1=float(v.mean()),
                 last_spread=[f"{df.index[-1]:%Y-%m}", float(df["S_DEU"].iloc[-1])])
    (OUT / "facts.json").write_text(json.dumps(facts, indent=1))
    (OUT / "live.json").write_text(json.dumps(live(df), indent=1))
    pd.set_option("display.width", 250, "display.max_columns", 30)
    for k in ("ladder", "inference", "robustness", "walkforward", "frozen", "episodes"):
        print(f"\n== {k}\n", tabs[k].round(2).to_string())
    print(json.dumps(facts))


if __name__ == "__main__":
    main()
