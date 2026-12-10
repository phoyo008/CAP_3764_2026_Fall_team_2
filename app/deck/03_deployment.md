# How the model is deployed
- **Model:** gradient boosting on 14 inputs, without debt-to-equity, cash flow and total liabilities (the rule columns)
- **API (FastAPI):** `/health`, `/predict` for one company, `/predict/batch` for a CSV file
- **Web app (Streamlit):** form and CSV upload; it talks only to the API, never to the model directly
- **Hosting:** runs locally or on Render from the same code
notes:
train_final fits the model, picks the cut-off, and saves the model file and its metrics; the API loads
them and the app calls the API. Keeping the app behind the API means any other tool could use the same
scores. On Render's free plan the services sleep when idle, so open them about five minutes early.

Source: src/risk_data/train_final.py; src/risk_api/main.py; app/streamlit_app.py; docs/DEMO.md;
deploy/RENDER.md.
---
# Live demo
- **One company:** two real companies from the dataset, one labeled at risk and one not
- **Cut-off:** default **0.117**, chosen on the validation split; raising it flags fewer companies
- **Batch:** score a 50-company CSV and download the results
- **What the scores mean:** on the test set, recall **0.687** but precision **0.171**: it finds most at-risk companies, but most flags are false alarms
notes:
Expected at the default cut-off (docs/DEMO.md): Company A 86.1%, flagged; Company B 8.9%, not flagged.
Switch the sector to Technology for Company B first, or it scores 11.9% and gets flagged.
Batch: 50 companies scored, 25 flagged. Moving the slider up trades false alarms for missed risk.
Close with the yellow caveat box: a screening aid, not validated on independent data.

Source: reports/executive_summary.md (threshold 0.117 chosen on the validation split; test precision 0.171,
recall 0.687); docs/DEMO.md §3 for the expected demo numbers.
