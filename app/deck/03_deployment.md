# Architecture
- The **web app** (Streamlit) is the front end: it only talks to the API over HTTP, never to the model directly
- The **API** (FastAPI) has three endpoints: `/health`, `/predict` (one company) and `/predict/batch` (a CSV file)
- The API loads the saved model through our `risk_data.predict` module
- The app and the API follow one written contract, `docs/DEPLOYMENT_CONTRACT.md`
notes:
The web app is only the front end. When you click Predict, it sends the company's numbers to our FastAPI
service. The API loads the saved model and sends back a risk score and a flag. The app never touches the
model file itself.

Source: docs/DEPLOYMENT_CONTRACT.md.
---
# What is deployed
- A gradient boosting model with **14 inputs**: an industry sector plus 13 financial numbers
- It leaves out `Debt_Equity_Ratio`, `Cash_Flow` and `Total_Liabilities`, because the labels look rule-generated from them
- `Net_Income` and `Return_on_Assets` still mirror part of that rule, so the signal that remains is weak
- The default cut-off (**0.12**) was chosen on the validation split, never the test set
notes:
In one sentence: we deployed the model without the rule columns, not the 100% one. Do not call it "the
honest model", because net income is still a near copy of cash flow. At the default cut-off the model
catches most companies labeled at risk but also flags many others (test precision 0.17, recall 0.69), so it
is a screening aid, not a decision maker.

Source: docs/DEMO.md sections 0 and 5; models/metrics.json; src/risk_data/train_final.py.
---
# Where it runs
- Two free **Render** services built straight from our GitHub repo
- The build downloads the dataset and trains the model, so no data or model file is committed
- The app uses a private API inside its own service; the public API page is a separate instance built from the same code
- Free services sleep, so the first visit can take about a minute
notes:
App: https://cap3764-team2-risk.onrender.com
API docs: https://cap3764-team2-risk-api.onrender.com/docs
Open both about five minutes before presenting. Check the threshold on the API's /health page is about 0.12.
If it shows 0.54, the live service is on the older model: use the local run instead.

Source: deploy/RENDER.md; docs/DEMO.md "Live version".
---
# Live demo
- Show the API page, then score **one company** in the form
- Move the cut-off and see which companies get flagged
- Upload a **CSV of 50 companies** and download the scored results
- Close on the caveat: a screening aid, not a decision maker
notes:
1. API page /docs: expand POST /predict, point out the 14 inputs.
2. Single company: Company A (Energy) should show 86.1%, flagged. Company B (set the sector to Technology)
   should show 8.9%, not flagged.
3. Cut-off: untick "Use the model's default cut-off" and move the slider up: fewer companies get flagged.
4. Batch: upload the 50-row file, Score file: 50 companies scored, 25 flagged at the default cut-off, then
   Download results.
5. Close with the yellow caveat.
If something breaks: docs/DEMO.md section 4, then the screen recording.

Source: docs/DEMO.md section 3 (numbers reproduced on main after #57; confirm again before presenting).