# Contributions and module ownership

The brief asks for one module per student. We are three, so the pipeline is split into three modules. Each owner wrote, checked and can explain every step of their module.

| Module | Owner | Files | Content |
|---|---|---|---|
| 1. Data preparation | Clement Adam | `src/data_prep.py`, `notebooks/01_data_preparation.ipynb` | Loading, cleaning, grouping rows by shape (`geometry_id`), exploratory analysis, simulation noise between duplicate shapes |
| 2. Evaluation protocol and baseline | Pierre Bireaud | `src/evaluation.py`, `notebooks/02_splits_and_baseline.ipynb` | Train/test split and CV folds by shape, leakage check, metrics, mean and linear regression baselines; feature selection (week 3) |
| 3. Advanced models and error analysis | Adrien Corboliou | `notebooks/03_advanced_models.ipynb` | Random Forest, gradient boosting, MLP, hyperparameter tuning on CV folds, error analysis (week 3) |
| Report and presentation | All | `report/` | Each member writes the section on their module |

## Interfaces between modules

- Module 1 produces `data/processed/airfoil_clean.csv`.
- Module 2 produces `data/processed/splits.csv` and `results/baseline_scores.csv`.
- Module 3 must use `splits.csv` and `evaluate_model()` from Module 2, so all models are scored on the same folds.

## Contribution log

| Date | Member | What was done |
|---|---|---|
| | | |
