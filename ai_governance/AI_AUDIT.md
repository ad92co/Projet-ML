# AI audit: flaws found in AI outputs

Each entry is a real mistake made by the AI assistant (Claude) during the project, with the check that exposed it and the fix. "Found by" says honestly who noticed it. "Verified by" is signed by the team member who reran the check and owns the fix. The brief asks for at least one flaw caught by each student: add your own entries as you review the AI's work.

## Flaw 1 - Wrong description of the dataset size

- **Stage:** dataset selection (week 1)
- **AI output:** the assistant recommended the CFD dataset because it had "many more variables" than the airfoil noise dataset.
- **How it was found:** reading the dataset paper. There are only 8 CST coefficients plus the angle of attack, so 9 inputs.
- **Found by:** the assistant, when checking the paper. **Verified by:**
- **Fix:** the specification states 9 inputs. To get more features for feature selection, physical geometric features can be computed from the coordinate files.

## Flaw 2 - Split by airfoil name would have leaked shapes into the test set

- **Stage:** specification and evaluation protocol
- **AI output:** the first evaluation plan grouped the rows by airfoil name.
- **How it was found:** counting distinct CST vectors in the CSV gave 1,915 shapes for 2,946 names. Notebook 02 shows that a name-based split puts 332 shapes in both train and test.
- **Found by:** data check run with the assistant. **Verified by:**
- **Fix:** grouping by `geometry_id` (rounded CST coefficients), plus `check_no_leakage()` in `src/evaluation.py`.

## Flaw 3 - Non-reproducible geometry ids

- **Stage:** data preparation
- **AI output:** in the first analysis the assistant built the shape id with Python's `hash()` on a string.
- **How it was found:** `hash()` on strings changes between Python sessions, so the ids, and therefore the folds, would change at every run.
- **Found by:** the assistant, when writing `src/data_prep.py`. **Verified by:**
- **Fix:** `pd.factorize(key, sort=True)`, which gives the same ids for the same data.

## Flaw 4 - False claim about negative drag predictions

- **Stage:** baseline notebook
- **AI output:** the notebook text said the linear regression "can predict a negative or almost zero drag".
- **How it was found:** the notebook counts predicted CD values at or below zero on each fold: there were 0 on all 5 folds.
- **Found by:** the assistant, when reading the notebook output. **Verified by:**
- **Fix:** the text now says that nothing in a linear model forces CD > 0, reports the count, and keeps the clipping as a guard.

## Flaw 5 - Wrong position of the drag minimum

- **Stage:** exploratory analysis
- **AI output:** the notebook text said the median CD is lowest "around 0 deg".
- **How it was found:** the CD vs angle plot shows the minimum at -2 to -1 deg.
- **Found by:** the assistant, when comparing the text with the figure. **Verified by:**
- **Fix:** text corrected. A first replacement added an explanation that was not supported by the data; it was replaced by an observation that can be checked on the plot (median CL crosses zero near -3 deg).

---

## Entries found by team members

(Add here the flaws each of you finds when reviewing the AI's code or text.)
