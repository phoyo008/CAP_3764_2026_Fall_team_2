# Agenda
- Helen: problem, dataset, and cleaning
- Jorlfran: EDA, modeling, leakage, tuning, and limitations
- Lilly: deployment and live demo
- Finish with Q&A
notes:
I will introduce the decision problem and describe how the data was collected and prepared. Jorlfran will then explain the exploratory analysis and modeling results, including the label-leakage finding. Lilly will show the deployed application and live predictions. We will close with questions.
---
# The problem and goal
- Can company indicators distinguish records labeled at risk?
- Analysts could use a score to prioritize records for closer review
- The target is the dataset’s Financial_Risk_Label
- This is a screening aid, not a credit decision or verified distress forecast
notes:
The project asks whether the financial and market indicators in this dataset can distinguish rows labeled at risk from rows not labeled at risk. In a real workflow, an analyst might use a score to decide which records to investigate first. The dataset does not establish that its label represents observed distress or future default, so we describe the task as classifying the provided label. The model is not a standalone lending or investment decision tool.
---
# The dataset
- Source: Kaggle, zoya77/corporate-financial-risk-assessment-dataset; version 1, checksum-verified
- 5,000 raw rows and 20 columns: company financials, ratios, sector, market and macro indicators
- 40 quarter-end dates, from 2015-03-31 through 2024-12-31
- Cleaning leaves 3,575 company rows; 16.1% have the at-risk label
notes:
The source and pinned dataset version are documented in docs/DATA.md. The data combines company identifiers and dates with financial statements and ratios, sector, stock-market measures, and macroeconomic indicators such as GDP growth, interest rates, and inflation. After repeated Company_ID and Date records are removed, each retained row represents one company. The cleaned data has 575 at-risk labels out of 3,575 rows, or 16.1 percent.
---
# Cleaning
- Notebook 00 runs the shared clean() function in src/risk_data/clean.py
- 5,000 rows become 3,575 after removing 1,425 repeated Company_ID–Date rows
- All 1,425 repeated rows were identical; there were 0 conflicting keys
- No missing cells were found; dates and categories were converted to usable types
notes:
The cleaning notebook shows the raw and cleaned counts and calls the shared cleaning function so the notebook and application pipeline use the same rules. Rows were removed when Company_ID and Date repeated an earlier record. The diagnostic found that every repeated row was fully identical and none of the repeated keys had conflicting values, so removing the extra copies avoids counting the same record more than once. The raw file contained no missing cells, so no imputation was needed for this dataset. Cleaning also converts Date to a datetime type and Industry_Sector and Financial_Risk_Label to categorical types, then checks the cleaned result.
