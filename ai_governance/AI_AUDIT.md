# AI audit: flaws found in AI outputs

Each entry is a real mistake made by the AI assistant (Claude) during the project, with the check that exposed it and the fix. "Found by" says honestly who noticed it. Flaws 1-5 and 10-12 were caught by the assistant itself; flaws 6-9 by Clement Adam, 13-14 by Pierre Bireaud and 15-17 by Adrien Corboliou.

## Flaw 1 - Wrong description of the dataset size

- **Stage:** dataset selection (week 1)
- **AI output:** the assistant recommended the CFD dataset because it had "many more variables" than the airfoil noise dataset.
- **How it was found:** reading the dataset paper. There are only 8 CST coefficients plus the angle of attack, so 9 inputs.
- **Found by:** the assistant, when checking the paper.
- **Fix:** the specification states 9 inputs. To get more features for feature selection, physical geometric features can be computed from the coordinate files.

## Flaw 2 - Split by airfoil name would have leaked shapes into the test set

- **Stage:** specification and evaluation protocol
- **AI output:** the first evaluation plan grouped the rows by airfoil name.
- **How it was found:** counting distinct CST vectors in the CSV gave 1,915 shapes for 2,946 names. Notebook 02 shows that a name-based split puts 332 shapes in both train and test.
- **Found by:** data check run with the assistant.
- **Fix:** grouping by `geometry_id` (rounded CST coefficients), plus `check_no_leakage()` in `src/evaluation.py`.

## Flaw 3 - Non-reproducible geometry ids

- **Stage:** data preparation
- **AI output:** in the first analysis the assistant built the shape id with Python's `hash()` on a string.
- **How it was found:** `hash()` on strings changes between Python sessions, so the ids, and therefore the folds, would change at every run.
- **Found by:** the assistant, when writing `src/data_prep.py`.
- **Fix:** `pd.factorize(key, sort=True)`, which gives the same ids for the same data.

## Flaw 4 - False claim about negative drag predictions

- **Stage:** baseline notebook
- **AI output:** the notebook text said the linear regression "can predict a negative or almost zero drag".
- **How it was found:** the notebook counts predicted CD values at or below zero on each fold: there were 0 on all 5 folds.
- **Found by:** the assistant, when reading the notebook output.
- **Fix:** the text now says that nothing in a linear model forces CD > 0, reports the count, and keeps the clipping as a guard.

## Flaw 5 - Wrong position of the drag minimum

- **Stage:** exploratory analysis
- **AI output:** the notebook text said the median CD is lowest "around 0 deg".
- **How it was found:** the CD vs angle plot shows the minimum at -2 to -1 deg.
- **Found by:** the assistant, when comparing the text with the figure.
- **Fix:** text corrected. A first replacement added an explanation that was not supported by the data; it was replaced by an observation that can be checked on the plot (median CL crosses zero near -3 deg).

---

## Entries found by team members

## Flaw 6 - Model error compared with the wrong noise statistic

- **Stage:** baseline notebook (`02_splits_and_baseline.ipynb`, section 4)
- **AI output:** the notebook compared the RMSE of the linear regression with the *median* absolute difference between duplicate simulations, and concluded nothing about how close the baseline is to the best possible score.
- **How it was found:** an RMSE and a median of absolute differences are not the same statistic. If each simulation has a noise of standard deviation sigma, the difference between two duplicates has a root mean square of sigma x sqrt(2). Recomputed: sigma = 0.070 for CL and 0.012 for CD. The best reachable R² is then about 0.97 for CL and 0.35 for CD, against 0.957 and 0.135 for the linear regression.
- **Found by:** Clement Adam (review of module 1, 30/11/2026). Numbers reproduced with the AI assistant.
- **Nuance:** the noise is concentrated in a few pairs (the top 5% of pairs give 64% of the squared differences for CL and 47% for CD), so the 0.35 ceiling assumes the whole dataset is as noisy as the duplicates.
- **Fix:** module 1 part done (correction 3, 02/12/2026): `noise_level()` and `noise_by_aoa()` in `src/data_prep.py`, measured after the faulty simulations are removed, with two estimates. RMS: sigma = 0.0714 (CL), 0.0122 (CD), maximum R² = 0.969 and 0.322. Robust (1.4826 x median): sigma = 0.0081 and 0.0011, maximum R² = 0.9996 and 0.994. Module 2 part done the same day (prompt 7, Pierre Bireaud): notebook 02 now compares the CV RMSE of each baseline with both sigmas, overall and angle by angle. Overall the linear and polynomial models are 10 to 20% above the RMS noise (angle by angle the gap goes from about 2% to about 80%, see flaw 15); the RMSE is dominated by the same few simulations as the duplicate gaps, so robust metrics must be read alongside it.

## Flaw 7 - Rounding to 6 decimals lets near-identical shapes cross the train/test split

