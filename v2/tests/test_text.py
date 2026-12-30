"""Every number the thesis text leans on, recomputed from the results files."""
import json
from pathlib import Path

import pandas as pd

V2 = Path(__file__).resolve().parents[1]
TEXT = " ".join((V2 / "thesis/thesis.typ").read_text().split())


def r(name):
    return pd.read_csv(V2 / f"results/{name}.csv")


def says(s):
    assert s in TEXT, s


def test_audit_numbers():
    lad = r("ladder").set_index("step")["f1_weighted"].round(2)
    says(f"GDP growth on its own scores {lad['GDP growth only, no yield curve']:.2f}; the yield "
         f"curve on its own scores {lad['Yield curve only, same month']:.2f}, against "
         f"{lad.iloc[6]:.2f}")
    says("$gamma = 0.1$, which score 0.73")
    assert lad["Same model, grid search's own choice"] == 0.73
    assert lad["Same model, settings as printed"] == 0.71
    g = r("grid").groupby("inputs")["f1_weighted"].median().round(2)
    says(f"the median score is {g['GDP growth only']:.2f} with GDP growth alone, "
         f"{g['Spread and GDP growth']:.2f} with both inputs and "
         f"{g['Spread only, same month']:.2f} with the spread alone")


def test_eras():
    i = r("inference").query("target=='CEPR' and spread=='S_DEU'").set_index("period").round(2)
    a, b = i.loc["1970-1998"], i.loc["1999-2026"]
    says(f"Until 1998 the AUC is {a.auc:.2f}. Since the launch of the euro it is {b.auc:.2f}, "
         f"with an interval from {b.lo:.2f} to {b.hi:.2f} and a $p$‑value of {b.p_shift:.2f}")
    rb = r("robustness")
    assert len(rb) == 10 and (rb.gap > 0).all() and (rb.lo > 0).sum() == 1 and rb.lo[0] > 0


def test_real_time():
    p = r("predictions")
    lo = p[p.model == "Logit"].reset_index(drop=True)
    assert len(lo) == 438
    top = lo.loc[lo.score.idxmax()]
    assert (top.month[:7], round(top.score, 2), top.actual) == ("2024-12", 0.56, 0)
    late = lo[lo.month >= "1999"]
    hits = late[(late.warn == 1) & (late.actual == 1)]
    assert (late.warn.sum(), len(hits)) == (45, 11)
    assert hits.month.between("2008-04", "2009-06-30").all()
    says("Since 1999 they have issued 45 monthly warnings. Eleven were right, all in 2008–09")
    for start, end, n, w in (("1992-04", "1993-09", 18, 18), ("2008-04", "2009-06", 15, 11),
                             ("2011-10", "2013-03", 18, 0), ("2020-01", "2020-06", 6, 0)):
        q = lo[(lo.month.str[:7] >= start) & (lo.month.str[:7] <= end)]
        assert (len(q), q.warn.sum()) == (n, w)
    fx = json.loads((V2 / "results/facts.json").read_text())
    assert all(fx["same_warnings_as_logit"].values())
    assert [round(v, 2) for v in fx["svm_minus_logit"][1:]] == [-0.16, 0.11]


def test_frozen():
    f = r("frozen").set_index("model")
    assert (f.loc["SVM", "warnings"], f.loc["SVM", "hits"], f.loc["SVM", "months"]) == (25, 0, 90)
    s = r("frozen_series").query("model=='Logit' and warn==1")
    assert s.month.str[:4].isin(["2024", "2025"]).sum() == 23
    says("The 25 false alarms, 23 of them for 2024 and 2025")


def test_value():
    v = r("value").query("model=='Logit' and period=='1999-2026'")["value"]
    says(f"Since 1999 the best value in the table is {v.max():.2f}")


def test_era_models_and_live_forecast():
    import math
    from yieldcurve.build import page_data
    lg = page_data()["logit"]
    p = {k: 1 / (1 + math.exp(-(a + b * -1.8))) for k, (a, b) in lg.items()}
    says(f"recession probability of {p['before']:.0%}, while one fitted to 1999–2026 gives "
         f"{p['since']:.0%}")
    live = json.loads((V2 / "results/live.json").read_text())
    says(f"gives a probability of {live['probability']:.0%} that November 2027")
    says(f"below its warning level of {live['warning_level']:.0%}")


def test_second_opinion():
    c = r("rule_check").set_index("rule").round(2)
    assert (c.recall["Rule, Germany"], c.recall["Rule, euro area"]) == (0.75, 0.90)
    assert c.precision[["Rule, Germany", "Rule, euro area"]].between(.58, .62).all()
    e = r("german_end_dates").set_index("end")
    assert e.right.tolist() == [0, 2, 8, 14] and (e.warnings == 26).all()
    says("Between none and 14 of the 26 disputed warning months fall inside it")
    assert e.auc_since.round(2).tolist()[:2] == [0.61, 0.61] and round(e.auc_since.iloc[-1], 2) == 0.69
    so = r("second_opinion").set_index(["definition", "period"]).auc.round(2)
    assert so["GCEE", "1970-1998"] == 0.89
    v = r("warnings_verdict").verdict.value_counts()
    says(f"Of the 45 warnings since 1999, {v['confirmed']} are confirmed by the euro-area "
         f"committee, {v['disputed']} are disputed")
    says(f"and {v['no support']} have no support")
    w = r("warnings_judged").query("definition=='GCEE' and block=='All since 1999'").iloc[0]
    says(f"the model missed {w.missed} of {w.downturn_months} recession months since 1999")
    g = r("german_recessions").set_index("start")
    assert g.months["2001-03"] == 28 and g.months_warned["2001-03"] == 0


def test_signals_in_the_disputed_period():
    s = pd.read_csv(V2 / "results/signals.csv", index_col=0, parse_dates=True)
    assert s.DEU_industry["2023-06":"2025-06"].min() == 1
    assert s.EA_count["2022":"2025"].max() == 1
    assert not (s.DEU_count["2024"] >= 2).any() and (s.DEU_count["2025"] >= 2).sum() == 5
    assert s.index[(s.warned == 1) & (s.index >= "2022")].strftime("%Y-%m").tolist()[0::25] == [
        "2023-11", "2025-12"]
    ip = pd.read_csv(V2 / "data/raw/OECD_IP_DEU.csv", index_col=0, parse_dates=True).iloc[:, 0]
    a = ip.rolling(3).mean()
    assert round(100 * a["2024-12-01"] / a["2022-09-01"]) == 92


def test_value_on_german_dates():
    s = pd.read_csv(V2 / "results/signals.csv", index_col=0, parse_dates=True)["1999":"2025"]
    w, y = s.warned == 1, s.GCEE == 1
    value = {k: 1 - (k * (y & ~w).sum() + (~y & w).sum()) / min(k * y.sum(), (~y).sum())
             for k in (1, 2, 5, 10, 20)}
    assert max(value, key=value.get) == 2 and round(value[2], 2) == 0.17
