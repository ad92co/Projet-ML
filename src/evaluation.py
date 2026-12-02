"""Train/test split, cross-validation folds, metrics and model evaluation.

Module owner: Pierre Bireaud (Module 2 - Evaluation protocol and baseline).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPLITS_CSV = PROJECT_ROOT / "data" / "processed" / "splits.csv"

SEED = 42
TEST_SIZE = 0.20
N_FOLDS = 5
# Relative errors are only computed where |true value| is above this,
# so values close to zero do not blow up the percentage.
REL_ERROR_MIN = {"cl": 0.05, "cd": 0.0, "cl_cd": 1.0}


def make_splits(df, group_col="geometry_id"):
    """Assign each row to the test set or to one of the CV folds.

    Every row of a geometry ends up in the same place, so a shape seen in
    training is never used for validation or testing.
    Returns a DataFrame with columns geometry_id, split ('train'/'test') and
    fold (0..N_FOLDS-1 for train rows, -1 for test rows).
    """
    groups = df[group_col].to_numpy()
    gss = GroupShuffleSplit(n_splits=1, test_size=TEST_SIZE, random_state=SEED)
    train_idx, test_idx = next(gss.split(df, groups=groups))

    split = np.array(["train"] * len(df), dtype=object)
    split[test_idx] = "test"
    fold = np.full(len(df), -1)

    gkf = GroupKFold(n_splits=N_FOLDS)
    for k, (_, val_idx) in enumerate(gkf.split(train_idx, groups=groups[train_idx])):
        fold[train_idx[val_idx]] = k

    return pd.DataFrame({group_col: groups, "split": split, "fold": fold}, index=df.index)


def check_no_leakage(df, splits, group_col="geometry_id"):
    """Raise an error if a geometry appears in more than one place."""
    places = splits.groupby(group_col)["fold"].nunique()
    assert (places == 1).all(), "A geometry appears in several folds or in both train and test"
    test_geo = set(splits.loc[splits["split"] == "test", group_col])
    train_geo = set(splits.loc[splits["split"] == "train", group_col])
    assert not test_geo & train_geo, "A geometry is in both train and test"
    return True


def regression_metrics(y_true, y_pred, target):
    """RMSE, MAE, R2 and median relative error (in %)."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask = np.abs(y_true) > REL_ERROR_MIN[target]
    rel = np.abs(y_pred[mask] - y_true[mask]) / np.abs(y_true[mask])
    return {
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
        "median_rel_error_pct": float(np.median(rel) * 100) if mask.any() else np.nan,
    }


def evaluate_model(model, df, splits, features, target, score_test=False):
    """Cross-validate on the training folds.

    Returns (cv_scores, test_scores): cv_scores has one row per fold.
    test_scores is None unless score_test=True. The test set is scored only
    once, at the end of the project, for the final models: intermediate
    tables never show it, so no choice is made on it.
    """
    train = splits["split"] == "train"
    rows = []
    for k in range(N_FOLDS):
        tr = train & (splits["fold"] != k)
        va = train & (splits["fold"] == k)
        m = clone(model).fit(df.loc[tr, features], df.loc[tr, target])
        scores = regression_metrics(df.loc[va, target], m.predict(df.loc[va, features]), target)
        rows.append({"fold": k, **scores})
    cv_scores = pd.DataFrame(rows)

    if not score_test:
        return cv_scores, None
    test = splits["split"] == "test"
    m = clone(model).fit(df.loc[train, features], df.loc[train, target])
    test_scores = regression_metrics(df.loc[test, target], m.predict(df.loc[test, features]), target)
    return cv_scores, test_scores


def oof_predictions(model, df, splits, features, target):
    """Out-of-fold predictions on the training rows (NaN on the test rows).

    Each training row is predicted by the model fitted without its fold.
    Used to look at the errors in detail, for example by angle of attack.
    """
    train = splits["split"] == "train"
    pred = pd.Series(np.nan, index=df.index)
    for k in range(N_FOLDS):
        tr = train & (splits["fold"] != k)
        va = train & (splits["fold"] == k)
        m = clone(model).fit(df.loc[tr, features], df.loc[tr, target])
        pred[va] = m.predict(df.loc[va, features])
    return pred


def nested_cv_select(model, param_name, values, df, splits, features, target):
    """Choose one hyperparameter without biasing the CV score (nested CV).

    For each outer fold k, the value is chosen on the 4 other training folds
    only (inner CV, by mean RMSE), then the model with this value is fitted on
    those 4 folds and scored on fold k. Fold k is never used to choose.
    Returns (cv_scores, inner_curves): cv_scores has one row per outer fold
    with the chosen value; inner_curves gives the inner mean RMSE of every
    value for every outer fold.
    """
    train = splits["split"] == "train"
    rows, curves = [], []
    for k in range(N_FOLDS):
        inner_folds = [j for j in range(N_FOLDS) if j != k]
        inner_rmse = {}
        for v in values:
            errs = []
            for j in inner_folds:
                tr = train & ~splits["fold"].isin([k, j])
                va = train & (splits["fold"] == j)
                m = clone(model).set_params(**{param_name: v})
                m.fit(df.loc[tr, features], df.loc[tr, target])
                errs.append(regression_metrics(df.loc[va, target],
                                               m.predict(df.loc[va, features]), target)["rmse"])
            inner_rmse[v] = float(np.mean(errs))
            curves.append({"outer_fold": k, param_name: v, "inner_rmse": inner_rmse[v]})
        best = min(inner_rmse, key=inner_rmse.get)
        tr = train & (splits["fold"] != k)
        va = train & (splits["fold"] == k)
        m = clone(model).set_params(**{param_name: best})
        m.fit(df.loc[tr, features], df.loc[tr, target])
        scores = regression_metrics(df.loc[va, target], m.predict(df.loc[va, features]), target)
        rows.append({"fold": k, param_name: best, **scores})
    return pd.DataFrame(rows), pd.DataFrame(curves)