- **Stage:** data preparation (`src/data_prep.py`, `add_geometry_id`)
- **AI output:** shapes were grouped by rounding the 8 CST coefficients to 6 decimals, presented as enough to prevent leakage.
- **How it was found:** nearest-neighbour distance in CST space between test and training shapes. 81 test shapes have a training shape closer than 0.001, while the typical distance between neighbouring shapes is about 0.05. 22 shapes even have a neighbour closer than 0.000001: rounding split them because they fell on both sides of a rounding boundary.
- **Found by:** Clement Adam (review of module 1, 30/11/2026). Numbers reproduced with the AI assistant.
- **Nuance:** a random forest does not score better on these 81 test shapes than on the others (CL RMSE 0.090 vs 0.091; CD R² 0.05 vs 0.19), so this leak does not inflate the current scores. It is still a leak in principle and must be closed.
- **Fix:** done on 01/12/2026 (prompt 2 in PROMPT_LOG.md). Clement chose to compare the airfoil surfaces rebuilt from the CST coefficients instead of the coefficients themselves: two shapes whose surfaces differ by less than 0.1% of the chord, directly or through a chain, share one `geometry_id`. Result: 1,523 groups (largest: 4 distinct shapes). `check_geometry_grouping()` compares every pair of shapes by brute force: 0 close pairs are separated, against 413 with the old 6-decimal rounding. Same results on the group's Anaconda setup. After correction 2 removed 11 faulty files, the same test on the old rounding finds 410 separated pairs instead of 413.

## Flaw 8 - Unsupported claim that most airfoils are cambered

- **Stage:** exploratory analysis (`01_data_preparation.ipynb`, section 6)
- **AI output:** the text said most airfoils in the dataset are cambered, without showing it.
- **How it was found:** nothing in the notebook supported the claim.
- **Found by:** Clement Adam (review of module 1, 30/11/2026).
- **Check:** the claim turns out to be true: 87% of the shapes have CL > 0.05 at 0 deg, which a symmetric airfoil would not. But the 0.05 threshold is below the RMS noise of CL (0.07), so the median CL at 0 deg (0.264) and the 91% of shapes with CL > 0 are the safer evidence. The same sentence also linked the CD minimum to the zero-lift angle, which nothing supported.
- **Fix:** done on 02/12/2026 (correction 4, prompt 5 in PROMPT_LOG.md). A notebook cell now computes the figures per shape (1,482 shapes have a row at 0 deg), and the text only says that camber is common; the link with the CD minimum is removed.

## Flaw 9 - "Extreme values above 500" is one faulty simulation

- **Stage:** exploratory analysis (`01_data_preparation.ipynb`, section 5)
- **AI output:** the text said CL/CD has "a few extreme values (above 500)" caused by very small CD.
- **How it was found:** counting the rows: only one row is above 500 (CL/CD = 536); the next largest value is 88.
- **Found by:** Clement Adam (review of module 1, 30/11/2026).
- **Check:** the row (Eppler 378 at 5 deg, CL = 1.26, CD = 0.0023) is not a physical extreme but a faulty simulation: on the same shape CD jumps from 0.017 to 0.058 and back to 0.012 between consecutive angles.
- **Fix:** data part done on 02/12/2026 (prompt 3 in PROMPT_LOG.md). Clement chose a physical rule: a CD below the Blasius bound (2 x 1.328 / sqrt(Re) = 0.0084 at Re = 1e5) is impossible, and every file with such a value is removed entirely. 11 files and 104 rows are removed, Eppler 378 included; the largest CL/CD is now 62.1 and the smallest CD 0.0087. The wrong sentence of section 5 ("above 500") was rewritten on 02/12/2026 (correction 4): a cell now gives the quantiles of CL/CD after cleaning (median 16.9, 99th percentile 44.7, maximum 62.1).

## Flaw 10 - File names counted as distinct shapes in the threshold table

- **Stage:** choice of the grouping threshold (correction 1, module 1)
- **AI output:** to help Clement choose the threshold, the assistant gave a table where the "largest group" column was described as a number of shapes: 6 shapes at 0.1% of the chord, 12 at 0.2%, 35 at 0.3%.
- **How it was found:** when the same table was recomputed in notebook 01 with the final code, the largest groups held 4, 7 and 18 distinct shapes. The first table had counted file names, and several names describe the same shape.
- **Found by:** the assistant, when writing notebook 01.
- **Fix:** notebook 01 counts distinct shapes. Clement's justification for the 0.1% threshold does not depend on the exact figure (the groups still grow quickly above 0.2%), so the decision is unchanged.

## Flaw 11 - Outdated summary of notebook 01

- **Stage:** summary of `01_data_preparation.ipynb`
- **AI output:** after corrections 1 to 4, the summary still said "33,705 rows", "2,946 names" and "CL/CD has extreme values".
- **How it was found:** by the AI assistant, while preparing correction 5: the cleaned data has 33,601 rows and 2,935 names, and the largest CL/CD is 62.1.
- **Found by:** the AI assistant (02/12/2026).
- **Fix:** done on 02/12/2026 (correction 5): the summary now gives the raw and cleaned counts and says that no extreme CL/CD is left.

