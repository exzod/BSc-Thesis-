"""Forecasting models and an evaluation that never sees the future."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (balanced_accuracy_score, brier_score_loss, f1_score,
                             matthews_corrcoef, precision_score, recall_score,
                             roc_auc_score, roc_curve)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from scipy.stats import rankdata
import statsmodels.api as sm

LABEL_DELAY = 12  # months until a recession month is dated and usable in training
SVM_C = [0.1, 1, 10, 100]
SVM_GAMMA = [0.01, 0.1, 1]


def fast_auc(y, s):
    """Same value as roc_auc_score, about ten times faster; used in bootstraps."""
    y = np.asarray(y) == 1
    n1 = y.sum()
    return (rankdata(s)[y].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))


class Logit:
    def fit(self, X, y):
        self.m = make_pipeline(StandardScaler(), LogisticRegression(C=1e6, max_iter=1000)).fit(X, y)
        return self

    def score(self, X):
        return self.m.predict_proba(X)[:, 1]


class Probit:
    def fit(self, X, y):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.m = sm.Probit(y, sm.add_constant(X, has_constant="add")).fit(disp=0)
        return self

    def score(self, X):
        return self.m.predict(sm.add_constant(X, has_constant="add"))


class SVM:
    """RBF support vector machine tuned on contiguous blocks of the training set."""

    def fit(self, X, y):
        best = (-1, None)
        blocks = np.array_split(np.arange(len(y)), 5)
        for c in SVM_C:
            for g in SVM_GAMMA:
                s = []
                for b in blocks:
                    tr = np.setdiff1d(np.arange(len(y)), b)
                    if len(set(y[b])) < 2 or len(set(y[tr])) < 2:
                        continue
                    s.append(roc_auc_score(y[b], self._make(c, g).fit(
                        X[tr], y[tr]).decision_function(X[b])))
                if np.mean(s) > best[0]:
                    best = (np.mean(s), (c, g))
        self.params = best[1]
        self.m = self._make(*self.params).fit(X, y)
        return self

    @staticmethod
    def _make(c, g):
        return make_pipeline(StandardScaler(),
                             SVC(C=c, gamma=g, class_weight="balanced"))

    def score(self, X):
        return self.m.decision_function(X)


class Inversion:
    """The folk rule: a more negative spread is a stronger warning."""

    def fit(self, X, y):
        return self

    def score(self, X):
        return -X[:, 0]


MODELS = {"SVM": SVM, "Logit": Logit, "Probit": Probit, "Inversion rule": Inversion}


def youden(y, s):
    fpr, tpr, thr = roc_curve(y, s)
    return thr[1:][np.argmax((tpr - fpr)[1:])]


def walk_forward(df, features, target, h, model, first="1990-01", last=None):
    """Forecast target[t+h] from features[t]; refit every January.

    At origin t only pairs whose outcome month is at most t - LABEL_DELAY are
    used for training. The warning threshold comes from the training set too.
    """
    d = df[features].copy()
    d["y"] = df[target].shift(-h)
    d = d.dropna()
    when = d.index + pd.DateOffset(months=h)  # month being forecast
    rows = []
    test = when >= pd.Timestamp(first)
    if last:
        test &= when <= pd.Timestamp(last)
    origins = d.index[test]
    for year in sorted(set(origins.year)):
        idx = origins[origins.year == year]
        cut = idx[0] - pd.DateOffset(months=LABEL_DELAY)
        tr = d[when <= cut]
        X, y = tr[features].to_numpy(float), tr["y"].to_numpy(int)
        m = MODELS[model]().fit(X, y)
        thr = 0.0 if model == "Inversion rule" else youden(y, m.score(X))
        s = m.score(d.loc[idx, features].to_numpy(float))
        warn = s > 0 if model == "Inversion rule" else s >= thr
        for t, si, w in zip(idx, s, warn):
            rows.append((t, t + pd.DateOffset(months=h), si, thr, int(w),
                         int(d.at[t, "y"]), y.mean()))
    return pd.DataFrame(rows, columns=["origin", "month", "score", "threshold",
                                       "warn", "actual", "base_rate"])


def metrics(p: pd.DataFrame, prob: bool) -> dict:
    y, w = p["actual"], p["warn"]
    out = dict(n=len(p), base=y.mean(), auc=roc_auc_score(y, p["score"]),
               precision=precision_score(y, w, zero_division=0),
               recall=recall_score(y, w), f1=f1_score(y, w),
               balanced=balanced_accuracy_score(y, w), mcc=matthews_corrcoef(y, w))
    if prob:
        out["brier_skill"] = 1 - brier_score_loss(y, p["score"]) / np.mean(
            (y - p["base_rate"]) ** 2)
    return out


def block_ci(y, s, fn=fast_auc, block=36, n=2000, seed=0):
    """95% interval from a circular block bootstrap."""
    rng, y, s = np.random.default_rng(seed), np.asarray(y), np.asarray(s)
    T, out = len(y), []
    k = int(np.ceil(T / block))
    for _ in range(n):
        i = ((rng.integers(0, T, k)[:, None] + np.arange(block)) % T).ravel()[:T]
        if 0 < y[i].sum() < T:
            out.append(fn(y[i], s[i]))
    return np.percentile(out, [2.5, 97.5])


def shift_p(y, s, min_shift=24):
    """Share of circular time shifts whose AUC is at least the real one.

    Keeps the persistence of both series, which an ordinary p-value ignores.
    """
    y, s = np.asarray(y), np.asarray(s)
    real = fast_auc(y, s)
    null = [fast_auc(np.roll(y, k), s) for k in range(min_shift, len(y) - min_shift)]
    return (1 + np.sum(np.array(null) >= real)) / (1 + len(null))
