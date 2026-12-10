# Prompt log

The brief asks for 4 to 6 high-stakes interactions with an LLM, at least one per student, showing how the prompt constrained the model (data schema, assumptions, leakage guardrails). The log is organised by project week; each week lists its main prompts first. Prompts and decisions are copied as they were sent. They were typed by Adrien Corboliou on the group's computer, with the member concerned present; the decisions are that member's.

# Week 2 - Data preparation and baseline

## Main prompts (6)

| # | Member | Topic |
|---|---|---|
| 2 | Clement Adam | Grouping shapes by surface distance (leakage between train and test) |
| 3 | Clement Adam | Faulty simulations (Blasius bound) |
| 8 | Clement Adam | Inputs analysis on the training split only |
| 6 | Pierre Bireaud | Train/test split and folds |
| 7 | Pierre Bireaud | Noise comparison, test set policy, new baselines |
| 9 | Adrien Corboliou | Week 2 deliverables and report |

## Entries

### Prompt 2 - Correction 1: group shapes by surface distance

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 01/12/2026. Typed by Adrien Corboliou on the group's computer, with Clement present; the decision is Clement's.
- **Goal:** replace the 6-decimal rounding of the CST coefficients, which separated near-identical shapes between train and test (flaw 7).
- **How the prompt was built:** the assistant proposed a framed prompt (context, decision, constraints, expected output) and, on request, three threshold options with figures (CST distance 0.001, CST distance 0.01, surface gap 0.1% of the chord). Clement chose the third option and wrote the decision below. The framed prompt, with its decision line set to this option, was:

  ```
  Contexte : module 1 (préparation des données), fichier src/data_prep.py,
  fonction add_geometry_id. Données : 33 705 lignes, colonnes airfoil (str),
  aoa (int, -4 à 8), cl, cd, cl_cd (float), cst_1 à cst_8 (float, décrivent
  la forme). Une même forme apparaît sous plusieurs noms et à plusieurs
  incidences. Aujourd'hui, geometry_id regroupe les formes en arrondissant
  les CST à 6 décimales, ce qui sépare des formes quasi identiques
  (81 formes du test ont un voisin du train à moins de 0,001).

  Décision : je regroupe deux formes si l'écart maximal entre leurs
  surfaces reconstruites est inférieur à 0,1 % de corde, y compris en
  chaîne, parce que [justification ci-dessous].

  Contraintes :
  - les identifiants doivent être identiques à chaque exécution ;
  - ne jamais utiliser cl, cd ou cl_cd pour regrouper (ce sont les cibles) ;
  - scikit-learn 1.7.2, pandas 2.3.3, numpy 2.3.5 ;
  - pas de double boucle Python sur les formes ;
  - ne modifie que add_geometry_id, garde la même signature et le même nom
    de colonne geometry_id pour ne pas casser les notebooks 02 et 03.

  Attendu :
  1. la fonction modifiée, commentée ligne par ligne ;
  2. un test qui vérifie qu'aucune paire de formes sous le seuil
     n'a deux geometry_id différents ;
  3. le nombre de groupes obtenu et la taille du plus gros groupe ;
  4. ce qui pourrait mal tourner avec cette méthode.
  ```

- **Clement's decision (verbatim):**

  ```
  Clément veut choisir l'option C et voici sa justification : Deux formes dont les surfaces diffèrent de moins de 0,1 % de corde sont considérées comme identiques : c'est l'ordre de grandeur de l'écart entre deux fichiers d'un même profil (98,8 % des paires de même nom sont sous ce seuil), et au-delà de 0,2 % le regroupement en chaîne fusionne des profils différents.
  ```

  The wording of the justification follows a sentence proposed by the assistant; Clement adopted it as his own.
- **Constraints given to the model:** data schema; targets must not be used for grouping; reproducible ids; package versions; no double Python loop; same function name and column.
- **What came back:** `cst_surfaces()` (surfaces rebuilt with the dataset authors' CST formula), a new `add_geometry_id()` (surface gap below 0.1% of the chord, chained with `connected_components`), an independent brute-force test `check_geometry_grouping()`, an updated section 3 of notebook 01, and the limits of the method (401 chord points, zero trailing-edge thickness, chaining). 1,523 groups, largest group of 4 distinct shapes, 0 close pairs separated (413 with the old rounding). The function signature changed from `decimals` to `tol`, so the threshold table of notebook 01 was rewritten too.
- **What we kept, changed or rejected, and why:** Clement reviewed the code, ran notebook 01 on the group's Anaconda setup (same 1,523 groups) and kept everything as is. The assistant found an error in its own threshold table while doing this work (flaw 10).

### Prompt 3 - Correction 2: faulty simulations

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 01/12/2026. Typed by Adrien Corboliou on the group's computer, with Clement present; the decision is Clement's.
- **Goal:** detect the faulty simulations (such as Eppler 378 at 5 deg, CL/CD = 536) and decide what to do with them (flaw 9).
- **How the prompt was built:** the assistant proposed a framed prompt and, on request, two detection rules with figures: P, a physical lower bound on CD (Blasius, 11 rows); S, CD spikes compared with the neighbouring angles (353 rows). It also listed three treatments: remove the rows, remove the whole files, or keep and flag them. The framed prompt sent with Clement's decision was:

  ```
  Contexte : module 1, fichier src/data_prep.py (fonction clean) et notebook
  01_data_preparation.ipynb. Données : 33 705 lignes, une ligne par fichier
  de profil (airfoil) et par incidence (aoa, -4 à 8), cibles cl et cd, à
  Re = 1e5. Une ligne a CL/CD = 536 (Eppler 378, aoa = 5, cd = 0,0023) :
  c'est une simulation défaillante. 11 lignes ont un CD inférieur à la
  borne de Blasius (2,656/racine(Re) = 0,0084) et 353 lignes ont un CD
  plus de 3 fois plus grand ou plus petit que la moyenne de leurs deux
  voisins.

  Décision : je détecte les simulations défaillantes avec la règle P, et je
  retire tous les fichiers concernés, parce que [justification ci-dessous].

  Contraintes :
  - la règle n'utilise que la courbe de chaque fichier pris seul, jamais
    le découpage train/test ;
  - elle est appliquée à tout le jeu de données, avant le découpage ;
  - afficher combien de lignes, de fichiers et de geometry_id sont
    concernés, et lesquels ;
  - mettre à jour le journal renvoyé par clean() ;
  - ne pas changer le nom des colonnes existantes.

  Attendu :
  1. le code dans src/data_prep.py, commenté ;
  2. une cellule de notebook qui montre 2 ou 3 exemples détectés,
     dont Eppler 378 ;
  3. une phrase prudente pour le rapport sur l'effet de ce nettoyage
     sur le jeu de test.
  ```

- **Clement's decision (verbatim):**

  ```
  Clément choisit la règle P seule et voici sa justification (reformule la si besoin) : En aérodynamique, les coefficients ne s'analysent pas de manière isolée mais sous forme de polaires continues ($C_L = f(\alpha)$, $C_D = f(C_L)$). Si un point présente une valeur physiquement impossible, c'est le signe d'un échec de convergence du solveur ou d'une corruption dans le fichier de simulation pour ce cas précis. Conserver les autres incidences d'un fichier corrompu risque d'introduire des biais ou des discontinuités aberrantes dans le modèle de machine learning. Comme le mentionne l'exemple de l'Eppler 378, les autres lignes de ces fichiers tendent de toute façon à être douteuses.
  ```

- **Constraints given to the model:** detection on each file alone, never on the split; applied to the whole dataset before the split; report what is removed; update the cleaning log; keep the column names.
- **What came back:** before coding, the assistant checked the last sentence of the justification on the 11 flagged files: their other angles have 11.8% of CD spikes against 1.5% in the other files, and the 11 shapes all remain in the dataset through another file. It proposed a shorter justification with these figures, which Clement validated (it is the text of notebook 01). Code: constants `REYNOLDS` and `CD_MIN_BLASIUS`, a function `find_faulty_rows()`, the removal of whole files in `clean()` before the shapes are grouped, and a "Faulty simulations" part in notebook 01 with the evidence, the Eppler 378 curve and a paragraph on the effect on the test set. Result: 33,601 rows, 11 files and 104 rows removed, groups unchanged (1,523).
- **What we kept, changed or rejected, and why:** Clement and Adrien reviewed the code and ran notebook 01 on the group's Anaconda setup (the cleaned file is identical to the assistant's run). Kept as is.