## Flaw 12 - Upper and lower surfaces swapped in an explanation

- **Stage:** preparation of correction 5 (explanation given to Clement, not in the code)
- **AI output:** the assistant wrote that the CST coefficients carrying the most information about CD were those of the lower surface (intrados), cst_5 to cst_8.
- **How it was found:** by the AI assistant, when writing the notebook: in `cst_surfaces()`, as in the authors' MATLAB code, coefficients 1-4 describe the lower surface and 5-8 the upper surface.
- **Found by:** the AI assistant (02/12/2026).
- **Fix:** the notebook says "upper-surface coefficients (`cst_5` to `cst_8`)". The code was always right.
- **Lesson:** a physical interpretation must be checked against the code that defines the variables.

## Flaw 13 - The test set was used to compute the noise ceiling

- **Stage:** baseline notebook (`02_splits_and_baseline.ipynb`, section 4), code written by the AI assistant
- **AI output:** the comparison with the noise called `noise_level(df)` and `noise_by_aoa(df)` on the whole data. Both use `duplicate_disagreement(df)`, which compares the `cl` and `cd` of every duplicate pair, and `noise_level` also computes the variance of the target on the whole data. The test targets were therefore read, although the notebook says the test set is not looked at before the final score, and a CV RMSE on training rows was compared with a sigma computed on training and test rows.
- **How it was found:** Pierre Bireaud listed, for every code cell of notebook 02, which rows the computation uses, following the calls into `src/data_prep.py` (review method suggested by the assistant, without pointing to the cells). Cells 15 and 17 were the only ones that read the test targets.
- **Found by:** Pierre Bireaud (02/12/2026).
- **Fix:** `noise_level(df[train])` and `noise_by_aoa(df[train])`. Effect: small, sigma RMS goes from 0.0714 to 0.0705 (CL) and from 0.01224 to 0.01216 (CD); the R² ceilings become 0.970 and 0.327. The conclusions do not change. The noise table of notebook 01 stays on the whole cleaned data, as a description of the dataset; it is not used to compare or choose models. The report says so.

## Flaw 14 - The nesting of the tree depth was lost in the comparison by angle

- **Stage:** baseline notebook (`02_splits_and_baseline.ipynb`, section 4), code written by the AI assistant
- **AI output:** the comparison by angle predicted every fold with `chosen[target]`, the depth chosen most often over the 5 outer folds. Fold k takes part in the choice made on the other folds, so it influences the depth it is then scored with: the nested cross-validation of section 2b was not kept in this cell.
- **How it was found:** Pierre Bireaud checked, for each hyperparameter, on which data it was chosen and on which data the model using it was scored, in every cell where it is used.
- **Found by:** Pierre Bireaud (02/12/2026).
- **Fix:** each fold k is now predicted with the depth chosen without fold k (`tree_cv[target]["max_depth"]` of that fold). Effect: none for CL (depth 10 in every fold); for CD (depths 4, 4, 4, 6, 6) at most 0.0003 on the RMSE of an angle. A method error that does not change the conclusions.

## Flaw 15 - Wrong figures in the report and the notebooks

- **Stage:** week 2 report and notebooks 01-02, text written by the AI assistant
- **AI output and check:**
  - "the robust noise is 5 to 10 times lower than every model error": RMSE / robust sigma is 9.3 to 14 for the non-trivial models.
  - "the CST coefficients look 2 to 4 times more informative about CD" on raw rows: the ratios of notebook 01 were 2.8 to 4.8.
  - "stacked on the CST, the VIF of the geometric descriptors exceeds 100": only the maximum thickness does (185); the others are 59.9, 5.4 and 1.6.
  - "10 to 20% above the RMS noise at every angle" (notebook 02, report, flaw 6 of this file): true overall, but angle by angle the gap goes from about 2% to about 80%.
  - "about half of the squared gaps" (notebook 01): 46% for CD but 64% for CL.
  - standard deviations "0.002 to 0.026" on R²: the mean predictor, in the same table, has 0.0005.
  - a reference to "section 3" for the faulty simulations, which are in section 2.
- **How it was found:** Adrien Corboliou matched every figure of the report with the notebook output that produces it and recomputed the ratios (review method suggested by the assistant, without pointing to the sentences).
- **Found by:** Adrien Corboliou (02/12/2026).
- **Fix:** every sentence corrected in the report and the notebooks; the ratios are now printed by the notebooks.

## Flaw 16 - Claims without evidence in the notebooks

- **Stage:** report and notebooks 01-02, text written by the AI assistant
- **AI output and check:**
  - The shuffled-CD control was presented as evidence of the duplicate bias, but it is run on the averaged cases, and averaging also reduces the noise, so two effects were mixed.
  - "The CST coefficients matter together more than one by one": the mutual information tests one input at a time; no cell showed it.
  - "The angle carries most of the information": for CD it is first (0.18) but only slightly ahead of cst_6 (0.14).
  - "Above 0.2% the chaining merges different airfoils": the table only shows that the groups grow.
  - CL/CD = 536, the spread over 30 random draws (0.008) and the shares of the 5% largest errors (64% / 52%) were in the text but computed by no cell, so "every figure comes from the notebooks" was false.
