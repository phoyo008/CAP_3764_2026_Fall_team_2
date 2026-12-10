# Executive Summary Report

Team Number: 2  
Date: December 10, 2026  
Subject: Corporate Financial Risk Assessment

## Project Goal

We examined whether company financial indicators can distinguish records labeled at risk in the Corporate Financial Risk Assessment dataset. The model is a screening aid for further review; it is not validated to predict future default and must not be used by itself to approve or deny credit.

## Data and Major Findings

The Kaggle dataset contains 5,000 records. The cleaning workflow removed 1,425 exact duplicates and retained 3,575 company records with no missing values; 575 (16.08%) carry the at-risk label. The records cover 40 quarter ends from 2015 through 2024, with one observation per company.

Notebook 06 found strong evidence that the label is rule-like: a depth-2 tree using debt-to-equity ratio and cash flow reproduced the labels, and the ratio derived from liabilities and assets had a Spearman correlation of 1.000 with debt-to-equity ratio. The dataset documentation does not confirm the label-generation process, so these findings indicate possible target leakage rather than establish how the labels were created. We excluded Debt_Equity_Ratio, Cash_Flow, and Total_Liabilities from the final 14-feature model.

![Debt-to-equity ratio distribution and cash-flow relationship by dataset risk label.](figures/leakage_rule_evidence.png)

*Figure 1. Notebook 06 evidence: labels separate sharply above a debt-to-equity ratio of 2.50, consistent with a possible rule-based target.*

On five-fold stratified cross-validation using training data, gradient boosting had mean average precision (AP) of 0.410, compared with 0.323 for logistic regression and 0.161 for the no-skill baseline. We selected gradient boosting for the reduced-feature model. The classification threshold was chosen by maximizing F1 on the validation split only (threshold 0.117). After selection, we refit on train plus validation and evaluated the test split once. Test results were precision 0.171, recall 0.687, F1 0.274, ROC-AUC 0.607, and AP 0.378. The low precision means many flagged records are false alarms; these metrics describe agreement with the dataset label, not real-world default risk.

![Exploratory precision-recall AUC comparison for all features and reduced feature sets.](figures/leakage_sensitivity_pr_auc.png)

*Figure 2. Notebook 06 exploratory comparison shows how removing suspected label-rule features reduces PR-AUC; its earlier test scores are not the final model results reported above.*

## Recommendations

1. Confirm the label definition and obtain independently verified future outcomes before claiming predictive value.
2. Record the Kaggle source/version, retrieval date, and a checksum for each downloaded dataset; retain the reproducible collect and clean steps.
3. Set any operational threshold from documented costs of missed risk and false alarms, and require human review. Do not base lending decisions on this prototype.

## Analytical Overview and Limitations

We used a stratified 60/20/20 train/validation/test split with random state 42. Cross-validation guided model choice, validation selected the threshold, and the test set was reserved for one final evaluation. Earlier notebooks repeatedly inspected the former test split, so the final results remain exploratory and are not a fully independent estimate. One record per company, no stated forecasting horizon, possible proxies for excluded leakage variables, and an unconfirmed label-generation method limit conclusions. Independent time-based validation is needed before deployment for consequential decisions.

## Deployment

The team deployed a FastAPI service with a Streamlit interface for individual and batch screening. The public app is available at [https://cap3764-team2-risk.onrender.com/](https://cap3764-team2-risk.onrender.com/). The deployment demonstrates the workflow; it does not change the model's limitations or make its scores validated credit predictions.
