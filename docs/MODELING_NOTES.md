# Modeling notes (hand-off for notebooks 05, 06, 07 and the report)

Context from `04_modeling.ipynb` and `src/risk_data/modeling.py`. Use these as a starting
point, then write your own notebook, run it, and interpret **your own** output.

## What exists
- `risk_data.modeling`: `load_model_data`, `split_features`, `make_train_val_test_split`,
  `make_train_test_split`, `build_models`, `cross_validate_models`, `select_threshold`, `evaluate`
  (all tested in `tests/test_modeling.py`).
- Split: stratified 60/20/20 train/validation/test, `random_state=42`. Models: dummy, logistic regression, random forest,
  gradient boosting, each a Pipeline (scale + one-hot inside, so no leakage), class weights for the 84/16 imbalance.
- Metrics: precision, recall, F1, ROC-AUC, PR-AUC. Accuracy is not used (84% by always predicting "safe").
- Always use the same split: `X, y = split_features(load_model_data())` then
  `X_train, X_val, X_test, y_train, y_val, y_test = make_train_val_test_split(X, y)`.
  The test rows are the same 715 as in the second submission.

## Evaluation protocol (second-submission feedback: "avoid repeated use of the test set")

In the second submission notebooks 04, 05, 06 and 07 each scored models on the test set, so it
had been looked at many times before any final number was reported. The rule from now on:

| Data part | Rows | Used for | Used by |
|-----------|------|----------|---------|
| Train | 2,145 | fitting, 5-fold cross-validation, grid search | 04, 05, 06, 07, `train_final` |
| Validation | 715 | comparing models and feature sets, permutation importance, **choosing the threshold** | 04, 05, 06, 07, `train_final` |
| Test | 715 | **one** evaluation of the final model at the already-chosen threshold | `train_final` / 08 only |

- `m.evaluate(model, X_val, y_val)` for anything exploratory; `m.select_threshold(y_val, proba)` for the cut-off;
  `m.evaluate(model, X_test, y_test, threshold=t)` exactly once, in `train_final`.
- No notebook other than 08 may fit, score, plot or compute importance on `X_test`.
- Be honest in the report: the test rows were seen in the second submission, so the final test number is
  not a perfectly fresh estimate. Say so in the limitations (one sentence) instead of hiding it.

## Key finding (drives notebooks 05 to 07 and the report)
All-features results are suspiciously perfect (random forest and gradient boosting: ROC-AUC about 1.0).
A quick check shows why: the label looks rule-generated.

- No "not at risk" company has `Debt_Equity_Ratio` above 2.50; every company above 2.50 is at risk.
- A depth-2 decision tree on `Debt_Equity_Ratio` and `Cash_Flow` reproduces most labels.
- `Total_Liabilities` is tied to debt-to-equity by accounting.

So tree models mostly rediscover the labelling rule rather than predict real risk.
Without `Debt_Equity_Ratio`, `Cash_Flow` and `Total_Liabilities`, cross-validated PR-AUC falls to
about 0.32 (logistic regression) and about 0.41 (random forest, gradient boosting) vs a 0.16
no-skill level: some real signal, but weak. These numbers came from one exploratory run;
**re-derive them in your own notebook and report what you get.**

## Notebook briefs

| Notebook | Owner | Do |
|----------|-------|----|
| `05_feature_importance.ipynb` | Helen | Permutation importance (scoring `average_precision`) on the test set for the gradient boosting model, on all features and on the reduced set; bar chart saved to `reports/figures/`; 3 to 5 sentences on what drives risk and what a business reader should take from it |
| `06_leakage_and_sensitivity.ipynb` | Jorlfran | Show the evidence that the label is rule-like (depth-2 tree, `Debt_Equity_Ratio` ranges by class); drop the suspect features, re-run `cross_validate_models` and test `evaluate`; chart comparing all-features vs reduced; state clearly which result should be reported and why. Check whether dropping `Total_Liabilities` is needed or whether only the first two features are enough |
| `07_tuning.ipynb` | Lilly | Reduced feature set only. `GridSearchCV` (scoring `average_precision`, same `StratifiedKFold`) on logistic regression (`C`) and gradient boosting (learning rate, depth, iterations); report best params, CV vs test PR-AUC, and whether tuning helped |

Report writer (Helen): quote only numbers that appear in executed notebook output.

## How the target was constructed (second-submission feedback: "investigate target variable construction")

Exploratory checks by Pablo after the feedback, on the cleaned data and on training rows only.
**Owners re-derive these in their own notebooks before quoting them.**

