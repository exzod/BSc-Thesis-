"""Was a "false alarm" really false? A second opinion on the recession dates.

Committees judge, disagree and revise. This module asks what the hard data say,
with a rule that was fixed and committed before any result was computed.

THE RULE (applied to every month, not only to the disputed ones)
  Three signals, one each for output, industry and work:
  1. Output:   the month lies in a run of two or more consecutive quarters of
               falling real GDP.
  2. Industry: industrial production, three-month average, is below its level a
               year earlier.
  3. Work:     the unemployment rate, three-month average, is at least 0.5 points
               above its low of the previous twelve months (Sahm, 2019).
  A month is a DOWNTURN if at least two of the three agree, and a STRICT
  downturn if all three do. No threshold was tuned.

THE COMMITTEES
  CEPR-EABCN dates the euro area, the German Council of Economic Experts (GCEE)
  dates Germany. The GCEE puts the last peak in September 2022 and calls 2023 and
  2024 recession years, but has not dated the trough. The baseline ends that
  recession in December 2024; other end dates are reported. Months after December
  2025 are left unlabelled for Germany.

WHAT WOULD COUNT AGAINST THE CURVE is recorded in the same way: downturns that it
did not announce are misses, also when no committee dated them.
"""
from __future__ import annotations

import pandas as pd

from .data import fred

# GCEE, "Business Cycle Reference Dates" (BusinessCycleData.xlsx, downloaded
# December 2026) and Annual Report 2025/26, Chapter 1, Box 5: (peak, trough).
GCEE = [("1974-01", "1975-07"), ("1980-01", "1982-11"), ("1992-02", "1993-07"),
        ("2001-02", "2003-06"), ("2008-01", "2009-04"), ("2020-02", "2020-04"),
        ("2022-09", "2024-12")]  # last end date: assumption, see above
GCEE_LAST = "2025-12"
START = {"DEU": "1971-01", "EA": "1996-01"}  # first month with all three signals


def gcee(index, end="2024-12"):
    """1 from the month after the peak through the trough."""
    r = pd.Series(0.0, index=index)
    for peak, trough in GCEE[:-1] + [("2022-09", end)]:
        r[(index > pd.Timestamp(peak)) & (index <= pd.Timestamp(trough))] = 1
    return r.where(index <= GCEE_LAST)


def falling_run(growth, index):
    """1 in quarters that belong to at least two consecutive quarterly falls."""
    neg = growth < 0
    run = neg & (neg.shift(1, fill_value=False) | neg.shift(-1, fill_value=False))
    m = run.astype(float).reindex(index, method="ffill")
    return m.where(index <= growth.index[-1] + pd.DateOffset(months=2))


def sahm(rate):
    a = rate.rolling(3).mean()
    return a - a.shift(1).rolling(12).min()


def signals(area, index):
    if area == "DEU":
        growth = fred("NAEXKP01DEQ657S").dropna()
        ip = fred("OECD_IP_DEU")
        new, old = fred("LRHUTTTTDEM156S"), fred("LMUNRRTTDEM156S")
    else:
        growth = fred("CLVMNACSCAB1GQEA19").pct_change().dropna()
        ip = fred("OECD_IP_EA20")
        new, old = fred("ECB_UNEMP_EA"), fred("LRHUTTTTEZM156S")
    # join the gaps, not the levels, so the change of series creates no jump
    gap = sahm(new).combine_first(sahm(old))
    a = ip.rolling(3).mean()
    yoy = a / a.shift(12) - 1
    out = pd.DataFrame({
        "output": falling_run(growth, index),
        "industry": (yoy < 0).astype(float).where(yoy.notna()).reindex(index),
        "work": (gap.round(6) >= .5).astype(float).where(gap.notna()).reindex(index)})
    out = out[out.index >= START[area]].dropna()
    out["count"] = out.sum(axis=1)
    return out.reindex(index)


# ---------------------------------------------------------------- results
# Added after the rule above was committed. The rule itself is unchanged.
ENDS = [("2023-06", "Last of three falling quarters, GDP data of August 2026"),
        ("2023-12", "Lowest level of GDP, data of late 2026"),
        ("2024-06", "Last falling quarter, GDP data of 2025"),
        ("2024-12", "Council's wording: recession in 2023 and 2024")]


def downturn(area, index, k=2):
    n = signals(area, index)["count"]
    return (n >= k).astype(float).where(n.notna())


