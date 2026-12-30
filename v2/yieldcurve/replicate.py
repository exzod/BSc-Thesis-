"""Rerun the v1.0 models exactly, then remove one flaw at a time."""
from __future__ import annotations

import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.svm import SVC

from .data import v1_full

N_TEST = 139
SETS = {"WAV": ["S_WAV", "G_WAV"], "Germany": ["S_DEU", "G_DEU"],
        "DEU, FRA": ["G_DEU", "S_DEU", "G_FRA", "S_FRA"],
        "DEU, FRA, ITA": ["G_DEU", "S_DEU", "G_FRA", "S_FRA", "G_ITA", "S_ITA"],
        "DEU, GBR": ["G_DEU", "S_DEU", "G_GBR", "S_GBR"]}
PRINTED = [  # name, features, C, gamma, printed TN FP FN TP
    ("WAV", "WAV", 1, .01, (60, 41, 0, 38)),
    ("Germany", "Germany", 1, .01, (78, 23, 7, 31)),
    ("Germany Adj.", "Germany", 9, .01, (91, 10, 11, 27)),
    ("DEU, FRA", "DEU, FRA", 1, .01, (67, 34, 1, 37)),
    ("DEU, FRA, ITA", "DEU, FRA, ITA", 1, .01, (81, 20, 20, 18)),
    ("DEU, GBR", "DEU, GBR", 100, .0001, (71, 30, 6, 32))]


def fit_predict(df, cols, C, gamma, h=0):
    d = df[cols].assign(y=df["Recession"].shift(-h)).dropna()
    tr, te = d[:-N_TEST], d[-N_TEST:]
    if h:  # do not train on outcomes that fall inside the test window
        tr = tr[:-h]
    return te["y"].astype(int), SVC(C=C, gamma=gamma).fit(tr[cols], tr["y"]).predict(te[cols])


def f1s(tn, fp, fn, tp):
    rec = 2 * tp / (2 * tp + fp + fn)
    exp = 2 * tn / (2 * tn + fp + fn)
    n = tn + fp + fn + tp
    return ((tn + fp) * exp + (tp + fn) * rec) / n, rec


def table():
    df, rows = v1_full(), []
    for name, key, C, g, printed in PRINTED:
        for label, gamma in (("printed settings", g), ("gamma='auto'", "auto")):
            y, p = fit_predict(df, SETS[key], C, gamma)
            cm = tuple(int(v) for v in confusion_matrix(y, p).ravel())
            rows.append((name, label, *cm, cm == printed, *f1s(*cm)))
        rows.append((name, "as printed in v1.0", *printed, True, *f1s(*printed)))
    return pd.DataFrame(rows, columns=["model", "run", "TN", "FP", "FN", "TP",
                                       "matches", "f1_weighted", "f1_recession"])


def ladder():
    df, rows = v1_full(), []

    def add(step, y, p):
        cm = tuple(int(v) for v in confusion_matrix(y, p, labels=[0, 1]).ravel())
        rows.append((step, *cm, *f1s(*cm)))
    rows.append(("As printed in v1.0", 91, 10, 11, 27, *f1s(91, 10, 11, 27)))
    add("Same model, settings as printed", *fit_predict(df, SETS["Germany"], 9, .01))
    add("Same model, grid search's own choice", *fit_predict(df, SETS["Germany"], .3, .1))
    # gamma 0.5 is what 'auto' meant with two inputs, i.e. the 0.85 model's setting
    add("GDP growth only, no yield curve", *fit_predict(df, ["G_DEU"], 9, .5))
    add("Yield curve only, same month", *fit_predict(df, ["S_DEU"], 9, .5))
    add("Yield curve only, 12 months ahead", *fit_predict(df, ["S_DEU"], 9, .5, 12))
    y = df["Recession"][-N_TEST:]
    add("Always say 'expansion'", y, y * 0)
    add("Always say 'recession'", y, y * 0 + 1)
    return pd.DataFrame(rows, columns=["step", "TN", "FP", "FN", "TP",
                                       "f1_weighted", "f1_recession"])


GRID_C = [.01, .1, .2, .3, .4, .5, .6, .7, 1, 2, 4, 5, 6, 7, 8, 9, 10, 30, 40, 45, 50, 100]
GRID_G = [1, .1, .01, .001, .0001]


def grid():
    """Weighted F1 at each of v1.0's 110 grid points: is the ablation a lucky setting?"""
    df, rows = v1_full(), []
    for name, cols, h in (("Spread and GDP growth", ["S_DEU", "G_DEU"], 0),
                          ("GDP growth only", ["G_DEU"], 0),
                          ("Spread only, same month", ["S_DEU"], 0),
                          ("Spread only, 12 months ahead", ["S_DEU"], 12)):
        for C in GRID_C:
            for g in GRID_G:
                y, p = fit_predict(df, cols, C, g, h)
                rows.append((name, C, g, *f1s(*confusion_matrix(y, p, labels=[0, 1]).ravel())))
    return pd.DataFrame(rows, columns=["inputs", "C", "gamma", "f1_weighted", "f1_recession"])


if __name__ == "__main__":
    print(table().round(2).to_string())
    print(ladder().round(2).to_string())
