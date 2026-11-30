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