1. **The label is a two-part rule.** `Financial_Risk_Label = 1` if `Debt_Equity_Ratio > 2.5` **or**
   `Cash_Flow < 0` reproduces 3,574 of 3,575 labels (99.97%). 475 at-risk companies come from the
   debt rule; of the other 100, 99 have negative cash flow.
2. **`Net_Income` is a copy of `Cash_Flow`.** Pearson correlation 0.999999, median ratio 1.00. Their signs agree on
   all but 3 rows. `Return_on_Assets` is `Net_Income / Total_Assets` (Spearman 1.00), so its sign carries the same
   information. Notebook 06 found the `Total_Liabilities` proxy for debt-to-equity but not this one.
3. **So the "reduced" 14-feature set still leaks the cash-flow half of the rule.** Out-of-fold predictions of the
   reduced gradient boosting model on the training rows: mean probability 0.99 for at-risk companies with negative
   cash flow, 0.19 for at-risk companies flagged only by the debt rule, 0.17 for safe companies. It recognises the
   first group through `Net_Income`/`Return_on_Assets` and cannot tell the second group from safe companies. That
   is why reduced-set recall sits near 0.2: about 100 of 575 at-risk companies are reachable.
4. **With the proxies removed too, almost nothing is left.** 5-fold CV PR-AUC on the training rows (no-skill 0.161):

   | Features dropped | Logistic | Random forest | Gradient boosting |
   |------------------|---------:|--------------:|------------------:|
   | DER, Cash_Flow, Total_Liabilities (current reduced set) | 0.323 | 0.404 | 0.410 |
   | + Net_Income | 0.278 | 0.407 | 0.396 |
   | + Net_Income, Return_on_Assets | 0.198 | 0.231 | 0.220 |

**What this means for the story we tell.** The label is synthetic and fully determined by three raw quantities
(debt-to-equity, cash flow, and their copies). There is no hidden risk signal to learn: the 0.34 to 0.38 AP we
reported is the leftover cash-flow rule, not weak-but-real prediction. The deployed model is a screening
*demonstration* of the pipeline, and the honest headline is the investigation itself.

**Decision for the team (not made yet, needs a contract PR if we change it):** keep the 14 contract features for
the demo and state this openly in notebook 06, the summary and the deck (recommended: the app form and API schema
are already built around 14 inputs), or drop `Net_Income` and `Return_on_Assets` as well (12 features, AP about
0.22) and change the contract, API schema and app form.

## Third-submission briefs: what each owner changes for the feedback

| Feedback item | Owner | Where | Do |
|---------------|-------|-------|----|
| Target construction and leakage | Jorlfran | `06_leakage_and_sensitivity.ipynb` | Add a section that re-derives points 1 to 4 above (explicit rule agreement, `Net_Income` vs `Cash_Flow`, CV table with the two extra drops, who the reduced model actually flags). Update the conclusion: the reduced set still carries the cash-flow rule |
| Repeated test-set use | Helen (05), Jorlfran (06), Lilly (07) | each notebook | Switch to `make_train_val_test_split`; replace every `X_test`/`y_test` with `X_val`/`y_val`; rename "test" to "validation" in tables, chart titles and prose; rerun and update the quoted numbers. Pablo already did this in 04 |
| Threshold on validation data | Helen | `train_final.py`, `08_final_model.ipynb` | Fit on train, `select_threshold(y_val, proba_val)`, then one `evaluate(model, X_test, y_test, threshold=t)`. Save the precision/recall-vs-threshold chart (04 has an example on all features) |
| Dataset versioning | Pablo (done) | `collect.py`, `docs/DATA.md` | Version pinned, SHA-256 verified. Lilly: mention it in the cleaning notebook intro and the fresh-clone check |
| Repository documentation | Pablo (modeling, data), Lilly (final README check) | `README.md`, `docs/` | README sections for versioning and evaluation protocol are updated; Lilly adds the deployment run steps and ticks the checklist after the fresh-clone run |
| Redundant recommendations | Helen | `reports/executive_summary.md` | Recommendations 1 and 4 both say "validate before use"; merge to three distinct actions (get verified outcomes; confirm label definition and input timing; set the threshold from costs on validation data) |
| Include visualizations | Helen | `reports/executive_summary.md` | Embed two figures with captions, for example `leakage_rule_evidence.png` and the threshold chart from 08. Change "Use training data for this decision" to validation data, and "Reusing the test set limits..." to the new protocol |
| Contribution balance, consistent commits | everyone | GitHub | Commit as you go (several small commits per task, not one at the end), open the PR early as a draft, review the PR assigned to you with a real comment |