- **How it was found:** Adrien Corboliou looked, for every claim of the report, for the cell that proves it.
- **Found by:** Adrien Corboliou (02/12/2026).
- **Fix:** notebook 01 now separates the two effects (mutual information on raw rows, on one row per case without mean, and with mean: removing duplicates alone divides it by 2.3 to 4.1), explains what the control checks, prints CL/CD = 535.7, and carries an audit note on the 0.2% statement next to Clement's decision. Notebook 02 computes the 30 draws and the error shares. The unproven sentences are removed or reworded in the report.

## Flaw 17 - The report said the test set was untouched, and missed two caveats

- **Stage:** week 2 report, text written by the AI assistant
- **AI output and check:** the report said the test set is not used before the final evaluation, but the noise table, the noise figure, the target figure and the "Targets" paragraph use all 33,601 cleaned rows, test shapes included. It also did not say that the test set is cleaned with the Blasius rule (so test scores only apply to simulations that pass it, as notebook 01 requires), nor that the median relative error excludes |CL| <= 0.05 and |CL/CD| <= 1.
- **How it was found:** Adrien Corboliou compared the data used by each statement with the rules written in the notebooks and in `src/evaluation.py`.
- **Found by:** Adrien Corboliou (02/12/2026).
- **Fix:** the descriptive statistics on the whole cleaned data are declared as such in the report and in notebook 01 (they are not used to choose or tune a model; the comparison with the models uses the training rows, flaw 13); the two caveats are added to the report.

## Flaw 18 - The tuned tree was said to be the best baseline for CL/CD

- **Stage:** notebook `02b_grid_search_baselines.ipynb`, section 4 (text written by the AI assistant before the run on our setup)
- **AI output:** "the tuned tree has the lowest MAE of all baselines" for CD and CL/CD, and "the reference to beat is ... the tuned tree for CD and CL/CD".
- **How it was found:** by the AI assistant, when reading the results table again: for CL/CD the polynomial of degree 2 has a lower MAE (5.59) than the tuned tree (5.80). The text also said the run takes "about half an hour"; it took about 5.5 hours on our setup.
- **Found by:** the AI assistant (07/12/2026).
- **Fix:** the text now says the tree is the best baseline for CD only, the references to beat are the polynomial for CL and CL/CD and the tree for CD, and the real run time is given.

## Flaw 19 - Figures of the test run copied as if they were ours

- **Stage:** notebook `03_advanced_models.ipynb`, section 6 (text written by the AI assistant from its own test run, before the run on our setup)
- **AI output:** "MAE 0.0071 ... median relative error of about 6%" for CD, and "gradient boosting predicts 1,000 rows in about 10 ms".
- **How it was found:** by the AI assistant, when checking the text against the outputs of the run on our setup: the MAE is 0.0070 (5.6%), and the prediction time is 70 to 130 ms on our computer. Timings depend on the machine and must never be copied from another run.
- **Found by:** the AI assistant (08/12/2026).
- **Fix:** the text now gives the figures of our run.

## Flaw 20 - Grid edges not reported, and a hyperparameter with no effect

- **Stage:** notebook `02b_grid_search_baselines.ipynb` (first version), code and text written by the AI assistant from Pierre's grid
- **AI output:** the notebook never said when a chosen value sat on the edge of the grid: `alpha` = 0.001 for CL/CD (lower edge, 5 folds out of 5), `min_samples_leaf` = 50 for CD (upper edge, 5 folds out of 5), degree 3 with `alpha` = 1000 in one fold of CD. It also tuned `min_samples_split` in [10, 20, 50] without noticing that, with leaves of at least 10 rows, a node needs 20 rows to be split anyway: the values 10 and 20 (and all three with leaves of 50) give the same trees, so the grid fitted the same trees three times and "10 was chosen" means nothing.
- **How it was found:** Pierre Bireaud compared every chosen value with the bounds of the grid and checked what each hyperparameter can change (review method suggested by the assistant, without pointing to the values).
- **Found by:** Pierre Bireaud (08/12/2026).
- **Fix:** new grids decided by Pierre (prompt 14): `alpha` from 0 to 10,000; tree `max_depth` [7, 10, None] and `min_samples_leaf` [20, 50, 100, 200], without `min_samples_split` (12 combinations instead of 60). The notebook now flags the edges in its output.

## Flaw 21 - The polynomial was tuned on a metric that its loss does not target

- **Stage:** notebook 02b, design of the comparison (AI assistant)
- **AI output:** the Ridge polynomial, which minimises the squared error (it predicts a mean), was tuned and compared on the MAE for CD and CL/CD (which rewards a median), without saying so. The tuned polynomial was then no better than the week 2 one on CD (MAE 0.0096 against 0.0095), and the "best baseline for CD" was a tree that minimises the absolute error, compared with squared-loss models.
- **How it was found:** Pierre Bireaud listed, for every model and target, the loss minimised in training and the metric used to choose it.
- **Found by:** Pierre Bireaud (08/12/2026).
- **Fix:** the notebook now states the mismatch and its consequence (a squared-loss model cannot be tuned towards the MAE), and that the models of notebook 03 must use an absolute loss on CD and CL/CD for a fair comparison, as the gradient boosting does.

