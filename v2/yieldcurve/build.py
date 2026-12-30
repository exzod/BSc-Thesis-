"""Typeset the thesis and build the self-contained interactive page."""
from __future__ import annotations

import json

import pandas as pd
import statsmodels.api as sm
import typst

from .data import ROOT, v1_full
from .run import lagged
from .signals import ENDS, gcee

V2 = ROOT / "v2"


def logit(d):
    m = sm.Logit(d["y"], sm.add_constant(-d["s"])).fit(disp=0)
    return [round(float(v), 4) for v in m.params]


def col_(s):
    return "".join("1" if v == 1 else "0" for v in s)


def page_data():
    df = pd.read_csv(V2 / "data/dataset.csv", index_col=0, parse_dates=True)
    base = lagged(df, "S_DEU", "CEPR", 12)
    sig = pd.read_csv(V2 / "results/signals.csv", index_col=0, parse_dates=True)
    strips = {k: col_(sig[k]["2022":"2025"]) for k in (
        "warned", "DEU_output", "DEU_industry", "DEU_work", "CEPR", "EA_output",
        "EA_industry", "EA_work")}

    def col(s, digits=None):
        s = s.reindex(df.index)
        return [None if pd.isna(v) else (round(v, digits) if digits else int(v)) for v in s]
    return dict(
        start=df.index[0].year, n=len(df),
        DEU=col(df["S_DEU"], 2), EA=col(df["S_EA"], 2),
        CEPR=col(df["CEPR"]), GCEE=col(gcee(df.index)), ends=[list(e) for e in ENDS],
        strips=strips, OECD=col(df["OECD"]), OECD18=col(v1_full()["Recession"]),
        logit=dict(before=logit(base[:"1998"]), since=logit(base["1999":])),
        ladder=pd.read_csv(V2 / "results/ladder.csv")[["step", "f1_weighted"]]
        .round(2).values.tolist()[:7],
        episodes=pd.read_csv(V2 / "results/episodes.csv").astype(object)
        .where(lambda x: x.notna(), None).values.tolist())


def main():
    html = (V2 / "interactive/template.html").read_text()
    data = json.dumps(page_data(), separators=(",", ":"))
    (V2 / "interactive/index.html").write_text(html.replace("/*DATA*/null", data))
    typst.compile(V2 / "thesis/thesis.typ", output=ROOT / "Final Thesis 2.0.pdf",
                  root=str(V2))


if __name__ == "__main__":
    main()
