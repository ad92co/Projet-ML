"""Data loading, cleaning and geometry grouping.

Module owner: Clement Adam (Module 1 - Data preparation).
"""
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.neighbors import radius_neighbors_graph

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "compiled_airfoil_data.csv"
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "airfoil_clean.csv"

CST_COLS = [f"cst_{i}" for i in range(1, 9)]
FEATURES = CST_COLS + ["aoa"]
TARGETS = ["cl", "cd", "cl_cd"]

# Two airfoils are treated as the same shape when their surfaces differ by
# less than this distance anywhere along the chord (0.001 = 0.1% of the chord).
SURFACE_TOL = 0.001
# Number of chord positions used to compare two surfaces.
N_CHORD_POINTS = 401

# Reynolds number of all the simulations (Agarwal et al., 2024).
REYNOLDS = 1e5
# Lower bound on the drag coefficient: laminar skin friction of a flat plate
# on both faces (Blasius), 2 * 1.328 / sqrt(Re) = 0.0084 at Re = 1e5. An airfoil
# also has pressure drag, so a CD below this value is physically impossible.
CD_MIN_BLASIUS = 2 * 1.328 / np.sqrt(REYNOLDS)


def load_raw(path=RAW_CSV):
    """Read the original CSV and give the columns short, consistent names."""
    df = pd.read_csv(path)
    rename = {"Filename": "airfoil", "AoA": "aoa", "Cl": "cl", "Cd": "cd"}
    rename.update({f"CST Coeff {i}": f"cst_{i}" for i in range(1, 9)})
    df = df.rename(columns=rename)
    df["airfoil"] = df["airfoil"].astype(str).str.strip()
    return df


def cst_surfaces(cst, n_points=N_CHORD_POINTS):
    """Rebuild the lower and upper surfaces of each airfoil from its 8 CST coefficients.

    Same formula as the dataset authors (CST/CST_airfoil_fit.m): coefficients
    1-4 describe the lower surface, 5-8 the upper surface, class function
    x^0.5 * (1 - x), Bernstein polynomials of order 3, zero trailing-edge
    thickness. Returns an array (n_airfoils, 2 * n_points): the y of the lower
    surface, then of the upper surface, in fractions of the chord.
    """
    cst = np.asarray(cst, dtype=float)
    x = np.linspace(0.0, 1.0, n_points)
    class_fn = np.sqrt(x) * (1.0 - x)
    # bernstein[j, k]: j-th Bernstein polynomial of order 3 at chord position k
    bernstein = np.array([comb(3, j) * x**j * (1.0 - x) ** (3 - j) for j in range(4)])
    lower = class_fn * (cst[:, :4] @ bernstein)
    upper = class_fn * (cst[:, 4:] @ bernstein)
    return np.hstack([lower, upper])


def add_geometry_id(df, tol=SURFACE_TOL):
    """Give every distinct shape an integer id.

    Two airfoils get the same id when their surfaces differ by less than `tol`
    (fraction of the chord) everywhere, directly or through a chain of such
    airfoils (A close to B and B close to C: A, B and C share one id).
    Only the CST coefficients are used, never the targets (cl, cd, cl_cd).
    The ids are the same at every run: the shapes are sorted before grouping
    and the groups are numbered in that order.
    """
    # 1. One row per distinct CST vector, in sorted order (deterministic).
    unique_cst, row_to_shape = np.unique(df[CST_COLS].to_numpy(), axis=0, return_inverse=True)
    row_to_shape = np.asarray(row_to_shape).ravel()

    # 2. Surfaces of each distinct shape.
    surfaces = cst_surfaces(unique_cst)

    # 3. Link two shapes when the largest gap between their surfaces is below
    #    tol. The Chebyshev distance is exactly this largest gap.
    links = radius_neighbors_graph(surfaces, radius=tol, metric="chebyshev")

    # 4. Shapes connected by a chain of links form one group.
    _, shape_to_group = connected_components(links, directed=False)

    out = df.copy()
    out["geometry_id"] = shape_to_group[row_to_shape]
    return out