## Flaw 22 - Claims of section 4 not supported by the outputs

- **Stage:** notebook 02b, section 4 (text written by the AI assistant)
- **AI output and check:** "Ridge barely changes the scores" (false for CD: R² 0.176 to 0.150); "the tuned tree improves on the week 2 tree" for CL/CD (true for the MAE only; RMSE and R² get worse); "stays behind the polynomial" (gap of 0.21, about the spread across folds); "most of the gain comes from the absolute-error criterion rather than from the grid" (no cell tested it); "the chosen parameters are stable" (partly false: depth 10 in 4 folds of CD, but None in the final choice); "each grid point is fitted 4 times" (the final 5-fold search is extra); the selection metric copied by hand instead of derived from `SELECTION_SCORING`; bar charts with truncated axes that exaggerate the gaps.
- **How it was found:** Pierre Bireaud matched every sentence of section 4 with the outputs.
- **Found by:** Pierre Bireaud (08/12/2026).
- **Fix:** section 4 rewritten from the new run; two control trees added on CD (absolute criterion without tuning, squared criterion with tuning), which show that the gain needs both the criterion and the large leaves; metric derived from `SELECTION_SCORING`; axes start at 0 with the values written on the bars.

## Flaw 23 - A notebook cell overwritten when inserting new cells

- **Stage:** notebook 02b, second version (edit by the AI assistant)
- **AI output:** when inserting the two control cells, the assistant replaced cells by their old index, so the cell that builds the comparison table was overwritten and the figure cell failed (`NameError: all_scores`).
- **How it was found:** by the AI assistant, in its own test run, after the notebook had already been started on our setup; that run was stopped and restarted with the fixed file.
- **Found by:** the AI assistant (08/12/2026).
- **Fix:** the comparison cell restored; the notebook is checked end to end before each run on our setup.

## Flaw 24 - Technical claims of notebook 03 that no cell supported

- **Stage:** notebook `03_advanced_models.ipynb` (first version) and the assistant's explanations before Adrien's decision
- **AI output and check:** "`GradientBoostingRegressor` is about 20 times slower with the absolute loss" (never measured; Adrien measured about 12 times); "the geometric descriptors brought no gain in the exploration" (the exploration was in the conversation, not in any notebook); "a forest with the absolute criterion would be too slow" (not measured); "the polynomial pulls the prediction towards the aberrant values" and "the gradient boosting ignores the aberrant simulations" (hypotheses presented as facts); prediction times measured once without warm-up (the voting model appeared faster than its own boosting part); 45 minutes of tuning compared with 5.5 hours of notebook 02b, which used grids of a different size.
- **How it was found:** Adrien Corboliou looked for the cell proving every technical claim and explanation (review method suggested by the assistant, without pointing to the sentences).
- **Found by:** Adrien Corboliou (08/12/2026).
- **Fix:** new sections 5b (timing of the two implementations: about 8 times on our setup), 5c (geometric descriptors: almost no change for CL and CD, a small and not conclusive gain for CL/CD, so "no gain" was too strong) and 5d (error on the CD-spike rows against the other rows: the absolute loss is worse on the spike rows and much better on the others, which supports the explanation; the voting result is explained as an average only). Prediction times measured as a median of 20 calls after a warm-up.

## Flaw 25 - Choices made outside the nested loop presented as protected

- **Stage:** notebook 03 and prompt 12 of this log (text written by the AI assistant)
- **AI output:** "no hyperparameter is chosen outside the nested loop", and the polynomial of the voting model "fixed beforehand (alpha = 1, since notebook 02b showed that alpha barely changes the scores)". Notebook 02b chose 31.6, 316 and 0.001, never 1; and the loss per target, the families of models, the grids and the inputs were chosen after looking at results on the same validation folds.
- **How it was found:** Adrien Corboliou listed every value fixed outside the grid and where it came from.
- **Found by:** Adrien Corboliou (08/12/2026).
- **Fix:** the notebook now says what the nesting protects (the grid values) and what it does not (the earlier choices), that the scores may be slightly optimistic, and that the test set is the real control; `alpha = 1` is described as a fixed, untuned choice.

## Flaw 26 - Early stopping active without being stated, on a split that ignores the shapes

- **Stage:** notebook 03 (code written by the AI assistant)
- **AI output:** `HistGradientBoostingRegressor` was used with its default `early_stopping="auto"`, which switches on above 10,000 rows and sets aside 10% of the training rows drawn at random, ignoring the grouping by shape. It never stopped before 300 trees, but those rows were not used for training, and the split broke the project's grouping rule.
- **How it was found:** Adrien Corboliou read the default parameters of the model in the scikit-learn documentation and checked the number of trees actually fitted.
- **Found by:** Adrien Corboliou (08/12/2026).
- **Fix:** `early_stopping=False` everywhere, and the defaults that matter (`l2_regularization=0`, `max_leaf_nodes=31`) written in the notebook.

