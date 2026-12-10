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
- The label follows a rule: **at risk** if debt-to-equity > 2.50 **or** cash flow ≤ 27,866.62
- A two-split decision tree reproduces the label with **100% agreement**
- Meaning: the models were rediscovering how the label was made, not learning risk (target leakage)
figure: reports/figures/leakage_rule_evidence.png | Debt-to-equity and cash flow by label (06_leakage_and_sensitivity)
notes:
A perfect score on a risk problem is a red flag, not a result. A hard boundary at a round number like 2.50
is what a labelling rule looks like, and a tree with two splits reproduces every test label. So we removed
debt-to-equity, cash flow, and total liabilities (which rebuilds debt-to-equity from assets: Spearman 1.000).

Source: 06_leakage_and_sensitivity.ipynb §2, §3 (rule), §4 (proxy check), §5 (all-features PR-AUC).
---
# Without the rule inputs, the signal is weak
- Best model (gradient boosting): **PR-AUC 0.378** vs **0.161** for guessing, about **2.3×** better at ranking, but weak
- At the default cut-off it catches fewer than 1 in 4 at-risk companies (recall **0.226**)
- Tuning helped modestly: gradient boosting validation PR-AUC **0.3513 → 0.3786**, still weak, and part of the gain may be chance
- The model still leans on net income, a near copy of cash flow (shuffling it costs **0.214** PR-AUC), so part of the rule remains
figure: reports/figures/leakage_sensitivity_pr_auc.png | PR-AUC as leakage columns are dropped (06_leakage_and_sensitivity)
notes:
Once the rule inputs are gone, PR-AUC drops from 1.000 to around 0.34 to 0.38. There is some signal, but
it is weak. Tuning gradient boosting on the training rows (learning_rate 0.1, max_depth 2, max_iter 200)
raised validation PR-AUC from 0.3513 to 0.3786; the validation set has few at-risk companies, so a gain of
a few hundredths may partly be chance. The deployed model uses the default settings (train_final.py).
The bigger limit is the data and the label, not the model settings. Even this number is partly
the rule: the deployed app uses these same 14 inputs, net income included, so every score it shows
carries this limit. Dropping the proxies too is open team decision #48.

Source: 06_leakage_and_sensitivity.ipynb §5 (reduced-set metrics) and §7 (2.3×); 07_tuning.ipynb §3 to §5 (validation comparison, after #62);
05_feature_importance.ipynb §3 (0.214); deployed features in src/risk_data/train_final.py.
---
# What this means
- **A screening aid, not a credit decision:** use scores only to prioritise further review
- **The label looks synthetic:** results may not transfer to real companies until tested on verified defaults
- **Cut-off chosen on validation data, never the test set;** in practice it should be set from the cost of missed risk vs false alarms
- **Always run a leakage check** before trusting a near-perfect score
notes:
The most useful thing this project produced may be the leakage check itself: a two-split tree and a
drop-and-refit table caught a problem that a perfect score was hiding. Other limits: one snapshot per
company (screening, not forecasting), only 115 at-risk test companies, and the test set was reused across
notebooks 04 to 07 in the second submission. The deployed cut-off was chosen on the validation split
(best F1), then the model was refit and scored once on the test set (src/risk_data/train_final.py).

Source: 06_leakage_and_sensitivity.ipynb §7 Limitations; 07_tuning.ipynb §6 Limits;
reports/executive_summary.md Recommendations.
