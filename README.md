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

1. Open the `DS_Project` folder in VS Code (File > Open Folder). Install the Python and Jupyter extensions if VS Code asks.
2. Open a notebook and choose the Anaconda Python as kernel (top right: Select Kernel > Python Environments > base).
3. Run the notebooks in order with "Run All": `01`, then `02`, then `03`. Notebook 01 writes the clean data, notebook 02 writes the split that every model uses.

Jupyter in Anaconda Prompt (`jupyter notebook`) works the same way.

All paths are relative to the project folder, so the project works wherever it is unzipped.

## Check your versions

In Anaconda Prompt, run:

```
python -c "import sys, numpy, pandas, sklearn, matplotlib; print(sys.version); print('numpy', numpy.__version__); print('pandas', pandas.__version__); print('scikit-learn', sklearn.__version__); print('matplotlib', matplotlib.__version__)"
```

Copy the versions into `requirements.txt` before submitting.

## Main methodological choices

- Rows are grouped by shape (`geometry_id`, CST coefficients rounded to 6 decimals), not by file name: 2,946 names correspond to 1,915 shapes. A split by name would put 332 shapes in both train and test.
- 20% of the shapes form the test set, scored once at the end. The rest uses 5-fold `GroupKFold`.
- Scaling and any feature selection are fitted inside a pipeline, on the training fold only.

## Use of AI

Version 0.1 of this repository (code, notebooks and governance templates) was drafted with an AI assistant (Claude, Anthropic). Each module owner reviews, tests and rewrites their module; the prompts are logged in `ai_governance/PROMPT_LOG.md` and the AI mistakes we found in `ai_governance/AI_AUDIT.md`. Every change after v0.1 is a separate commit.