def check_geometry_grouping(df, tol=SURFACE_TOL, chunk=25):
    """Independent test of add_geometry_id.

    Compares every pair of distinct shapes by brute force (plain numpy, no
    neighbour search) and returns the number of pairs closer than `tol` that
    received two different geometry_id. The grouping is correct when it is 0.
    """
    shapes = df.drop_duplicates(subset=CST_COLS)
    surfaces = cst_surfaces(shapes[CST_COLS].to_numpy())
    ids = shapes["geometry_id"].to_numpy()
    n_separated = 0
    for start in range(0, len(surfaces), chunk):
        block = surfaces[start:start + chunk]
        gap = np.abs(block[:, None, :] - surfaces[None, :, :]).max(axis=2)
        close = gap < tol
        different = ids[start:start + chunk, None] != ids[None, :]
        n_separated += int((close & different).sum())
    return n_separated // 2


def find_faulty_rows(df, cd_min=CD_MIN_BLASIUS):
    """Return the rows whose CD is below the Blasius bound.

    Each row is one simulation (one file, one angle). The rule only looks at
    the value itself, never at the train/test split.
    """
    return df[df["cd"] < cd_min]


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

    # Faulty simulations: a file with at least one physically impossible CD
    # is removed entirely, because its other angles are unreliable too.
    # This is done before grouping, so removed files do not shape the groups.
    faulty_files = find_faulty_rows(out)["airfoil"].unique()
    n = len(out)
    out = out[~out["airfoil"].isin(faulty_files)]
    log["faulty_files_removed"] = len(faulty_files)
    log["faulty_rows_removed"] = n - len(out)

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


# Factor between the median of |D| and the standard deviation of D when D is
# normal and centred: median(|D|) = 0.6745 * std(D), so std(D) = 1.4826 * median(|D|).
MAD_TO_STD = 1.4826


def _sigma_from_pairs(abs_diff):
    """Noise standard deviation of one simulation, from the gaps between duplicates.

    If two simulations of the same case have independent errors of standard
    deviation sigma, their difference D has a variance 2 * sigma^2, so
    sigma = std(D) / sqrt(2). Two estimates of std(D):
    - RMS: sqrt(mean(D^2)), sensitive to the few very large gaps;
    - robust: 1.4826 * median(|D|), describes the typical gap.
    """
    d = np.asarray(abs_diff, dtype=float)
    sigma_rms = np.sqrt(np.mean(d**2)) / np.sqrt(2)
    sigma_robust = MAD_TO_STD * np.median(d) / np.sqrt(2)
    return sigma_rms, sigma_robust


def noise_level(df):
    """Simulation noise and best reachable R2 for cl and cd.

    Uses the pairs of duplicate simulations (same shape, same angle, different
    files). R2 max = 1 - sigma^2 / variance of the target: a model cannot
    explain the part of the variance that is noise. Also returns the share of
    the squared gaps that comes from the 5% largest gaps.
    """
    pairs = duplicate_disagreement(df)
    rows = []
    for target in ["cl", "cd"]:
        gaps = pairs[f"abs_diff_{target}"].to_numpy()
        sigma_rms, sigma_robust = _sigma_from_pairs(gaps)
        variance = df[target].var()
        squared = np.sort(gaps**2)[::-1]
        top5_share = squared[: max(1, len(squared) // 20)].sum() / squared.sum()
        rows.append({
            "target": target,
            "n_pairs": len(gaps),
            "std_target": np.sqrt(variance),
            "sigma_rms": sigma_rms,
            "r2_max_rms": 1 - sigma_rms**2 / variance,
            "sigma_robust": sigma_robust,
            "r2_max_robust": 1 - sigma_robust**2 / variance,
            "top5pct_share_of_squared_gaps": top5_share,
        })
    return pd.DataFrame(rows).set_index("target")


def noise_by_aoa(df):
    """RMS and robust noise sigma of cl and cd for each angle of attack."""
    pairs = duplicate_disagreement(df)
    rows = []
    for aoa, group in pairs.groupby("aoa"):
        row = {"aoa": aoa, "n_pairs": len(group)}
        for target in ["cl", "cd"]:
            row[f"sigma_rms_{target}"], row[f"sigma_robust_{target}"] = \
                _sigma_from_pairs(group[f"abs_diff_{target}"])
        rows.append(row)
    return pd.DataFrame(rows).set_index("aoa")
