# Agenda
- Problem, data and cleaning: Helen
- What the models found: Jorlfran
- Deployment and live demo: Lilly
- Questions
notes:
About 10 to 15 minutes in total, then questions. The live demo runs from this same app:
the last slide links straight to it.
---
# Problem and goal
- **Question:** can company financial indicators tell apart companies labeled financially at risk?
- **Use:** a screening aid that prioritises companies for further review, not a credit decision
- **Approach:** the full lifecycle: collect → clean → explore → model → deploy
- **Key question along the way:** how far can the result be trusted?
notes:
We set out to see which financial and macroeconomic characteristics go with a company being labeled
at risk, and whether a model can screen for it. From the start we framed it as a screening aid: the label
is a dataset label, not an observed default, so the model must not approve or deny credit on its own.
The last point turned out to be the main story: the label looks rule-generated, which Jorlfran covers.

Source: reports/executive_summary.md Project Goal; README.md Project goal.
---
# The data and how we cleaned it
- Kaggle "Corporate Financial Risk Assessment" dataset, version 1, checksum-verified: **5,000 rows × 20 columns**
- Financial figures (assets, income, cash flow, debt-to-equity …), macro indicators (GDP growth, interest, inflation) and 6 industry sectors
- Removed **1,425** exact duplicate rows (no conflicting copies); **0** missing values → **3,575** companies
- One record per company, 40 quarter ends from 2015 to 2024; **575 (16.1%)** labeled at risk
notes:
The download script pins the dataset version and checks its SHA-256, so every clone analyses the same file.
The 1,425 duplicates repeated an earlier company and date with identical values, so keeping the first copy
lost nothing. There were no missing cells; the team rule (median fill for numbers) replaced 0 values.
Only about one company in six is at risk: that imbalance drives how the models are judged.

Source: 00_data_cleaning.ipynb §2 (audit), §4 (before and after), §5 (missing values), §6 (verification);
reports/executive_summary.md Data; README.md Dataset at a Glance.