## Flaw 27 - Grid edges partly reported and a noise ceiling computed with the test rows

- **Stage:** notebook 03, section 6 (text written by the AI assistant)
- **AI output:** only "300 trees" was reported as an edge, although with two values per parameter every choice is on an edge (learning rate 0.03 for CD and 0.1 elsewhere; leaves of 5 rows for the forest in every fold); and CL was said to be "close to the noise ceiling (0.97)" from notebook 01, computed on all rows including the test set.
- **How it was found:** Adrien Corboliou compared the chosen values with the grids and traced where the ceiling came from.
- **Found by:** Adrien Corboliou (08/12/2026).
- **Fix:** the output flags every edge, the text explains that two-value grids put every choice on an edge, and the ceiling now comes from notebook 02 (training rows only, about 0.970).

## Flaw 28 - Turning off early stopping presented as enough to train the network

- **Stage:** options given for prompt 16 (text written by the AI assistant)
- **AI output:** the options for the neural network implied that with `early_stopping=False` the network would train up to `max_iter`. In fact `MLPRegressor` also stops when the training loss improves by less than `tol = 1e-4` for 10 epochs; this threshold is absolute, and the squared error of CD is already about 1e-4, so the networks for CD stopped after about 15 epochs (one-fold test: MAE 0.0157, R² -1.01, against MAE 0.0101 and R² 0.08 with a standardised target).
- **How it was found:** the assistant ran the decided pipeline on one fold before the full grid and printed the number of epochs and the scores per target.
- **Found by:** the AI assistant (08/12/2026), before the run on the group's setup.
- **Fix:** Adrien chose to standardise the target as well (`TransformedTargetRegressor`, option A of prompt 16); notebook 04 prints the number of epochs of the final networks and scores the same networks without the target scaling as a control.

## Flaw 29 - Grid edges of the neural network partly reported

- **Stage:** notebook 04, section 5 (text and code written by the AI assistant)
- **AI output:** "a learning rate of 0.001 on the lower edge in every case". Per fold, CD chose 0.01 (upper edge) in 4 folds and CL/CD in 2; the final `alpha` of CL/CD (1e-4, lower edge) was chosen in no fold; the largest network (128, 64) chosen for CD was not flagged, because `edge_note` ignores the architectures and is not applied to the final choices.
- **How it was found:** Adrien Corboliou compared the per-fold choices printed in section 1 with the sentence of section 5.
- **Found by:** Adrien Corboliou, using a second AI assistant as an independent reviewer; checked against the notebook outputs by the project's AI assistant (10/12/2026).
- **Fix:** section 5 now lists the edges per target, per fold and for the final choice, and says what `edge_note` does not check.

## Flaw 30 - A control presented as proof of the cause

- **Stage:** notebook 04, section 3, and the report (text written by the AI assistant)
- **AI output:** the control without target scaling "checks the reason of option A on all folds". Its parameters were chosen for the scaled model on all 5 folds (scores not nested), and for CD they include `alpha` = 1: with the unscaled target, this penalty dominates the squared error and the network predicts almost a constant (one-fold check: R² -0.0003 with the default threshold, 0.0000 with `tol` = 1e-9 and 143 epochs), so the control does not isolate the stopping threshold.
- **How it was found:** Adrien Corboliou reran CD without scaling with `alpha` = 1 and 1e-4, with and without the stopping threshold.
- **Found by:** Adrien Corboliou, using a second AI assistant as an independent reviewer; the one-fold runs were reproduced by the project's AI assistant (10/12/2026).
- **Fix:** the control is described as not conclusive in the notebook and the report; the reason for the target scaling rests on the first one-fold test, stated as such.

## Flaw 31 - Causes written as facts

- **Stage:** notebook 04, section 5, the report and the slides (text written by the AI assistant)
- **AI output:** the squared loss "pulls its predictions towards the high drag values"; "for the same reason" the network has the highest CD R²; "for CD the loss matters more than the model". No cell tests the first two; the polynomial also minimises a squared error and the R² gap is within the spread across folds; the untuned tree with the absolute criterion (0.0116) shows that the absolute loss alone is not enough.
- **How it was found:** Adrien Corboliou looked for the cell that proves each "because".
- **Found by:** Adrien Corboliou, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** written as hypotheses; the conclusion now says that the absolute loss combined with large leaves mattered more than the family of model, which the controls of notebook 02b support.

## Flaw 32 - An unmeasured cause for the runtime

- **Stage:** notebook 04, section 5 (text written by the AI assistant)
- **AI output:** "the likely cause, not measured, is too many threads", and "6 and 15 min on the assistant's machine". The CL/CD grid took 3.5 times longer than CD with smaller networks, which a hardware cause would not explain; the assistant's times appear in no output.
- **How it was found:** Adrien Corboliou compared the times of the three targets.
- **Found by:** Adrien Corboliou, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** only the measured times are given; the cause is left open (the number of epochs per configuration is not kept).

