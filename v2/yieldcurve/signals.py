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
