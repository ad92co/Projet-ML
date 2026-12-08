# Contributions and module ownership

The brief asks for one module per student. We are three, so the pipeline is split into three modules. Each owner wrote, checked and can explain every step of their module.

| Module | Owner | Files | Content |
|---|---|---|---|
| 1. Data preparation | Clement Adam | `src/data_prep.py`, `notebooks/01_data_preparation.ipynb` | Loading, cleaning (faulty simulations), grouping rows by shape (`geometry_id`), simulation noise, exploratory analysis, input analysis on the training split, geometric descriptors |
| 2. Evaluation protocol and baseline | Pierre Bireaud | `src/evaluation.py`, `notebooks/02_splits_and_baseline.ipynb` | Train/test split and CV folds by shape, leakage check, metrics, baselines (mean, linear, degree-2 polynomial, decision tree with nested CV), comparison with the simulation noise; feature selection (week 3) |
| 3. Advanced models and error analysis | Adrien Corboliou | `notebooks/03_advanced_models.ipynb` | Random Forest, gradient boosting, MLP, hyperparameter tuning on CV folds, error analysis (week 3) |
| Report and presentation | All | `report/` | Each member writes the section on their module |

## Interfaces between modules

- Module 1 produces `data/processed/airfoil_clean.csv`.
- Module 2 produces `data/processed/splits.csv` and `results/baseline_scores.csv`.
- Module 3 must use `splits.csv` and `evaluate_model()` from Module 2, so all models are scored on the same folds.

## Contribution log

| Date | Member | What was done |
|---|---|---|
| 29/11/2026 | Adrien Corboliou | Created the GitHub repository, cloned it and pushed the v0.1 tag (the v0.1 commit itself was made by the AI assistant); had notebooks 01 and 02 run on the group's Anaconda setup (the AI assistant drove VS Code); gave the package versions used in requirements.txt |
| 30/11/2026 | Clement Adam | Review of module 1 (code and text): found flaws 6 to 9 in AI_AUDIT.md |
| 01/12/2026 | Clement Adam | Correction 1: chose and justified grouping shapes by surface gap (< 0.1% of the chord); reviewed and ran the code written by the AI assistant (prompt 2, fixes flaw 7) |
| 02/12/2026 | Clement Adam | Correction 2: chose the Blasius lower bound on CD and the removal of whole faulty files, with a physical justification; reviewed and ran the code written by the AI assistant (prompt 3, fixes the data part of flaw 9) |
| 02/12/2026 | Clement Adam | Correction 3: chose to measure the noise after removing faulty simulations and to report an RMS and a robust estimate, with the justification and the assumptions; reviewed and ran the code written by the AI assistant (prompt 4, fixes the module 1 part of flaw 6) |
| 02/12/2026 | Clement Adam | Correction 4: reviewed the two replacement sentences and their figures for notebook 01 and ran the notebook (prompt 5, fixes flaws 8 and 9) |
| 02/12/2026 | Pierre Bireaud | Module 2: chose and justified the split (20% test, seed 42, 5 GroupKFold folds by shape); splits.csv regenerated on the cleaned data and checked for leakage (prompt 6) |
| 02/12/2026 | Pierre Bireaud | Module 2: chose to compare model errors with both noise estimates by angle, to keep the test set out of intermediate tables, and to add a degree-2 polynomial and a decision tree (depth by CV); reviewed and ran notebook 02 (prompt 7, fixes the module 2 part of flaw 6) |
| 02/12/2026 | Clement Adam | Correction 5: chose to compute the mutual information on one averaged row per (shape, angle), to keep all inputs, to add geometric descriptors, and to study the inputs on the training split only; reviewed and ran notebook 01 (prompt 8) |
| 02/12/2026 | Adrien Corboliou | Checked the week 2 deliverables against the brief, reviewed the report drafted with the AI assistant, built the submission zip (prompt 9) |
| 02/12/2026 | Pierre Bireaud | Audit of notebook 02: traced the rows used by every cell and found flaws 13 and 14 (test set in the noise ceiling, nesting lost for the tree depth); corrected notebook 02 run on the group's setup |
| 02/12/2026 | Adrien Corboliou | Audit of the report and notebooks 01-02: checked every figure and claim against the notebook outputs and found flaws 15 to 17; corrected notebooks run on the group's setup |
| 07/12/2026 | All | Week 3: chose the main metric per target (R² for CL, MAE and median relative error for CD), organised the prompt log by week, decided to push to GitHub (prompt 10) |
| 07/12/2026 | Pierre Bireaud | Week 3: chose the grids and nested validation for the baselines (polynomial with Ridge, tree with absolute-error criterion for CD and CL/CD); notebook 02b run on the group's setup (prompt 11) |
| 07/12/2026 | Adrien Corboliou | Week 3: chose the ensemble models (gradient boosting, random forest on CL, voting), the loss per target, the grids and the inputs; notebook 03 run on the group's setup (prompt 12) |
| 08/12/2026 | Clement Adam | Week 3: decided to document feature selection as not useful (the MI selection drops the angle because of the duplicate bias) and not to filter more simulations; section 7b of notebook 01 (prompt 13) |
| 08/12/2026 | Pierre Bireaud | Week 3: audit of notebook 02b (flaws 20 to 22: grid edges and a useless hyperparameter, loss/metric mismatch, unsupported claims); chose the second grid and the two controls; second run on the group's setup (prompt 14) |
| 08/12/2026 | Adrien Corboliou | Week 3: audit of notebook 03 (flaws 24 to 27: unsupported technical claims, choices outside the nested loop, silent early stopping, grid edges); chose the evidence cells (option B); second run on the group's setup (prompt 15) |
| 08/12/2026 | Adrien Corboliou | Week 4: chose the neural network outside the course (MLP, nested grid, no early stopping, references) and, after flaw 28, the target scaling; notebook 04 run on the group's setup (prompt 16) |
| 08/12/2026 | Pierre Bireaud | Week 4: chose the test protocol (pre-registration, single evaluation, baselines, bootstrap by shape) and the final CL model on validation (polynomial); notebook 05 run on the group's setup (prompt 17) |
| 08/12/2026 | Clement Adam | Week 4: chose the comparison with the literature (effect of a random split measured on the training rows) and the descriptive error analysis; notebook 06 run on the group's setup (prompt 18) |
