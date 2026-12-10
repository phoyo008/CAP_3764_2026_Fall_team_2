# What the data showed
- 3,575 companies; only 16.1% (575) at risk, so accuracy is misleading and we judge models by precision, recall and PR-AUC
- Debt-to-equity separates the groups sharply: median 0.59 (not at risk) vs 2.92 (at risk)
- Net income and cash flow are almost the same column (correlation 1.00)
- Sector barely matters (chi-square p = 0.18)
notes:
Two things from EDA shaped everything after. Only about one in six companies is at risk, so a model that
always says "safe" would look accurate; that is why we report PR-AUC, where guessing scores 0.161.
And debt-to-equity separates the two groups far more sharply than real financial data usually does.
That was our first hint that something was off with the label.

Source: 01_eda_numerical.ipynb §8 Key findings; 02_eda_categorical.ipynb Key Insights.
---
# A perfect score was a warning sign
- With all inputs, the best models reach **PR-AUC 1.000**: no real risk model does that
- The label follows a rule: **at risk** if debt-to-equity > 2.5 **or** cash flow < 0, which reproduces **3,574 of 3,575** labels
- A two-split decision tree finds that rule by itself (**0.999** agreement on validation data)
- Meaning: the models were rediscovering how the label was made, not learning risk (target leakage)
figure: reports/figures/leakage_rule_evidence.png | Debt-to-equity and cash flow by label (06_leakage_and_sensitivity)
notes:
A perfect score on a risk problem is a red flag, not a result. A hard boundary at a round number like 2.50
is what a labelling rule looks like. Of the 575 at-risk companies, 475 come from the debt rule; of the other
100, 99 have negative cash flow, and no safe company has negative cash flow. So we removed debt-to-equity,
cash flow, and total liabilities (which rebuilds debt-to-equity from assets: Spearman 1.000).

Source: 06_leakage_and_sensitivity.ipynb §2, §3 (tree), §4 (proxy check), §5 (all-features PR-AUC),
§7.1 (explicit rule).
---
# Without the rule inputs, what is left is mostly the rule
- Reduced models (14 inputs): validation **PR-AUC 0.288 to 0.375** vs **0.161** for guessing; at the default cut-off the tree models catch about 1 in 5 at-risk companies
- Tuning helped modestly: gradient boosting validation PR-AUC **0.3513 → 0.3786**, and part of the gain may be chance
- But net income is a near-copy of cash flow (correlation **0.999999**): in out-of-fold predictions on the training rows, the model flags every at-risk company with negative cash flow and scores debt-rule ones like safe ones (**0.133** vs **0.137**)
- Drop those near-copies too (12 inputs) → CV PR-AUC **0.201 to 0.251**, close to guessing
figure: reports/figures/leakage_sensitivity_pr_auc.png | PR-AUC as leakage columns are dropped (06_leakage_and_sensitivity)
notes:
Once the three rule inputs are gone, validation PR-AUC drops from 1.000 to 0.288 to 0.375, and recall at the
0.5 cut-off is 0.183 to 0.200 for the tree models. But the reduced set still contains net income and return on
assets, which are near-copies of cash flow (correlation 0.999999; signs differ in only 3 rows). In out-of-fold
predictions on the training rows (not validation or test performance), the reduced model gives at-risk
companies with negative cash flow a
mean probability of 0.985 and flags all of them; companies at risk only through the debt rule get 0.133, the
same as safe companies (0.137). So most of the remaining score is the cash-flow half of the rule.
Tuning (learning_rate 0.1, max_depth 2, max_iter 200) raised validation PR-AUC from 0.3513 to 0.3786; the
deployed model uses the default settings (train_final.py). The deployed app uses these same 14 inputs, so
every score it shows carries this limit. Keeping 14 or moving to 12 inputs is open team decision #48.

Source: 06_leakage_and_sensitivity.ipynb §5 (validation metrics), §7.2 (near-copies), §7.3 (12-input CV),
§7.4 (who is flagged, out-of-fold on training rows); 07_tuning.ipynb §4 and §5 (after #62); src/risk_data/train_final.py.
---
# What this means
- **A screening aid, not a credit decision:** use scores only to prioritise further review
- **The label is a rule, not observed defaults:** results may not transfer to real companies until tested on verified outcomes
- **Cut-off chosen on validation data, never the test set;** in practice it should be set from the cost of missed risk vs false alarms
- **Always run a leakage check** before trusting a near-perfect score
notes:
The most useful thing this project produced may be the leakage check itself: a two-split tree and a
drop-and-refit table caught a problem that a perfect score was hiding. Other limits: one snapshot per
company (screening, not forecasting), a small validation set (715 rows), and the test set was reused across
notebooks 04 to 07 in the second submission. The deployed cut-off was chosen on the validation split
(best F1), then the model was refit and scored once on the test set (src/risk_data/train_final.py).

Source: 06_leakage_and_sensitivity.ipynb §8 Limitations; 07_tuning.ipynb §6 Limits;
reports/executive_summary.md Recommendations.