## Flaw 33 - A test described but absent from the notebook

- **Stage:** notebook 04 header and the report (text written by the AI assistant)
- **AI output:** "the network stopped after about 15 epochs with a negative R²" as the reason for option A, with no cell that shows it.
- **How it was found:** Adrien Corboliou looked for the corresponding cell and reproduced 14 epochs with `alpha` = 1e-4.
- **Found by:** Adrien Corboliou, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** the header and the report say that this test was run by the assistant on one fold outside the notebooks (option A of prompt 19: text only, no new cell).

## Flaw 34 - Universal approximation cited for the wrong activation

- **Stage:** notebook 04, report and comprehension sheets (text written by the AI assistant)
- **AI output:** "can approximate any continuous function" with Hornik (1989, 1991) as the reference, for a network using ReLU. These results concern bounded activations; ReLU is not bounded.
- **How it was found:** Adrien Corboliou checked the hypotheses of the cited theorems against the activation used.
- **Found by:** Adrien Corboliou, using a second AI assistant as an independent reviewer; reference checked by the project's AI assistant (10/12/2026).
- **Fix:** Leshno, Lin, Pinkus and Schocken (1993), Neural Networks 6(6), 861-867: a network with a non-polynomial activation (ReLU included) can approximate any continuous function; Hornik kept as the earlier result for bounded activations.

## Flaw 35 - "Run once" while the test was run three times

- **Stage:** notebook 05 pre-registration and the report (text written by the AI assistant)
- **AI output:** "This notebook is run once" and, in the report, "its single run". The test code was run by the assistant on its own copy of the data to check it, then by Pierre, then once more to save the outputs with the interpretation; the first commit holding notebook 05 (22:51 on 08/12) is after the test, so git does not prove that the pre-registration came first.
- **How it was found:** Pierre Bireaud crossed the prompt log (prompt 17), the file times and the git history.
- **Found by:** Pierre Bireaud, using a second AI assistant as an independent reviewer; checked by the project's AI assistant (10/12/2026).
- **Fix:** the notebook and the report give the real number of runs (same fixed choices, identical scores) and say that the pre-registration was not committed before the run. Next time, commit the pre-registration before running the test.

## Flaw 36 - Validation and test compared with the wrong interval

- **Stage:** notebook 05, section 5, and the report (text written by the AI assistant)
- **AI output:** "the validation value lies inside the interval… nothing suggests that the choices were tuned". The bootstrap interval measures the uncertainty due to the test shapes (width 0.015 in R² for CL, eight times the spread across folds), not whether the validation was optimistic; no threshold had been fixed before the run.
- **How it was found:** Pierre Bireaud compared the width of the interval with the spread across folds, and compared the validation/test gap of the final models with the gap of the untuned baselines.
- **Found by:** Pierre Bireaud, using a second AI assistant as an independent reviewer; checked by the project's AI assistant (10/12/2026). One figure of the audit was corrected in the check: the MAE gap of the final CD model is +0.7%, not +1.4%.
- **Fix:** the argument is removed; the text says that the untuned baselines also score slightly worse on the test, with a value from the notebook output, and that no threshold was fixed (option A: text only).

## Flaw 37 - Figures in the text that no cell computes

- **Stage:** notebook 05, section 5, the report and the slides (text written by the AI assistant)
- **AI output:** "84% of them have a CD above 0.04" for the band of CL/CD, and "the model predicts about 0.024 for most of them". Both were computed outside the notebooks; with another definition of the band the share is 82% (621 rows), and only 52% of the predictions for high-CD rows lie between 0.02 and 0.03.
- **How it was found:** Pierre Bireaud recomputed them from `results/test_predictions.csv`.
- **Found by:** Pierre Bireaud, using a second AI assistant as an independent reviewer; checked by the project's AI assistant (10/12/2026).
- **Fix:** the figures are removed from the notebook; where a count remains in the report it is labelled as counted from `results/test_predictions.csv`.

## Flaw 38 - The gain over the polynomial given on one side only

- **Stage:** notebook 05, section 5, and the report (text written by the AI assistant)
- **AI output:** "the gain over the polynomial is real" from the MAE and the median relative error only. For R², the paired difference is negative and its interval excludes 0 (CD -0.18 to -0.11, CL/CD -0.058 to -0.020).
- **How it was found:** Pierre Bireaud read every interval of `results/test_scores.csv`.
- **Found by:** Pierre Bireaud, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** both sides are given with their intervals.

## Flaw 39 - Parameters hidden in the printed models (minor)

- **Stage:** notebook 05, section 1 (code written by the AI assistant)
- **AI output:** the printed model for CL/CD does not show the learning rate 0.1 and the leaves of 20 rows, because they equal the scikit-learn defaults.
- **How it was found:** Pierre Bireaud compared the printed models with `results/ensemble_final_params.json`.
- **Found by:** Pierre Bireaud, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** the text of section 1 names them (option A: no change to the code).

