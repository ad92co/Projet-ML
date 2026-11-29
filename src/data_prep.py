"""Data loading, cleaning and geometry grouping.

Module owner: Clement Adam (Module 1 - Data preparation).
"""
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "compiled_airfoil_data.csv"
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "airfoil_clean.csv"

CST_COLS = [f"cst_{i}" for i in range(1, 9)]
FEATURES = CST_COLS + ["aoa"]
TARGETS = ["cl", "cd", "cl_cd"]

# Two airfoils are treated as the same shape when their 8 CST coefficients
# agree to this number of decimals.
GEOMETRY_DECIMALS = 6


def load_raw(path=RAW_CSV):
    """Read the original CSV and give the columns short, consistent names."""
    df = pd.read_csv(path)
    rename = {"Filename": "airfoil", "AoA": "aoa", "Cl": "cl", "Cd": "cd"}
    rename.update({f"CST Coeff {i}": f"cst_{i}" for i in range(1, 9)})
    df = df.rename(columns=rename)
    df["airfoil"] = df["airfoil"].astype(str).str.strip()
    return df


def add_geometry_id(df, decimals=GEOMETRY_DECIMALS):
    """Give every distinct shape an integer id.

    The id comes from the rounded CST coefficients, not from the file name,
    because several names describe the same shape. The numbering is sorted,
    so the same data always gives the same ids (Python's hash() would not).
    """
    key = df[CST_COLS].round(decimals).astype(str).agg("|".join, axis=1)
    codes, _ = pd.factorize(key, sort=True)
    out = df.copy()
    out["geometry_id"] = codes
    return out


def clean(df):
    """Apply the cleaning rules and return the clean table plus a log."""
    log = {"rows_in": len(df)}
    out = df.drop_duplicates().copy()
    log["exact_duplicates_removed"] = log["rows_in"] - len(out)

    n = len(out)
    out = out.dropna(subset=FEATURES + ["cl", "cd"])
    log["rows_with_missing_removed"] = n - len(out)

    n = len(out)
    out = out[out["cd"] > 0]
    log["non_positive_cd_removed"] = n - len(out)

    out = add_geometry_id(out)
    out["cl_cd"] = out["cl"] / out["cd"]
    log["rows_out"] = len(out)
    log["airfoil_names"] = out["airfoil"].nunique()
    log["geometries"] = out["geometry_id"].nunique()
    return out.reset_index(drop=True), log


def duplicate_disagreement(df):
    """Compare targets between different names of the same shape at the same angle.

    Returns one row per pair of names, with the absolute differences in CL and CD.
    This measures how noisy the simulations are.
    """
    pairs = df.merge(df, on=["geometry_id", "aoa"], suffixes=("_a", "_b"))
    pairs = pairs[pairs["airfoil_a"] < pairs["airfoil_b"]]
    return pd.DataFrame({
        "geometry_id": pairs["geometry_id"].to_numpy(),
        "aoa": pairs["aoa"].to_numpy(),
        "abs_diff_cl": np.abs(pairs["cl_a"].to_numpy() - pairs["cl_b"].to_numpy()),
        "abs_diff_cd": np.abs(pairs["cd_a"].to_numpy() - pairs["cd_b"].to_numpy()),
    })