def main():
    import warnings

    import numpy as np

    from .data import ROOT, build
    from .models import block_ci, fast_auc, shift_p, walk_forward
    from .run import lagged, months, spells

    out = ROOT / "v2/results"
    df = build()
    ix = df.index
    lab = {"CEPR": df["CEPR"], "GCEE": gcee(ix), "Rule, Germany": downturn("DEU", ix),
           "Rule, euro area": downturn("EA", ix),
           "Strict rule, Germany": downturn("DEU", ix, 3),
           "Strict rule, euro area": downturn("EA", ix, 3)}

    # 1. does the rule itself agree with the committees, before the disputed episode?
    rows = []
    for name, ref in (("Rule, Germany", "GCEE"), ("Strict rule, Germany", "GCEE"),
                      ("Rule, euro area", "CEPR"), ("Strict rule, euro area", "CEPR")):
        j = pd.concat([lab[name], lab[ref]], axis=1).dropna()[:"2022-09"]
        s, r = j.iloc[:, 0] == 1, j.iloc[:, 1] == 1
        rows.append((name, ref, len(j), s.mean(), r.mean(), s[r].mean(), r[s].mean()))
    pd.DataFrame(rows, columns=["rule", "committee", "months", "flagged", "base", "recall",
                                "precision"]).round(4).to_csv(out / "rule_check.csv", index=False)

    # 2. ranking ability of the German spread under each definition
    rows = []
    for name, y in lab.items():
        d = lagged(df.assign(T=y), "S_DEU", "T", 12)
        for period, e in (("1970-1998", d[:"1998"]), ("1999-2026", d["1999":])):
            if e.y.sum() < 12 or (name.endswith("euro area") and period == "1970-1998"):
                continue  # too few downturn months, or signals start in 1996
            lo, hi = block_ci(e.y, e.s)
            rows.append((name, period, len(e), int(e.y.sum()), fast_auc(e.y, e.s), lo, hi,
                         shift_p(e.y, e.s)))
    pd.DataFrame(rows, columns=["definition", "period", "n", "downturn_months", "auc", "lo",
                                "hi", "p_shift"]).round(4).to_csv(
        out / "second_opinion.csv", index=False)

    # 3. the warnings of the real-time logit, unchanged, judged by each definition
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p = walk_forward(df, ["S_DEU"], "CEPR", 12, "Logit").set_index("month")
    w = p["warn"]["1999":]
    blocks = {"2008-09": ("2008-01", "2009-12"), "2020-21": ("2020-01", "2021-12"),
              "2023-25": ("2023-01", "2025-12"), "All since 1999": ("1999-01", "2026-06")}
    rows = []
    for name, y in lab.items():
        for b, (a, z) in blocks.items():
            q = y.reindex(w.index)[a:z]
            rows.append((name, b, int(w[a:z].sum()), int(q[w[a:z] == 1].sum()),
                         int(q.sum()), int(q[w[a:z] == 0].sum())))
    pd.DataFrame(rows, columns=["definition", "block", "warnings", "right",
                                "downturn_months", "missed"]).to_csv(
        out / "warnings_judged.csv", index=False)

    # each warning since 1999: confirmed by CEPR, disputed (the German council or the
    # rule says downturn), or without any support
    y = pd.DataFrame(lab).reindex(w.index)[w == 1] == 1
    confirmed = y["CEPR"]
    disputed = ~confirmed & y[["GCEE", "Rule, Germany", "Rule, euro area"]].any(axis=1)
    kind = pd.Series("no support", index=y.index).mask(disputed, "disputed").mask(
        confirmed, "confirmed").rename("verdict")
    kind.to_csv(out / "warnings_verdict.csv")

    # how often do German and euro-area recessions coincide?
    j = pd.concat([lab["GCEE"], lab["CEPR"]], axis=1).dropna() == 1
    rows = [(n, int(e.iloc[:, 0].sum()), int(e.iloc[:, 1].sum()), int(e.all(axis=1).sum()),
             e.all(axis=1).sum() / e.any(axis=1).sum())
            for n, e in (("1970-1998", j[:"1998"]), ("1999-2025", j["1999":]))]
    pd.DataFrame(rows, columns=["period", "german", "euro_area", "both", "overlap"]).round(
        4).to_csv(out / "overlap.csv", index=False)

    # 4. how much hangs on the undated end of the German recession
    fz = pd.read_csv(out / "frozen_series.csv", parse_dates=["month"])
    fz = fz[(fz.model == "Logit") & (fz.warn == 1)]["month"]
    late, rows = w["2023":"2025"], []
    for end, why in ENDS:
        y = gcee(ix, end)
        d = lagged(df.assign(T=y), "S_DEU", "T", 12)["1999":]
        lo, hi = block_ci(d.y, d.s)
        rows.append((end, why, int(late.sum()), int(y.reindex(late.index)[late == 1].sum()),
                     len(fz), int(y.reindex(fz).sum()),
                     fast_auc(d.y, d.s), lo, hi, shift_p(d.y, d.s)))
    pd.DataFrame(rows, columns=["end", "reason", "warnings", "right", "frozen_warnings",
                                "frozen_right", "auc_since", "lo", "hi", "p_shift"]).round(
        4).to_csv(out / "german_end_dates.csv", index=False)

    # 5. every German recession and what the curve did around it
    inv, rows = df["S_DEU"] < 0, []
    for a, b in spells(lab["GCEE"].fillna(0).astype(int)):
        before = inv[a - pd.DateOffset(months=24):a - pd.DateOffset(months=1)]
        during = inv[a:b]
        ww = p["warn"].reindex(pd.date_range(a, b, freq="MS"))
        rows.append((f"{a:%Y-%m}", f"{b:%Y-%m}", months(a, b) + 1, int(before.sum()),
                     months(before[before].index[0], a) if before.any() else np.nan,
                     int(during.sum()), int(ww.sum()) if ww.notna().all() else np.nan))
    pd.DataFrame(rows, columns=["start", "end", "months", "inverted_24m_before",
                                "first_inversion_lead", "inverted_during",
                                "months_warned"]).to_csv(
        out / "german_recessions.csv", index=False)

    # 6. monthly record for the figure and the interactive page
    rec = pd.concat([signals("DEU", ix).add_prefix("DEU_"), signals("EA", ix).add_prefix("EA_"),
                     lab["GCEE"].rename("GCEE"), lab["CEPR"], inv.astype(int).rename("inverted"),
                     p["warn"].reindex(ix).rename("warned")], axis=1)
    rec.index.name = "date"
    rec.to_csv(out / "signals.csv")
    pd.set_option("display.width", 250, "display.max_columns", 30)
    for k in ("rule_check", "second_opinion", "warnings_judged", "german_end_dates",
              "german_recessions", "overlap"):
        print(f"\n== {k}\n", pd.read_csv(out / f"{k}.csv").to_string())


if __name__ == "__main__":
    main()