## Flaw 40 - Errors said to grow with the angle, in absolute terms only

- **Stage:** notebook 06, section 4, and the report (text written by the AI assistant)
- **AI output:** "errors grow with the angle of attack… CD and CL/CD follow the same trend; higher angles approach separation, which is harder to predict". The absolute error follows the size of the target; in relative terms the error of CL and CL/CD falls with the angle and that of CD stays between 4% and 6%.
- **How it was found:** Clement Adam computed the relative error by angle from `results/test_predictions.csv`.
- **Found by:** Clement Adam, using a second AI assistant as an independent reviewer; recomputed by the project's AI assistant with the project's rule (|CL| > 0.05): CL about 11% at -4° to 5% at 8°, CL/CD about 18% to 7.5% (the audit's starting values, 14.7% and 23.1%, were not reproduced) (10/12/2026).
- **Fix:** both absolute and relative trends are given (option A: relative values labelled as recomputed outside the notebook); "harder to predict" is removed.

## Flaw 41 - "Not isolated spikes" without the base rate

- **Stage:** notebook 06, section 4, and the report (text written by the AI assistant)
- **AI output:** spike rows are "only 17% of the 1% largest CD errors", read as evidence that the largest errors are not spikes. Spike rows are 1.15% of the test rows, so 17% is about 15 times their share, and the share depends on the factor of the rule (0% with 5, 39% with 2, 57% with 1.5).
- **How it was found:** Clement Adam compared with the base rate and varied the factor.
- **Found by:** Clement Adam, using a second AI assistant as an independent reviewer; checked by the project's AI assistant (the 69 largest errors fall on 58 shapes, not 65 as in the audit) (10/12/2026).
- **Fix:** the text gives the base rate and the sensitivity to the factor, and draws no firm conclusion.

## Flaw 42 - Comparison with Kulkarni through our interval

- **Stage:** notebook 06, section 4, and the report (text written by the AI assistant)
- **AI output:** "his MLP and KAN lie inside our interval"; "with a random split, our models score in the same range". Our interval measures the variability of our test shapes, not his; his rows (30,439 after removing duplicates) and split differ; "same range" was not defined.
- **How it was found:** Clement Adam compared with the paper and with flaw 36.
- **Found by:** Clement Adam, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** the interval argument is removed; both row removals are given; our random-split scores are given with their numbers. Reserve not checked by the project's assistant: the audit notes that Kulkarni's table is titled "accuracy" and only the KAN R² is named as such in the text.

## Flaw 43 - Size of the split effect not given

- **Stage:** notebook 06, section 4, the report and the slides (text written by the AI assistant)
- **AI output:** "the split changes the conclusions, not only the scores". For CL the inflation is +0.0007 for the polynomial and +0.0042 for gradient boosting, and the change of rank is 0.001, below the spread across folds (about 0.003); the mechanism (other angles, near-duplicate files) was not measured.
- **How it was found:** Clement Adam reran the random split with 5 seeds and a split by file (not reproduced by the project's assistant).
- **Found by:** Clement Adam, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** the size is given; the ranking change is called very small; the mechanism is a hypothesis.

## Flaw 44 - A post-hoc check written as proof

- **Stage:** notebook 06, section 3 and 4, the report and the slides (text written by the AI assistant)
- **AI output:** "no model of the 9 inputs can predict them, and the absolute loss rightly ignores them". The check was added after the first run (prompt 18) without saying so in the notebook; its thresholds were set while looking at the test figure; 36% of the cases are not shown to be irreproducible, and the share depends on the threshold 0.03 (21% with 0.02, 74% with 0.035).
- **How it was found:** Clement Adam read prompt 18 and varied the threshold.
- **Found by:** Clement Adam, using a second AI assistant as an independent reviewer; thresholds checked by the project's AI assistant (10/12/2026).
- **Fix:** the check is labelled as added after the test, its sensitivity is given, and the conclusion is written as a hypothesis.

## Flaw 45 - "No clear trend" for thickness

- **Stage:** notebook 06, section 4, and the report (text written by the AI assistant)
- **AI output:** "thickness shows no clear trend". The thinnest quarter has the largest CD error (0.0014 against 0.0009 to 0.0011) and CL/CD shows a U shape.
- **How it was found:** Clement Adam read the quartile table of the notebook.
- **Found by:** Clement Adam, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** the pattern is described; the text says that thickness and camber are not controlled for each other.

## Flaw 46 - Minor details of notebook 06

- **Stage:** notebook 06 (text written by the AI assistant)
- **AI output:** quartiles described as "of the test shapes" while computed on the rows; noise ceiling of CD "about 0.33" without saying it is the value on the training rows (0.32 on all data in the report).
- **How it was found:** Clement Adam read the code and compared with the report.
- **Found by:** Clement Adam, using a second AI assistant as an independent reviewer (10/12/2026).
- **Fix:** both are stated precisely.