### Prompt 8 - Correction 5: mutual information, collinearity and geometric descriptors

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 02/12/2026. Typed by Adrien Corboliou on the group's computer, with Clement present; the decisions are Clement's.
- **Goal:** study the inputs (mutual information with the targets, collinearity of the CST coefficients) on the training split only, after the split of module 2 was regenerated.
- **How the prompt was built:** the assistant computed the figures on the training split and found a trap: duplicate rows (same shape in several files, same inputs) bias the nearest-neighbour estimator of `mutual_info_regression`, which made the CST coefficients look 2 to 4 times more informative about CD (control with shuffled CD close to 0). It gave the VIF (1.4 to 2.9) and largest correlation (0.71), proposed three uses (A keep the 9 inputs, B remove low-MI inputs, C add geometric descriptors), and pointed out that section 7 of notebook 01 used the whole data, test set included. Clement answered:

  ```
  Décision :
  - information mutuelle calculée sur une ligne par (forme, incidence) avec la moyenne, parce que cela évite le biais des k-plus proches voisins induit par les doublons stricts (qui surestime artificiellement l'importance des CST) tout en réduisant le bruit de mesure ;
  - colinéarité : aucune variable retirée, parce que les VIF (entre 1,4 et 2,9) et les corrélations maximales (0,71) restent bien en deçà des seuils d'alerte, confirmant une colinéarité faible qui ne justifie pas de dégrader la parampréisation géométrique ;
  - usage : option A, avec l'option C, parce que conserver les 9 entrées initiales évite de déformer la parampréisation CST au stade exploratoire tout en enrichissant utilement l'espace de représentation par des descripteurs physiques (épaisseur et cambrure maximales) testables ultérieurement ;
  - section 7 sur le jeu d'entraînement seul : oui, parce que baser l'analyse de corrélation sur l'ensemble des données (y compris le test) constituerait une fuite d'information méthodologique.
  ```

- **What came back:** in `src/data_prep.py`: `geometric_features()` (maximum thickness, maximum camber and their chord positions, from the CST surfaces), added to the clean file by `clean()` but kept out of `FEATURES`; `one_row_per_case()`, `mutual_info_table()` and `vif()`. Notebook 01, section 7 rewritten on the training split (same split as `splits.csv`, checked in the notebook): correlations, mutual information on one row per case next to the biased raw estimate and the shuffled control, CST collinearity per shape, and VIF with the geometric descriptors. Summary updated (flaw 11).
- **What we kept, changed or rejected, and why:** kept. Notebook 01 was run on the group's Anaconda setup. New finding reported to the group: the geometric descriptors are functions of the CST, so stacking them on the CST makes the VIF jump (185 for the maximum thickness); module 3 should test them as an alternative description of the shape or with tree models. The assistant also corrected its own explanation that swapped upper and lower surfaces (flaw 12).

### Prompt 6 - Module 2: train/test split and cross-validation folds

- **Member:** Pierre Bireaud
- **Module:** 2 - Evaluation protocol and baselines
- **Tool and date:** Claude (Anthropic), 02/12/2026. Typed by Adrien Corboliou on the group's computer, with Pierre present; the decision is Pierre's.
- **Goal:** decide the split again after the cleaning of module 1 (new `geometry_id`, 104 rows removed), and regenerate `data/processed/splits.csv`.
- **How the prompt was built:** the assistant gave the figures needed to choose (33,601 rows, 1,523 shapes; for 15/20/25% test: about 229/305/381 shapes and a spread of the test mean of CL of 0.013/0.008/0.007 over 30 draws; 5 folds of about 243 shapes or 10 folds of about 121), recalled that grouping by `geometry_id` is required, that the fold assignment of `GroupKFold` depends on the scikit-learn version, and that `GroupKFold` can shuffle since version 1.6. Pierre answered with this decision:

  ```
  Décision : je garde / je change le découpage : test = 20 %,
  graine = 42, 5 plis GroupKFold sans shuffle,
  toujours groupés par geometry_id, parce que [ce paramétrage offre un compromis optimal : 20 % garantit une stabilité suffisante de l'évaluation sur le test sans amputer excessivement la base d'apprentissage, 5 plis limitent le coût de calcul des hyperparamètres d'Adrien tout en conservant des plis robustes, et le stockage explicite des assignations dans splits.csv sécurise la reproductibilité inter-modules en évitant toute divergence liée aux versions de scikit-learn].
  ```

- **What came back:** no change was needed in `src/evaluation.py` (it already used these settings). The decision and its figures were added to section 1 of notebook 02, with a check that `splits.csv` has one row per row of the cleaned data. Notebook 02 was run on the group's Anaconda setup (scikit-learn 1.7.2): 305 test shapes (6,869 rows), 5 folds of 243 or 244 shapes, no shape in two places, 421 shapes would leak with a split by name. Baselines on the cleaned data (CV R²): linear regression 0.956 (CL), 0.135 (CD), 0.686 (CL/CD).
- **What we kept, changed or rejected, and why:** kept as Pierre decided. The noise comparison of section 4 (flaw 6) is still to be fixed in the next step.

