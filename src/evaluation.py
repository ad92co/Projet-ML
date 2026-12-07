"""Train/test split, cross-validation folds, metrics and model evaluation.

Module owner: Pierre Bireaud (Module 2 - Evaluation protocol and baseline).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPLITS_CSV = PROJECT_ROOT / "data" / "processed" / "splits.csv"

SEED = 42
TEST_SIZE = 0.20
N_FOLDS = 5
# Relative errors are only computed where |true value| is above this,
# so values close to zero do not blow up the percentage.
REL_ERROR_MIN = {"cl": 0.05, "cd": 0.0, "cl_cd": 1.0}
# Metric used to choose hyperparameters and models, per target (group decision,
# week 3): R2 for CL; MAE for CD and CL/CD, whose RMSE and R2 are dominated by
# a few aberrant simulations. All other metrics are still reported.
SELECTION_SCORING = {"cl": "r2", "cd": "neg_mean_absolute_error",
                     "cl_cd": "neg_mean_absolute_error"}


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


def _inner_folds(fold_values, outer_fold):
    """(train, validation) positions for the folds other than outer_fold."""
    fold_values = np.asarray(fold_values)
    return [(np.where((fold_values != outer_fold) & (fold_values != j))[0],
             np.where(fold_values == j)[0])
            for j in range(N_FOLDS) if j != outer_fold]


def nested_grid_search(model, param_grid, df, splits, features, target,
                       scoring=None, n_jobs=-1):
    """Grid search with nested cross-validation on the training folds.

    For each outer fold k, GridSearchCV chooses the hyperparameters on the 4
    other folds only (inner CV, with the same shape-grouped folds), the best
    model is refitted on those 4 folds and scored on fold k. Fold k is never
    used to choose, so the cv_scores are an unbiased estimate.
    The test set is never used.

    Returns (cv_scores, final_params):
    - cv_scores: one row per outer fold, with the chosen parameters and all
      metrics of regression_metrics();
    - final_params: the parameters chosen on all 5 folds, to refit the final
      model (they come with no score of their own).
    """
    scoring = scoring or SELECTION_SCORING[target]
    train = (splits["split"] == "train").to_numpy()
    folds = splits["fold"].to_numpy()
    X, y = df[features], df[target]
    rows = []
    for k in range(N_FOLDS):
        outer_tr = train & (folds != k)
        va = train & (folds == k)
        gs = GridSearchCV(clone(model), param_grid, scoring=scoring,
                          cv=_inner_folds(folds[outer_tr], k), n_jobs=n_jobs, refit=True)
        gs.fit(X[outer_tr], y[outer_tr])
        scores = regression_metrics(y[va], gs.predict(X[va]), target)
        rows.append({"fold": k, "params": gs.best_params_, **scores})
    cv_scores = pd.DataFrame(rows)

    all_folds = [(np.where(folds[train] != j)[0], np.where(folds[train] == j)[0])
                 for j in range(N_FOLDS)]
    gs = GridSearchCV(clone(model), param_grid, scoring=scoring, cv=all_folds,
                      n_jobs=n_jobs, refit=False)
    gs.fit(X[train], y[train])
    return cv_scores, gs.best_params_
