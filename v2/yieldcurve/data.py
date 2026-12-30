"""Build the v2 dataset from the raw files that shipped with v1.0.

Differences from v1.0:
* No invented starting values. v1.0 typed in a January-1970 number for eight of
  the fourteen yield series and drew a straight line to the first real
  observation. Here a country enters only once both its yields are observed.
* The euro-area aggregate (S_EA) excludes the United Kingdom. Weights are
  renormalised over the countries available in each month, using last year's GDP.
* GDP growth is kept quarterly and released with a delay, instead of being
  interpolated between quarters (which leaks the next quarter's number).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COUNTRIES = {"DEU": "DE", "ESP": "ES", "FRA": "FR", "GBR": "GB",
             "IRL": "IE", "ITA": "IT", "NLD": "NL"}
EURO = ["DEU", "ESP", "FRA", "IRL", "ITA", "NLD"]

# CEPR-EABCN euro-area chronology: (peak quarter, trough quarter).
# https://eabcn.org/dbc/peaksandtroughs/chronology-euro-area-business-cycles
# The committee's September 2026 statement covers data to 2026Q2 and dates no
# further peak, so months after June 2026 are left unlabelled.
CEPR = [("1974Q3", "1975Q1"), ("1980Q1", "1982Q3"), ("1992Q1", "1993Q3"),
        ("2008Q1", "2009Q2"), ("2011Q3", "2013Q1"), ("2019Q4", "2020Q2")]


def v1_full() -> pd.DataFrame:
    """The exact model table used in v1.0, on a month-start index."""
    df = pd.read_excel(ROOT / "Develop/Full_Data.xlsx", index_col=0)
    df.index = df.index.to_period("M").to_timestamp()
    return df


LAST_LABEL = "2026-06"


def fred(series: str) -> pd.Series:
    """One FRED series downloaded in December 2026 (see data/raw)."""
    d = pd.read_csv(ROOT / f"v2/data/raw/{series}.csv", index_col=0, parse_dates=True)
    return pd.to_numeric(d.iloc[:, 0], errors="coerce")


def raw_yields(vintage: str = "2026") -> tuple[pd.DataFrame, pd.DataFrame]:
    """3-month and 10-year rates: the 2017 file from v1.0, or the 2026 download."""
    if vintage == "2017":
        raw = pd.read_excel(ROOT / "Extraction/Yields.xls", sheet_name="Monthly",
                            index_col=0)
        get, names = raw.__getitem__, COUNTRIES
    else:
        get, names = fred, {k: COUNTRIES[k] for k in EURO}
    short = pd.DataFrame({k: get(f"IR3TIB01{v}M156N") for k, v in names.items()})
    long = pd.DataFrame({k: get(f"IRLTLT01{v}M156N") for k, v in names.items()})
    return short["1970":], long["1970":]


def weights(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Previous year's nominal GDP (US$); 1970 uses 1970."""
    w = pd.read_excel(ROOT / "Extraction/GDP_Weights.csv.xlsx",
                      sheet_name="GDP_Weights").set_index("DATE")
    w.index = w.index.year
    years = (index.year - 1).to_numpy().clip(w.index.min(), w.index.max())
    out = w.loc[years]
    out.index = index
    return out


def aggregate(x: pd.DataFrame, cols: list[str]) -> pd.Series:
    w = weights(x.index)[cols].where(x[cols].notna())
    return (x[cols] * w).sum(axis=1) / w.sum(axis=1)


def cepr(index: pd.DatetimeIndex) -> pd.Series:
    """1 from the quarter after the peak through the trough quarter."""
    q = index.to_period("Q")
    r = pd.Series(0, index=index)
    for peak, trough in CEPR:
        r[(q > pd.Period(peak)) & (q <= pd.Period(trough))] = 1
    return r


def released_growth(index: pd.DatetimeIndex, lag_months: int = 2) -> pd.DataFrame:
    """Latest quarterly GDP growth already published at each month.

    A quarter ending in March is treated as known from the end of May.
    """
    g = pd.read_excel(ROOT / "Extraction/GDP_Growth.csv.xlsx",
                      sheet_name="GDP_Growth", index_col=0)[list(COUNTRIES)]
    g.index = g.index + pd.DateOffset(months=2 + lag_months)
    return g.reindex(index, method="ffill")


def build() -> pd.DataFrame:
    short, long = raw_yields()
    spread = long - short
    out = spread.add_prefix("S_")
    out["R3_DEU"], out["R10_DEU"] = short["DEU"], long["DEU"]
    out["S_EA"] = aggregate(spread, EURO)
    out["N_EA"] = spread[EURO].notna().sum(axis=1)
    out["G_DEU"] = released_growth(out.index[out.index <= "2017-10"])["DEU"]
    out["OECD"] = fred("EUROREC").reindex(out.index)  # discontinued after 2022-08
    out["CEPR"] = cepr(out.index).where(out.index <= LAST_LABEL)
    out.index.name = "date"
    return out


if __name__ == "__main__":
    df = build()
    df.round(4).to_csv(ROOT / "v2/data/dataset.csv")
    print(df.describe().T.round(2))