### Prompt 7 - Module 2: noise comparison, test set policy and new baselines

- **Member:** Pierre Bireaud
- **Module:** 2 - Evaluation protocol and baselines
- **Tool and date:** Claude (Anthropic), 02/12/2026. Typed by Adrien Corboliou on the group's computer, with Pierre present; the decisions are Pierre's.
- **Goal:** fix the noise comparison of notebook 02 (end of flaw 6), decide how the test set is shown, and add baselines.
- **How the prompt was built:** the assistant gave a table of the linear model's CV RMSE and R² next to the RMS and robust noise and the two R² ceilings, explained why sigma is the floor of the RMSE, pointed out that notebook 02 showed test scores while saying the test set is only used at the end, and proposed a degree 2 or 3 polynomial and a decision tree. Pierre answered:

  ```
  Décision :
  - bruit : je compare le RMSE à σ RMS et robuste, avec
    le détail par incidence, parce que le RMS fixe le plafond strict du jeu de test global tandis que le robuste isole le potentiel du modèle hors simulations aberrantes, et le détail par incidence permet de vérifier si l'erreur du modèle suit la hausse physique du bruit aux forts angles d'attaque (décrochage) ;
  - test : option A, parce que masquer les scores de test dans les tableaux intermédiaires garantit une séparation stricte entre validation et évaluation finale, rendant la démarche méthodologiquement irréprochable lors de la soutenance ;
  - baselines ajoutées : les deux (régression polynomiale de degré 2 et arbre de décision),
    réglages fixés pour le degré polynomial (degré 2, cohérent avec la physique parabolique de la traînée) et choisis en validation croisée pour la profondeur de l'arbre, parce que la régression polynomiale capte la courbure de CD à moindre coût et que l'arbre offre un premier repère non linéaire direct avant le passage aux modèles avancés d'Adrien.
  ```

- **What came back:** in `src/evaluation.py`, `evaluate_model()` no longer scores the test set unless `score_test=True`; two new functions, `oof_predictions()` (out-of-fold predictions) and `nested_cv_select()`. For the tree, the assistant chose nested cross-validation rather than choosing the depth and scoring on the same folds, which would make the score slightly optimistic; this is explained in the notebook. Notebook 02: Pierre's decisions, the four baselines (CV only), the depth curve, the comparison with both sigmas overall and by angle (figure `02_rmse_vs_noise_by_aoa.png`), an interpretation and an updated summary. Run on the group's Anaconda setup: polynomial degree 2 is the best baseline (CV R² 0.963 for CL, 0.176 for CD, 0.762 for CL/CD); depths chosen: 10 (CL), 4 to 6 (CD), 6 to 8 (CL/CD).
- **What we kept, changed or rejected, and why:** kept. Finding reported by the assistant and checked in the notebook: every model stays 10 to 20% above the RMS noise at every angle, and the 5% largest squared errors make up 64% (CL) and 52% (CD) of the total, close to the duplicate gaps. RMSE and R² on CD therefore measure the noise as much as the model; the MAE and the median relative error must be read alongside them in module 3.

### Prompt 9 - Week 2 deliverables and report

- **Member:** Adrien Corboliou
- **Module:** 3 (owner) - here the week 2 report and the submission
- **Tool and date:** Claude (Anthropic), 02/12/2026.
- **Goal:** check what the week 2 deliverable requires, find what was missing, and draft the report.
- **Prompt (verbatim):**

  ```
  Vérifions d'abord quels sont les livrables de la partie week 2 et si nous avons ce qu'il faut pour les compléter, alors créons ces livrables car il faut que je les rende pour ce soir.
  ```

  Then, to the assistant's questions: group number 01; keep 6 main prompts and move the others to an annex; Pierre and Adrien each review a part themselves to find a real AI error; leave the week 3 notebook (03) out of the zip, because it was computed on the data before the corrections.
