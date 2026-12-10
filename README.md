# Airfoil Performance Prediction with Machine Learning

ESILV A4 Machine Learning project. Team: Adrien Corboliou, Clement Adam, Pierre Bireaud.

We predict the lift coefficient (CL), drag coefficient (CD) and glide ratio (CL/CD) of an airfoil from its 8 CST shape coefficients and its angle of attack. Data: Agarwal et al., *Data* 9(5), 64 (2024), https://doi.org/10.3390/data9050064, MIT license.

## Project layout

```
data/raw/            original CSV (do not edit)
data/processed/      clean data and the shared train/test split (made by the notebooks)
src/                 shared code: data_prep.py (Module 1), evaluation.py (Module 2)
notebooks/           01 data preparation, 02 split and baseline, 03 advanced models
results/             score tables and figures
report/              Report PDF
ai_governance/       CONTRIBUTIONS.md, PROMPT_LOG.md, AI_AUDIT.md
```

## How to run

1. Open the project folder in VS Code (File > Open Folder). Install the Python and Jupyter extensions if VS Code asks.
2. Open a notebook and choose the Anaconda Python as kernel (top right: Select Kernel > Python Environments > base).
3. Run the notebooks in order with "Run All": `01` (data preparation, about 10 minutes), `02` (split and baselines, a few minutes), `02b` (grid search of the baselines, about 1 hour), `03` (ensemble models, about 45 minutes), `04` (neural network, about 3 hours), `05` (final models and single test evaluation, about 1 minute) and `06` (comparison with the literature and error analysis, about 1 minute). Notebook 01 writes the clean data, notebook 02 writes the split that every model uses, 03 and 04 read the results of the previous notebooks, 05 uses the parameters chosen in 03 and 04, and 06 reads the test predictions of 05. Times measured on our laptop with scikit-learn 1.7.2.

Jupyter in Anaconda Prompt (`jupyter notebook`) works the same way.

All paths are relative to the project folder, so the project works wherever it is unzipped.

## Check your versions

In Anaconda Prompt, run:

```
python -c "import sys, numpy, pandas, sklearn, matplotlib; print(sys.version); print('numpy', numpy.__version__); print('pandas', pandas.__version__); print('scikit-learn', sklearn.__version__); print('matplotlib', matplotlib.__version__)"
```

They must match `requirements.txt` (in particular scikit-learn 1.7.2, which fixes the cross-validation folds).

## Main methodological choices

- 11 files with a physically impossible drag (below the Blasius flat-plate bound) are removed entirely: 33,601 rows are left.
- Rows are grouped by shape (`geometry_id`): two files whose rebuilt surfaces differ by less than 0.1% of the chord are the same shape. 2,935 names correspond to 1,523 shapes. A split by name would put 421 shapes in both train and test.
- 20% of the shapes form the test set, scored once at the end of the project. The rest uses 5-fold `GroupKFold`; the fold of each row is saved in `data/processed/splits.csv`.
- Scaling and polynomial features are fitted inside a pipeline, on the training folds only; the tree depth is chosen by nested cross-validation.
- The noise between duplicate simulations gives the best reachable score: R² about 0.97 for CL and 0.32 for CD (RMS estimate).

## Final results (test set, 305 shapes never used before)

| Target | Final model | Test score | 95% interval (bootstrap by shape) |
|---|---|---|---|
| CL | polynomial of degree 2 | R² 0.958, median relative error 7.1% | R² 0.950 to 0.964 |
| CD | gradient boosting, absolute loss | MAE 0.0071, median relative error 5.1% | MAE 0.0064 to 0.0077 |
| CL/CD | gradient boosting, absolute loss | MAE 4.82, median relative error 11.4% | MAE 4.47 to 5.16 |

The final models were chosen on the validation folds and evaluated on the test set with these fixed choices (notebook 05; the evaluation was run three times with identical scores, see flaw 35). Details, limits and the comparison with the literature are in the report.

## Use of AI

The code, notebooks and report were drafted with an AI assistant (Claude, Anthropic). Each module owner took the methodological decisions and reviewed and ran their module; the prompts are logged in `ai_governance/PROMPT_LOG.md` and the AI mistakes we found in `ai_governance/AI_AUDIT.md`.
