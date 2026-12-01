# Prompt log

The brief asks for 4 to 6 high-stakes interactions with an LLM, at least one per student, showing how the prompt constrained the model (data schema, assumptions, leakage guardrails). Copy the prompt as it was sent, not a cleaned-up version.

## Template

### Prompt N - [short title]

- **Member:**
- **Module:**
- **Tool and date:**
- **Goal:**
- **Prompt (verbatim):**

  ```
  ```

- **Constraints given to the model:** schema of the data (column names, types, ranges), assumptions, what it must not do (e.g. "do not split by airfoil name", "fit the scaler on the training fold only").
- **What came back:**
- **What we kept, changed or rejected, and why:**

---

## Entries

(One entry per student at least. Write them as you work, not at the end.)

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