- **Constraints given to the model:** follow the Lab 5 brief (week 2: clean data, baseline, first results; zip structure; English); no test-set score anywhere (Pierre's decision); every figure in the report must come from the notebooks run on our setup; declare the use of AI.
- **What came back:** a gap check against the brief (no report, 8 prompts instead of 4-6, no prompt from Adrien, no AI error found by Pierre or Adrien, notebook 03 out of date, outdated README), a 4-page report built from `results/baseline_scores.csv` and the notebook outputs, and the zip.
- **What we kept, changed or rejected, and why:** see AI_AUDIT.md for the error Adrien found when reviewing the report.

---

## Other logged interactions

Kept for transparency; they are smaller steps of the same work.

### Prompt 1 - Review of module 1 (data preparation)

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 30/11/2026. Clement's text was sent by Adrien Corboliou in the group's Claude session, without changes.
- **Goal:** get explanations on the notions Clement did not understand, and have his doubts about the v0.1 code and text checked.
- **Prompt (verbatim):**

  ```
  Ce que Clément n'a pas compris

  Fuite de données (data leakage) : une information du test qui passe dans l'entraînement et gonfle les scores.
  GroupKFold / GroupShuffleSplit : découpage par forme, pour qu'une même forme ne soit jamais à la fois en entraînement et en test.
  Baseline « moyenne » : un modèle qui prédit toujours la moyenne. Tout modèle utile doit faire mieux.

  Ce qu'il trouve discutable

  La comparaison au bruit est fausse (notebook 02) : elle compare un RMSE à une médiane d'écarts. En corrigeant, le bruit est d'environ 0,07 pour CL et 0,012 pour CD. La régression linéaire est donc déjà proche du plafond, surtout sur CD (R² max ≈ 0,35, linéaire = 0,14).
  Fuite résiduelle : arrondir à 6 décimales laisse passer des formes presque identiques entre train et test (81 formes de test ont un voisin du train très proche).
  Affirmations non vérifiées dans les textes : « most airfoils here are cambered » n'est pas démontré, et « valeurs extrêmes au-dessus de 500 » ne concerne qu'une seule ligne.
  ```

- **Constraints given to the model:** none written in the prompt. The prompt gives Clement's own figures, so the model had to check them rather than produce new ones. Next prompts should state the data schema and the guardrails explicitly (see template).
- **What came back:** explanations of the three notions with examples from the project; all three criticisms confirmed with the data; two nuances added (the noise is concentrated in a few pairs; the near-duplicate shapes do not inflate the current scores); the CL/CD = 536 row identified as a faulty simulation; a proposed fix (grouping shapes by distance, 1,630 groups).
- **What we kept, changed or rejected, and why:** kept the four flaws (see AI_AUDIT.md, flaws 6 to 9). The decision on the faulty simulations is left to Clement and will be justified in notebook 01.

### Prompt 4 - Correction 3: noise level of the simulations

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 02/12/2026. Typed by Adrien Corboliou on the group's computer, with Clement present; the decisions are Clement's.
- **Goal:** estimate the noise of the simulations from duplicate pairs (same shape, same angle) and the best reachable R², to fix the wrong comparison of flaw 6.
- **Clement's decisions (summary; his full framed prompt, sent verbatim, is below):** measure the noise after removing the faulty simulations, to isolate the intrinsic noise of the CFD chain; report two estimates: the RMS one, which sets the exact ceiling of the global metrics, and the robust one (1.4826 x median), which shows the nominal precision of the simulator without outliers and shows that a finer post-filtering is needed. He also gave the explanation of sqrt(2) (Var(D) = 2 sigma^2) and of 1.4826 (1/0.6745), and the assumptions (independence, homoscedasticity, partly violated, hence the table per angle of attack). He asked not to touch notebook 02.

  ```
  Contexte : module 1, fichier src/data_prep.py. La fonction
  duplicate_disagreement(df) renvoie, pour chaque paire de doublons (même
  geometry_id, même aoa, fichiers différents), les écarts absolus
  abs_diff_cl et abs_diff_cd. 15 679 paires après nettoyage. Le notebook 02
  compare à tort le RMSE du modèle à la médiane de ces écarts (flaw 6).

  Décision : je mesure le bruit après le retrait des simulations
  défaillantes, parce que [justification : cela permet d'isoler le bruit intrinsèque de la chaîne de calcul CFD par rapport aux plantages grossiers ou aux divergences non physiques qui polluent la variance globale]. J'utilise [les deux], parce que [justification : le RMS fixe le plafond exact des métriques globales sur le jeu de test actuel, tandis que l'estimation robuste montre la précision nominale du simulateur hors cas aberrants, mettant en lumière la nécessité d'un post-filtrage plus fin pour la suite].
  Estimation RMS : sigma = racine(moyenne des écarts²) / racine(2).
  Estimation robuste : sigma = 1,4826 x médiane des écarts / racine(2).
  R² maximal = 1 - sigma² / variance de la cible.

  Contraintes :
  - pourquoi diviser par racine(2) et d'où vient 1,4826 :
    * Division par racine(2) : Si deux simulations indépendantes $X_1$ et $X_2$ suivent une même loi de variance $\sigma^2$, leur écart $D = X_1 - X_2$ a une variance $\text{Var}(D) = \text{Var}(X_1) + \text{Var}(X_2) = 2\sigma^2$. L'écart-type de la différence est donc $\sqrt{2}\sigma$, d'où $\sigma = \sigma_D / \sqrt{2}$.
    * Origine de 1,4826 : Pour une loi normale, la Mad (Median Absolute Deviation) est liée à l'écart-type par $\text{MAD} \approx 0,67449 \times \sigma$ (car $0,67449$ correspond au quantile à 75 % de la loi normale centrée réduite). Par conséquent, pour estimer $\sigma$ à partir de la médiane des écarts absolus, on multiplie par l'inverse, soit $1 / 0,67449 \approx 1,4826$.
  - hypothèses de chaque estimation et respect par nos données :
    * Hypothèses : Indépendance des erreurs entre paires de simulations et stationnarité/homoscédasticité du niveau de bruit sur tout le domaine.
    * Validation : Nos données violent partiellement l'hypothèse d'homoscédasticité, car le bruit sur $CD$ (et dans une moindre mesure $CL$) dépend fortement de l'angle d'attaque (aoa) et des zones de décrochement (séparation de couche limite). C'est pourquoi un calcul par incidence est indispensable.
  - part des écarts due aux 5 % de paires les plus éloignées et bruit par incidence :
    * À intégrer via un groupby sur `aoa` dans le notebook 01 pour observer la variation de $\sigma(aoa)$ et le calcul du ratio d'inertie des 5 % de queue de distribution.
  - ne touche pas au notebook 02 (module de Pierre) : donne seulement la fonction qu'il pourra appeler.

  Attendu :
  1. une fonction noise_level(df) dans src/data_prep.py qui renvoie sigma
     et le R² maximal pour cl et cd ;
  2. une section du notebook 01 qui affiche ces valeurs et le bruit par
     incidence ;
  3. une phrase prudente, utilisable dans le rapport, sur ce que ce
     plafond signifie pour les modèles.
  ```

- **Constraints given to the model:** noise measured on the cleaned data, pairs built from geometry_id and aoa; two estimates; per-angle table; notebook 02 untouched.
- **What came back:** `noise_level()` and `noise_by_aoa()` in `src/data_prep.py`, a "noise" section in notebook 01 (method, decision, table, plot against aoa, assumptions, sentence for the report). Results: CL sigma 0.0714 (RMS) and 0.0081 (robust); CD sigma 0.0122 and 0.0011; maximum R² 0.969 / 0.9996 (CL) and 0.322 / 0.994 (CD). The top 5% of pairs give 64% (CL) and 46% (CD) of the squared gaps.
- **What we kept, changed or rejected, and why:** Clement and Adrien reviewed the code and ran notebook 01 on the group's Anaconda setup (same figures as the assistant's run). Kept as is. Open point: the large gap between the two estimates suggests that more faulty simulations remain undetected.

### Prompt 5 - Correction 4: two unsupported sentences in notebook 01

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 02/12/2026. Typed by Adrien Corboliou on the group's computer, with Clement present.
- **Goal:** replace the two sentences found by Clement in his review (flaws 8 and 9) by statements backed by figures.
- **How the prompt was built:** the assistant first computed the figures on the cleaned data, then proposed the two new texts. Clement had no objection to the wording, so the texts are the assistant's proposal, accepted as is.
- **What came back:** (1) section 5: the "above 500" sentence is replaced by a cell with the quantiles of CL/CD after cleaning (maximum 62.1) and a sentence saying the old extreme value came from one faulty simulation. (2) section 6: a cell computes CL at 0 deg per shape (median 0.264; 90.8% of shapes above 0; 86.6% above 0.05), and the text now says only that camber is common in this dataset.
- **What we kept, changed or rejected, and why:** the assistant dropped, on its own, the claim that the CD minimum is close to the zero-lift angle, because nothing in the notebook supported it. It also checked a first wording against the CL noise: the 0.05 threshold is below sigma = 0.07, so the median and the 91% are put forward. A median of 0.264 was first written as "0.27" in the text; it was caught when reading the outputs and corrected.

# Week 3 - Grid search and ensemble models (Lab 6)

### Prompt 10 - Group decision: main metric, prompt log, GitHub

