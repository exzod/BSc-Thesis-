"""Figures for the thesis and README, drawn from v2/results."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .data import EURO, ROOT, raw_yields, v1_full

RES, FIG = ROOT / "v2/results", ROOT / "v2/figures"
BLUE, ORANGE, INK, SOFT, GRID, BAND = ("#257de0", "#f47230", "#191919", "#666666",
                                       "#e4e4e4", "#dcdcdc")
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT,
    "ytick.color": SOFT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": .8,
    "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
    "lines.linewidth": 1.7, "lines.solid_capstyle": "round", "svg.fonttype": "none"})


def load(name, **k):
    return pd.read_csv(RES / f"{name}.csv", **k)


def spans(flag):
    flag = flag.dropna()
    c = (flag != flag.shift()).cumsum()
    for _, g in flag.groupby(c):
        if g.iloc[0] == 1:
            yield g.index[0], g.index[-1] + pd.DateOffset(months=1)


def bands(ax, flag):
    for a, b in spans(flag):
        ax.axvspan(a, b, color=BAND, lw=0, zorder=0)


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG / f"{name}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def timeline(df):
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    s = df["S_DEU"]
    bands(ax, df["CEPR"])
    ax.plot(s.index, s, color=BLUE, lw=1.3)
    ax.fill_between(s.index, s, 0, where=s < 0, color=ORANGE, lw=0, alpha=.85)
    ax.axhline(0, color=SOFT, lw=1)
    ax.set_ylabel("10-year minus 3-month, % points")
    ax.set_xlim(s.index[0], s.index[-1])
    ax.annotate("Jan 2023 – Feb 2025:\n26 months inverted,\nno euro-area recession",
                (pd.Timestamp("2023-12"), -1.83), (pd.Timestamp("2010-06"), -4.3),
                fontsize=8.5, arrowprops=dict(arrowstyle="-", color=SOFT, lw=.8))
    ax.text(pd.Timestamp("2001-01"), 4.4, "Grey: euro-area recession (CEPR)", ha="center",
            color=SOFT, fontsize=8)
    save(fig, "fig1_spread_timeline")


def ladder():
    d = load("ladder").iloc[[0, 1, 2, 3, 4, 5, 6]][::-1]
    fig, ax = plt.subplots(figsize=(7.2, 3))
    col = [ORANGE if "GDP" in s else BLUE for s in d["step"]]
    ax.barh(d["step"], d["f1_weighted"], color=col, height=.55)
    for y, v in enumerate(d["f1_weighted"]):
        ax.text(v + .01, y, f"{v:.2f}", va="center", fontsize=9)
    ax.set_xlim(0, 1)
    ax.grid(False)
    ax.set_xticks([])
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(axis="y", labelcolor=INK)
    save(fig, "fig2_ladder")


def horizons():
    d = load("horizons").query("spread=='S_DEU'")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3), sharey=True)
    for ax, t, title in zip(axs, ("CEPR", "OECD"),
                            ("Classical recessions (CEPR)", "Growth slowdowns (OECD)")):
        for p, c in (("1970-1998", BLUE), ("1999-2026", ORANGE)):
            q = d[(d.target == t) & (d.period == p)]
            ax.plot(q.h, q.auc, color=c)
            nudge = 0 if t == "CEPR" else (.03 if c == BLUE else -.03)
            ax.text(24.4, q.auc.iloc[-1] + nudge, p.replace("-", "–"), va="center", fontsize=8)
        ax.axhline(.5, color=SOFT, lw=1.2, ls=(0, (6, 4)))
        ax.text(0, .475, "coin flip 0.5", color=SOFT, fontsize=8, va="top")
        ax.set_title(title, loc="left", fontsize=9.5)
        ax.set_xlabel("Months ahead")
        ax.set_xticks(range(0, 25, 6))
        ax.set_xlim(0, 24)
        ax.set_ylim(.2, 1)
    axs[0].set_ylabel("AUC")
    fig.tight_layout(w_pad=4)
    save(fig, "fig3_horizons")


def probability(df):
    p = load("predictions", parse_dates=["month"]).query("model=='Logit'").set_index("month")
    fig, ax = plt.subplots(figsize=(7.2, 3))
    bands(ax, df["CEPR"][p.index[0]:])
    ax.plot(p.index, p["score"], color=BLUE)
    ax.step(p.index, p["threshold"], color=SOFT, lw=1.2, ls=(0, (6, 4)), where="post")
    ax.set_ylim(0, 1)
    ax.set_xlim(p.index[0], p.index[-1])
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, 0))
    ax.set_ylabel("Forecast made 12 months earlier")
    ax.text(pd.Timestamp("1996-06"), .275, "Dashed: warning level",
            color=SOFT, fontsize=8)
    save(fig, "fig4_probability")


def labels(df):
    rows = [("OECD, as used in v1.0", v1_full()["Recession"]),
            ("OECD, as published today", df["OECD"]), ("CEPR committee", df["CEPR"])]
    fig, ax = plt.subplots(figsize=(7.2, 1.7))
    for i, (_, r) in enumerate(rows[::-1]):
        r = r.dropna()
        ax.plot([r.index[0], r.index[-1]], [i, i], color=GRID, lw=1.5, zorder=0)
        for a, b in spans(r):
            ax.barh(i, b - a, left=a, height=.5, zorder=2,
                    color=ORANGE if i == 0 else BLUE)
    ax.set_yticks(range(3), [n for n, _ in rows[::-1]])
    ax.tick_params(axis="y", labelcolor=INK)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-.5, 2.5)
    ax.set_xlim(pd.Timestamp("1970"), pd.Timestamp("2026-12"))
    save(fig, "fig5_labels")


def fills():
    short, long = raw_yields("2017")
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    names, start = [], pd.Timestamp("1970-01")
    y = 0
    for lab, x in (("10-year", long), ("3-month", short)):
        for c in x.columns[::-1]:
            first = x[c].first_valid_index()
            ax.barh(y, x.index[-1] - first, left=first, height=.55, color=BLUE)
            if first > start:
                ax.barh(y, first - start, left=start, height=.55, color=ORANGE)
            names.append(f"{c} {lab}")
            y += 1
    ax.set_yticks(range(y), names)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(start, short.index[-1])
    h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (ORANGE, BLUE)]
    ax.legend(h, ["Straight line from a typed-in value", "Observed"], frameon=False,
              ncol=2, loc="lower left", bbox_to_anchor=(0, 1), fontsize=8.5)
    save(fig, "fig6_data_fills")


def models():
    d = load("walkforward").query("target=='CEPR' and features=='S_DEU' and h==12 and last!=last")
    fig, ax = plt.subplots(figsize=(7.2, 1.9))
    for i, r in enumerate(d[::-1].itertuples()):
        ax.plot([r.auc_lo, r.auc_hi], [i, i], color=BLUE, lw=2)
        ax.plot(r.auc, i, "o", color=BLUE, ms=8, mec="white", mew=1.5)
        ax.text(r.auc, i + .22, f"{r.auc:.2f}", ha="center", fontsize=8.5)
    ax.axvline(.5, color=SOFT, lw=1.2, ls=(0, (6, 4)))
    ax.text(.505, 3.5, "coin flip 0.5", color=SOFT, fontsize=8)
    ax.set_yticks(range(4), d["model"][::-1])
    ax.tick_params(axis="y", labelcolor=INK)
    ax.set_ylim(-.5, 3.9)
    ax.set_xlim(.3, 1)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("AUC, 12 months ahead, 1990–2026, with 95% interval")
    save(fig, "fig7_models")


def second_opinion():
    """What the curve said and what every referee and signal said, month by month."""
    s = load("signals", index_col=0, parse_dates=True)["2022":"2025"]
    rows = [("Curve: warning for this month", "warned", ORANGE), None,
            ("Council: recession", "GCEE", INK), ("Output falling", "DEU_output", BLUE),
            ("Industry below last year", "DEU_industry", BLUE),
            ("Unemployment up 0.5 points", "DEU_work", BLUE), None,
            ("CEPR: recession", "CEPR", INK), ("Output falling", "EA_output", BLUE),
            ("Industry below last year", "EA_industry", BLUE),
            ("Unemployment up 0.5 points", "EA_work", BLUE)]
    fig, ax = plt.subplots(figsize=(7.2, 3.7))
    y, ticks = 0, []
    for r in rows:
        if r is None:
            y -= 1.15
            ax.text(s.index[0], y + .5, "Germany" if len(ticks) == 1 else "Euro area",
                    fontsize=9, fontweight="bold", va="center")
            y -= .25
            continue
        name, col, c = r
        ax.plot([s.index[0], pd.Timestamp("2026-01")], [y, y], color=GRID, lw=1.5, zorder=0)
        for a, b in spans(s[col]):
            hatch = col == "GCEE"  # the end of this recession has not been dated
            cut = pd.Timestamp("2023-07")
            ax.barh(y, min(b, cut) - a if hatch else b - a, left=a, height=.55, color=c, zorder=2)
            if hatch:
                ax.barh(y, b - cut, left=cut, height=.55, fc="white", ec=c, hatch="//////",
                        lw=.8, zorder=2)
        ticks.append((y, name))
        y -= 1
    ax.set_yticks([t for t, _ in ticks], [n for _, n in ticks])
    ax.tick_params(axis="y", labelcolor=INK)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(s.index[0], pd.Timestamp("2026-01"))
    save(fig, "fig8_second_opinion")


def main():
    FIG.mkdir(exist_ok=True)
    df = pd.read_csv(ROOT / "v2/data/dataset.csv", index_col=0, parse_dates=True)
    timeline(df), ladder(), horizons(), probability(df), labels(df), fills(), models()
    second_opinion()


if __name__ == "__main__":
    main()
