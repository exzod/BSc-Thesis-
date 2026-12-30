import numpy as np
import pandas as pd

from yieldcurve import data, models, replicate


def test_v1_headline_reproduces_only_with_auto_gamma():
    t = replicate.table().query("model == 'Germany Adj.'").set_index("run")
    assert t.loc["gamma='auto'", "matches"]
    assert not t.loc["printed settings", "matches"]


def test_no_yield_is_invented():
    df = data.build()
    assert df["S_ITA"].first_valid_index() == pd.Timestamp("1991-03")
    assert df["S_DEU"].notna().all()


def test_cepr_convention():
    r = data.build()["CEPR"]
    at = [r[pd.Timestamp(m)] for m in ("2008-03", "2008-04", "2009-06", "2009-07")]
    assert at == [0, 1, 1, 0]
    assert np.isnan(r[pd.Timestamp("2026-07")])


def test_growth_is_released_with_a_delay():
    g = data.released_growth(pd.date_range("2008-01", "2009-12", freq="MS"))["DEU"]
    raw = pd.read_excel(data.ROOT / "Extraction/GDP_Growth.csv.xlsx",
                        sheet_name="GDP_Growth", index_col=0)["DEU"]
    assert g[pd.Timestamp("2009-05")] == raw[pd.Timestamp("2009-01")]
    assert g[pd.Timestamp("2009-04")] == raw[pd.Timestamp("2008-10")]


def test_walk_forward_ignores_the_future():
    """Scrambling every outcome after a date must not change forecasts made then."""
    df = data.build()
    a = models.walk_forward(df, ["S_DEU"], "CEPR", 12, "Logit", last="2005-12")
    df2 = df.copy()
    late = df2.index >= "2004-01"
    df2.loc[late, "CEPR"] = 1 - df2.loc[late, "CEPR"]
    b = models.walk_forward(df2, ["S_DEU"], "CEPR", 12, "Logit", last="2005-12")
    early = a["origin"] <= "2004-12"
    assert np.allclose(a.loc[early, "score"], b.loc[early, "score"])
    assert np.allclose(a.loc[early, "threshold"], b.loc[early, "threshold"])


def test_fast_auc_matches_sklearn():
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(1)
    y, s = rng.integers(0, 2, 300), rng.integers(0, 40, 300)  # with ties
    assert np.isclose(models.fast_auc(y, s), roc_auc_score(y, s))