- **Members:** whole group (Adrien Corboliou, Clement Adam, Pierre Bireaud)
- **Module:** all
- **Tool and date:** Claude (Anthropic), 07/12/2026. Typed by Adrien Corboliou, with the group.
- **Goal:** choose the metric used to select the final model before tuning any model, since the tuning criterion depends on it.
- **How the prompt was built:** the assistant ran a first exploration on the 5 validation folds only (test set untouched): grid of polynomial degrees and trees, bagging, random forest, extra trees, gradient boosting, voting, feature selection, a finer filter of faulty simulations. Main finding: ensembles barely improve RMSE and R², but a gradient boosting with an absolute loss lowers the median relative error on CD from about 30% to 7% while its R² drops. It then described what each metric measures on this data (RMSE/R² dominated by the few aberrant simulations, MAE a compromise, median relative error the typical case).
- **Group decision (verbatim):**

  ```
  métrique principale : par cible : R² (ou RMSE) pour $C_L$ et MAE (complétée par l'erreur relative médiane) pour $C_D$,parce que les deux cibles ne réagissent pas de la même manière aux valeurs aberrantes : pour $C_L$, le bruit est faible et le $R^2$ est très discriminant (0,96 pour un plafond de 0,97), alors que pour $C_D$, les 5 % de paires aberrantes écrasent la variance (plafond $R^2 \approx 0,33$). Utiliser la MAE sur $C_D$ permet de s'affranchir de ce bruit extrême et oriente le choix vers une fonction de perte absolue, qui fait chuter l'erreur relative médiane de 30 % à 7 % ;

  Pour les prompt mets en par semaine et ne te limite pas à 6, on changera plus tard si besoin
  Pour Github on peut push maintenant
  ```

- **What came back:** this log organised by week; the push command for GitHub. Every other metric is still reported for every model.
- **What we kept, changed or rejected, and why:** kept. Open point: the metric for CL/CD is not set yet.

### Prompt 11 - Grid search of the baselines

- **Member:** Pierre Bireaud
- **Module:** 2 - Evaluation protocol and baselines
- **Tool and date:** Claude (Anthropic), 07/12/2026. Typed by Adrien Corboliou, with Pierre present; the decisions are Pierre's.
- **Goal:** find the best configuration of the baselines (Lab 6, part II) with the group's selection metric.
- **How the prompt was built:** the assistant gave the exploration on the validation folds (degree 3 and 4 polynomials collapse on CD, Ridge changes little, larger tree leaves help a bit) and asked Pierre for the grids and the validation method. Pierre answered, and confirmed that CL/CD is chosen like CD (MAE and median relative error):

  ```
  Décision (Pierre) :

  * grilles : degrés polynomiaux `[1, 2, 3]`, `alpha` Ridge `np.logspace(-3, 3, 13)`, et pour l'arbre de décision : `max_depth` `[3, 5, 7, 10, None]`, `min_samples_leaf` `[5, 10, 20, 50]`, `min_samples_split` `[10, 20, 50]` (avec `criterion="absolute_error"` pour $C_D$ et $C_L/C_D$) ;
  * validation : imbriquée,
  parce que ces grilles modérées évitent de surapprendre sur les 5 % de simulations aberrantes, et que la validation imbriquée sépare strictement l'optimisation des hyperparamètres de l'évaluation, garantissant une estimation robuste et non biaisée de la généralisation.
  ```

- **What came back:** `SELECTION_SCORING` (R² for CL, MAE for CD and CL/CD) and `nested_grid_search()` in `src/evaluation.py` (GridSearchCV inside each outer fold, on the 4 other shape-grouped folds; the parameters chosen on all 5 folds are kept for the final refit), and notebook `02b_grid_search_baselines.ipynb`. Results: degree 2 is chosen almost everywhere and Ridge changes nothing measurable; the tuned tree with the absolute-error criterion is the best baseline for CD (MAE 0.0076, median relative error 9% against 31% for the polynomial); the polynomial stays the best baseline for CL (R² 0.963) and CL/CD (MAE 5.59).
- **What we kept, changed or rejected, and why:** kept. The run took about 5.5 hours on our setup: the absolute-error criterion of the tree is very slow in scikit-learn 1.7.2 (3.6 hours for CD). Reducing the grid was discussed but not needed, since the full run finished; the cost is reported in the notebook. The assistant wrote a wrong sentence on CL/CD in the interpretation (flaw 18).

### Prompt 12 - Ensemble models

- **Member:** Adrien Corboliou
- **Module:** 3 - Advanced models
- **Tool and date:** Claude (Anthropic), 07/12/2026.
- **Goal:** apply ensemble models (Lab 6, part II) and compare them with the tuned baselines, with the group's selection metric.
- **How the prompt was built:** the assistant gave the references to beat from notebook 02b and the exploration of ensembles on the validation folds (gradient boosting with an absolute loss beats both references on CD and CL/CD; squared-loss ensembles barely move R²; forests with the absolute criterion would be too slow with scikit-learn 1.7.2). Adrien answered:

  ```
  Décision (Adrien) :

  * modèles : Gradient Boosting (par exemple `HistGradientBoostingRegressor` ou `GradientBoostingRegressor`), complété par une Random Forest (en comparaison sur $C_L$) et un Voting hybride (Polynôme/Ridge + Gradient Boosting) ;
  * perte par cible : perte carrée (`squared_error`) pour $C_L$ et perte absolue (`absolute_error`) pour $C_D$ et $C_L/C_D$ ;
  * grilles : validation imbriquée (`nested_grid_search()` groupée par forme) avec des grilles compactes (Gradient Boosting : `learning_rate` `[0.03, 0.1]`, `max_depth` `[3, 5]`, `n_estimators` `[100, 300]`, `min_samples_leaf` `[10, 20]` ; Random Forest : `n_estimators=100`, `max_depth` `[10, 20, None]`, `min_samples_leaf` `[5, 10]`) ;
  * entrées : coefficients CST seuls,

  parce que le Gradient Boosting est le seul modèle d'ensemble à supporter nativement la perte absolue (indispensable pour neutraliser les 5 % de valeurs aberrantes sur $C_D$ et $C_L/C_D$ en cohérence avec la MAE de groupe) tout en restant rapide à entraîner, tandis que les grilles resserrées avec `min_samples_leaf` élevé contiennent le temps de calcul et le surapprentissage. Enfin, se limiter aux coefficients CST seuls réduit la dimensionnalité et le risque de colinéarité sans perte de performance, les descripteurs géométriques n'ayant apporté aucun gain significatif lors de l'exploration.
  ```

- **What came back:** notebook `03_advanced_models.ipynb`, which replaces the v0.1 draft (computed on the data before the corrections): gradient boosting (`HistGradientBoostingRegressor`, the faster of the two options; `GradientBoostingRegressor` is about 20 times slower with the absolute loss, and the number of trees is its parameter `max_iter`), a random forest on CL and a voting model, all with `nested_grid_search()`; a comparison table and figure with all baselines; a cost table (prediction time, model size, interpretability). In the voting model the polynomial was fixed beforehand (degree 2, Ridge alpha = 1) and only the boosting part is tuned, so that no hyperparameter is chosen outside the nested loop.
- **What we kept, changed or rejected, and why:** kept. Main result: gradient boosting with the absolute loss is the best model for CD and CL/CD; for CL no ensemble beats the polynomial. Open point: the number of trees chosen is always 300, the largest value of the grid.

### Prompt 13 - Feature selection and finer filtering

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 08/12/2026. Typed by Adrien Corboliou, with Clement present; the decisions are Clement's.
- **Goal:** decide whether to select inputs and whether to filter more faulty simulations, with the week 3 model and metric.
- **How the prompt was built:** the assistant reran the selection test with the gradient boosting chosen for CD (absolute loss) and the MAE: with `SelectKBest` and the mutual information, the angle of attack is dropped (duplicate bias) and the median relative error rises from 5.7% to about 18%; with the F score, removing inputs also loses accuracy. It recalled the effect of the CD-spike filter on the noise ceiling (0.33 to 0.35 or 0.40) and its cost (rerunning everything, more than 6.5 hours). Clement answered:

  ```
  Décision (Clément) :

  * sélection : A (la documenter comme non utile en ajoutant une section au notebook 01 avec ce tableau et l'explication du piège des doublons sur l'information mutuelle) ;
  * filtrage : C (ne pas filtrer davantage et le présenter comme une limite et une piste d'amélioration dans le rapport),

  parce que conserver les 9 variables d'entrée donne systématiquement la meilleure performance (MAE à 0,0070 et erreur médiane à 5,7 %) et que `SelectKBest` avec information mutuelle dégrade fortement le modèle en écartant l'incidence (`aoa`) à cause du biais des doublons. Concernant le filtrage, la perte absolue absorbant déjà l'essentiel de l'impact des simulations aberrantes sur la MAE, le gain attendu d'un retrait supplémentaire est négligeable au regard du coût prohibitif d'une relance complète (plus de 6 h 30 de calcul incluant la recherche en grille de Pierre et la mise à jour de tous les résultats du rapport).
  ```

- **What came back:** section 7b of notebook 01: the selection table (MI and F, k = 5, 7, 9, inside the pipeline, validation folds only), the inputs dropped by the MI selection, and the explanation.
- **What we kept, changed or rejected, and why:** kept; the finer filter is reported as a limit in the report.

### Prompt 14 - Audit of the grid search and second run

- **Member:** Pierre Bireaud
- **Module:** 2 - Evaluation protocol and baselines
- **Tool and date:** Claude (Anthropic), 08/12/2026. Typed by Adrien Corboliou, with Pierre present; the decisions are Pierre's.
- **Goal:** fix the grid search after Pierre's audit (flaws 20 to 22).
- **How the prompt was built:** the assistant checked Pierre's audit point by point, separated the AI's flaws from a group decision (R² kept for CL, discussed as a limit), and proposed three levels of fix: A text only, B targeted rerun with wider grids and two controls (about 1.5 hours), C B plus a robust polynomial. Pierre answered:

  ```
  Décision (Pierre) : option B ; grilles : pour le polynôme/Ridge `alpha` élargi de `0` à `10 000`, et pour l'arbre de décision `min_samples_leaf` `[20, 50, 100, 200]` et `max_depth` `[7, 10, None]` (sans `min_samples_split`, soit 12 combinaisons au lieu de 60) avec les deux contrôles sur le critère absolu,
  parce que ce compromis transforme une simple limite méthodologique en une véritable amélioration expérimentale très défendable à l'oral, pour un temps de calcul raisonnable d'environ 1 h 30. L'élargissement d'`alpha` et le resserrement de la grille de l'arbre vers des feuilles plus grandes résolvent directement les problèmes de bords de grille et de surapprentissage sur les valeurs aberrantes, tout en vérifiant rigoureusement la pertinence du critère absolu sans s'alourdir avec l'ajout d'un nouveau modèle (`HuberRegressor`).
  ```

- **What came back:** the second version of notebook 02b (new grids, edges flagged in the output, two control trees on CD, metric derived from `SELECTION_SCORING`, axes from 0, section 4 rewritten). Main new result: on CD, neither the absolute criterion alone (MAE about 0.0116) nor the tuning alone (about 0.0096) explains the gain; only their combination reaches about 0.0077.
- **What we kept, changed or rejected, and why:** kept. The smallest leaves for CL and CL/CD (20 rows) are now on the lower edge; this is reported as a limit.

### Prompt 15 - Audit of the ensemble models and second run

- **Member:** Adrien Corboliou
- **Module:** 3 - Advanced models
- **Tool and date:** Claude (Anthropic), 08/12/2026.
- **Goal:** fix notebook 03 after Adrien's audit (flaws 24 to 27), and rerun it with the new results of notebook 02b.
- **How the prompt was built:** the assistant checked the audit point by point, separated the AI's flaws from three sentences of Adrien's own decision (prompt 12: "the only ensemble model supporting the absolute loss natively" is false as written, since a random forest accepts `criterion="absolute_error"`; "no loss of performance" and "overfitting contained" were not measured), and proposed three levels of fix: A minimal, B with evidence cells, C with the alpha of the voting tuned in the nested loop. Adrien answered:

  ```
  Décision (Adrien) : option B (avec réglage rapide de l'alpha du voting si le temps le permet, mais en priorisant le périmètre exact de B) ;
  parce que le notebook 03 devant impérativement être relancé (45 min) pour intégrer les nouveaux résultats de Pierre, ajouter les preuves expérimentales de l'option B ne coûte que 15 minutes supplémentaires (1 h au total) et apporte une rigueur scientifique décisive. Concrètement, le chronométrage comparatif, la cellule de vérification sur les descripteurs géométriques et l'analyse ciblée de l'erreur sur les lignes aberrantes permettent de démontrer objectivement nos choix méthodologiques (vitesse, rejet des descripteurs, robustesse de la perte absolue) au lieu de les laisser au stade d'hypothèses dans le rapport.
  ```

- **What came back:** the second version of notebook 03 (early stopping off, every grid edge flagged, sections 5b to 5d, section 6 rewritten). The alpha of the voting was not tuned, to keep the exact scope of option B. Main new results: the absolute loss is worse on the CD-spike rows and much better on the others; the geometric descriptors bring a small, not conclusive gain on CL/CD only, which corrects the claim of the first version.
- **What we kept, changed or rejected, and why:** kept. Correction to Adrien's own justification in prompt 12: a random forest also accepts the absolute criterion; the reason to prefer gradient boosting is speed and score, now measured in sections 5b and 4.

# Week 4 - Algorithm outside the course, final model and report

### Prompt 16 - Neural network (algorithm outside the course)

- **Member:** Adrien Corboliou
- **Module:** 3 - Advanced models
- **Tool and date:** Claude (Anthropic), 08/12/2026.
- **Goal:** add one algorithm outside the scope of the course, justified by a scientific reference, and compare it with the previous models on the same folds.
- **How the prompt was built:** the assistant first checked the literature on this dataset: the dataset paper (Agarwal et al., 2024) gives a feed-forward network as its baseline with no score and no split; Kulkarni (2025) reports test R² for CL only (KAN 0.9617, MLP 0.9600) with a 75/25 split not described as grouped by shape. It then listed the decisions to make (tool, scaling, loss against the MAE, early stopping, grid, references). Adrien answered:

  ```
  Décision : utiliser `MLPRegressor` de scikit-learn intégré dans un `Pipeline` avec un `StandardScaler` ajusté uniquement sur les plis d'entraînement internes de la validation imbriquée ; conserver l'évaluation sur les trois cibles en documentant le compromis de la perte quadratique interne de `MLPRegressor` face à la sélection en MAE sur $C_D$ et $C_L/C_D$ ; fixer explicitement `early_stopping=False` ; explorer une grille compacte sur les mêmes plis groupés par forme (`hidden_layer_sizes` : `[(32,), (64, 32), (128, 64)]`, `alpha` : `[1e-4, 1e-2, 1.0]`, `learning_rate_init` : `[1e-3, 1e-2]`, `max_iter=1000`), le tout appuyé par les références Hornik (1991), Agarwal et al. (2024) et Kulkarni (2025),
  parce que `MLPRegressor` assure une intégration directe et légère dans le protocole de validation imbriquée existant sans introduire de dépendance lourde comme PyTorch, tout en garantissant l'absence de fuite de données grâce au `StandardScaler` encapsulé dans le pipeline. Désactiver l'arrêt précoce (`early_stopping=False`) est indispensable car le split interne aléatoire de scikit-learn casserait le groupement par profil aérodynamique (fuite de données similaire à la faille 26 du gradient boosting), tandis que conserver les trois cibles en documentant le décalage perte quadratique / MAE permet une comparaison rigoureuse avec les modèles précédents et la littérature (Kulkarni) dans un temps de calcul maîtrisé.
  ```

  While coding this decision, the assistant found that the networks for CD stopped after about 15 epochs with a negative R² (flaw 28), showed a one-fold test (default against a standardised target) and proposed three options: A standardise the target, B lower `tol`, C keep the decision and document the failure. Adrien answered:

  ```
  Décision : retenir l'option A (`TransformedTargetRegressor` avec `StandardScaler` ajusté uniquement sur les plis d'entraînement pour standardiser la cible $y$), sur la grille compacte de 18 configurations en validation imbriquée sur les trois cibles, tout en précisant que l'entraînement repose sur une seule graine aléatoire (`random_state=42`) et que le réseau risque de rester en retrait du gradient boosting sur $C_D$ en raison de sa perte quadratique face à la sélection en MAE,
  parce que mettre à l'échelle la sortie du réseau comme ses entrées corrige l'effet d'échelle sur $C_D$ et améliore $C_L$ sans fuite de données, pour une légère baisse sur $C_L/C_D$ et un temps d'exécution maîtrisé (environ 30 à 60 minutes), tout en restant clair à défendre à l'oral et en documentant honnêtement les limites liées à la graine unique et à la perte quadratique.
  ```

- **What came back:** notebook 04 (nested grid search of the network on the three targets, number of epochs of the final networks, control without the target scaling, comparison with all previous models). Run on our setup in about 3 hours. Main results (validation): CL R² 0.9630, equal to the voting model and the polynomial within the spread across folds; CD MAE 0.0094 and CL/CD MAE 5.53, at the level of the polynomial and behind gradient boosting.
- **What we kept, changed or rejected, and why:** kept. The control shows that the target scaling is needed for CD (without it the network is no better than the mean) but slightly worse for CL/CD; it is kept for all targets to keep one protocol, and this is written in the notebook. A first version of the interpretation was not written before the run, to avoid flaw 19 again.

### Prompt 17 - Final models and single evaluation on the test set

- **Member:** Pierre Bireaud
- **Module:** 2 - Evaluation protocol and baselines
- **Tool and date:** Claude (Anthropic), 08/12/2026. Typed by Adrien Corboliou; the decision is Pierre's.
- **Goal:** choose the final model per target and evaluate it once on the test set.
- **How the prompt was built:** the assistant listed the decisions to make: the final model per target on validation only, the test procedure (refit on the whole training set, one evaluation, no change afterwards), the comparisons (baselines, validation/test gap) and, as an option, a bootstrap interval by shape. Pierre answered:

  ```
  Décision (Pierre) : choisir le modèle final par cible uniquement sur la validation (le vote ou le polynôme de degré 2 pour $C_L$ selon le compromis performance/simplicité une fois le réseau évalué, et le gradient boosting en perte absolue pour $C_D$ et $C_L/C_D$), réentraîner chaque modèle retenu sur l'ensemble du train pour une évaluation unique sur le jeu de test selon les 4 métriques (en actant avant exécution qu'aucun choix ne sera modifié après consultation du test), comparer les scores de validation et de test face aux baselines (moyenne, régression linéaire, polynôme), et calculer un intervalle de confiance à 95 % par bootstrap groupé par profil d'airfoil sur le test,
  parce que figer la sélection en validation et poser l'interdiction d'ajuster a posteriori protège l'évaluation finale contre tout biais d'optimisation, tandis que la comparaison aux baselines, l'écart validation/test et le bootstrap par profils garantissent une lecture honnête de la généralisation tout en respectant la structure groupée des données à l'oral comme à l'écrit.
  ```

- **What came back:** notebook 05 (pre-registration written before the run, final models built from the parameter files of notebooks 03 and 04, single test evaluation with the baselines, validation/test table, bootstrap of 2,000 resamples of the test shapes with the paired difference against the polynomial, test predictions saved for notebook 06). The CL model was left as a variable (`CL_FINAL`) for Pierre to set once notebook 04 had run. The assistant ran the code once on its own copy of the data to check that it worked; no test score was given to the group before Pierre's choice below.
- **Pierre's choice for CL**, made on the validation scores of notebook 04 only:

  ```
  Décision : `CL_FINAL = polynomial_deg2` parce que son $R^2$ en validation ($0{,}9629 \pm 0{,}0019$) est statistiquement indiscernable de ceux du vote et du MLP (l'écart de $0{,}0006$ étant largement inférieur à l'écart-type entre plis) tout en offrant la meilleure erreur relative médiane ($7{,}0\ \%$), une exécution dix à vingt fois plus rapide ($4\ \text{ms}$), un entraînement déterministe et une interprétabilité directe grâce à ses $55$ coefficients.
  ```

- **What we kept, changed or rejected, and why:** kept. Test scores close to validation (CL R² 0.958, CD MAE 0.0071, CL/CD MAE 4.82); no choice was changed after the test. The notebook was run a second time only to save its outputs together with the interpretation text; the models are deterministic and the scores identical.

### Prompt 18 - Comparison with the state of the art and error analysis

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 08/12/2026. Typed by Adrien Corboliou; the decision is Clement's.
- **Goal:** compare our results with the literature on this dataset and analyse the errors of the final models.
- **How the prompt was built:** the assistant gave what the two papers on this dataset report (Agarwal et al. 2024: a baseline network with no score; Kulkarni 2025: CL only, test R² 0.9617 for KAN with a 75/25 split not described as grouped by shape) and proposed two options for the comparison (compare the figures with this caveat, or measure the effect of the split on the training rows) and a descriptive error analysis on the test set. Clement answered:

  ```
  Décision (Clément) :
  * état de l'art : comparer nos résultats sur $C_L$ à Kulkarni (2025, $R^2 = 0,9617$ en découpage 75/25) en démontrant expérimentalement l'effet du biais de fuite — c'est-à-dire comparer, uniquement sur le train, un découpage aléatoire par ligne face à une validation groupée par profil pour quantifier le gonflement artificiel du $R^2$ sans toucher au jeu de test — et indiquer explicitement l'absence de référence publiée sur ce jeu de données pour $C_D$ et $C_L/C_D$ ;
  * analyse d'erreurs : mener une analyse purement descriptive sur le jeu de test (sans modifier aucun choix a posteriori) en étudiant la distribution des erreurs selon l'incidence (`aoa`), les paramètres géométriques (épaisseur, cambrure) et en inspectant les profils les plus mal prédits pour vérifier s'ils correspondent aux simulations aberrantes,
  parce que quantifier sur le train l'écart entre un split aléatoire et un split groupé transforme une limite méthodologique de Kulkarni en preuve rigoureuse de la solidité de notre protocole sans contaminer le test, tandis que l'honnêteté sur l'absence de benchmarks pour $C_D$ et $C_L/C_D$ et une analyse descriptive ciblée permettent de relier physiquement les erreurs résiduelles du modèle aux régimes aérodynamiques et aux simulations bruitées.
  ```

- **What came back:** notebook 06 (random-row folds against shape-grouped folds on the training rows for the polynomial and gradient boosting, our test R² next to Kulkarni's, error by angle and by thickness and camber quartiles, CD-spike rows among the largest errors, the 10 worst shapes). After the first run, the worst shapes turned out to have almost no spike rows; the assistant added one descriptive check on the training rows only (are high CD values reproducible across files of the same shape and angle?) to answer the question of Clement's decision.
- **What we kept, changed or rejected, and why:** kept. A random split inflates the scores of gradient boosting but not of the polynomial; the largest errors come from high-drag values that are mostly not reproducible for identical inputs (64% of the cases).

### Prompt 19 - Audit of the neural network (notebook 04)

- **Member:** Adrien Corboliou
- **Module:** 3 - Advanced models
- **Tool and date:** Claude (Anthropic), 10/12/2026. The audit itself was made with a second AI assistant used as an independent reviewer, following the method given by the project's assistant (trace every sentence to an output, read the documentation of `MLPRegressor` and `TransformedTargetRegressor`, list unmeasured causes, check the grid edges and the control).
- **Goal:** find the AI's mistakes in notebook 04 and decide how to fix them.
- **How the prompt was built:** the project's assistant checked each finding against the notebook outputs and reproduced the one-fold runs (flaws 29 to 34), then proposed two fixes: A text only (notebook, report, slides, sheets), B the same plus a new cell reproducing the one-fold runs. Adrien answered:

  ```
  Found by mets avec une autre IA
  Pour la correction : option A
  ```

- **What came back:** notebook 04 text corrected (edges per fold, control described as not conclusive, causes as hypotheses, runtime without cause, first test stated as outside the notebook, Leshno et al. 1993), same corrections in the report, the slides and the comprehension sheets. No rerun.
- **What we kept, changed or rejected, and why:** kept all six findings; option A because the report is due the same evening.

### Prompt 20 - Audit of the final test (notebook 05)

- **Member:** Pierre Bireaud
- **Module:** 2 - Evaluation protocol and baselines
- **Tool and date:** Claude (Anthropic), 10/12/2026. Typed by Adrien Corboliou; the decision is Pierre's. The audit itself was made with a second AI assistant used as an independent reviewer, following the method given by the project's assistant.
- **Goal:** find the AI's mistakes in notebook 05 and decide how to fix them.
- **How the prompt was built:** the project's assistant recomputed each finding from the files of the group's setup (flaws 35 to 39, one figure of the audit corrected) and proposed two fixes: A text only, B the same plus a cell computing the validation/test gaps and the counts of the figure from the saved files. Pierre answered:

  ```
  Décision de pierre : A parce que plus rapide
  ```

- **What came back:** notebook 05 text corrected (number of runs, no "inside the interval" argument, both sides of the comparison with the polynomial, no figure that no cell computes, default parameters named); same corrections in the report, the slides, the README and the comprehension sheets. No rerun.
- **What we kept, changed or rejected, and why:** kept all five findings; the audit's gap of +1.4% for the CD model was corrected to +0.7%.

### Prompt 21 - Audit of the literature comparison and error analysis (notebook 06)

- **Member:** Clement Adam
- **Module:** 1 - Data preparation
- **Tool and date:** Claude (Anthropic), 10/12/2026. Typed by Adrien Corboliou; the decision is Clement's. The audit itself was made with a second AI assistant used as an independent reviewer, following the method given by the project's assistant.
- **Goal:** find the AI's mistakes in notebook 06 and decide how to fix them.
- **How the prompt was built:** the project's assistant recomputed the main findings from the files of the group's setup (flaws 40 to 46; two figures of the audit corrected, two runs not reproduced) and proposed two fixes: A text only, B the same plus a cell computing the relative errors and the sensitivities. The decision was:

  ```
  Pareil pour clément décision A
  ```

- **What came back:** notebook 06 text corrected; same corrections in the report, the slides and the comprehension sheets. No rerun.
- **What we kept, changed or rejected, and why:** kept the seven findings; values not computed in a cell are labelled as recomputed outside the notebook.
