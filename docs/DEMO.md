# Live demo run guide (Dec 10)

For whoever runs the demo. You do not need to understand the code: follow the steps in order.
Rehearse the whole guide once on the machine you will present from, **at least a day before**.

> **Status:** the API (`src/risk_api/`), the Streamlit app (`app/`) and `train_final` are on `main`.
> Lilly rehearsed sections 2 and 3 on Dec 9 and they worked as written. The expected numbers below were
> reproduced on `main` after the validation-threshold fix (#57), which moved the default cut-off from 0.54
> to 0.12. They hold only for that model: if `train_final` or the cleaned data changes, rerun the rehearsal
> and update them; never type numbers from memory.

## 0. What the demo shows (30 seconds of context)

A model screens companies for financial risk. The **API** (FastAPI) scores companies; the **web app**
(Streamlit) is the front end. The model deliberately does **not** use `Debt_Equity_Ratio`,
`Cash_Flow` or `Total_Liabilities`, because the labels look rule-generated from those columns
(notebook 06). Say this in one sentence: *"We deployed the model without the rule columns, not the 100% one."*
Do not call it "the honest model": `Net_Income` and `Return_on_Assets` still mirror the cash-flow part of the
rule (see `docs/MODELING_NOTES.md`), so the companies it flags are mostly the negative-income ones.

## 1. Setup the day before (about 10 minutes)

```bash
git checkout main && git pull
conda env update -f environment-cap3764-final-project.yml --prune
conda activate cap3764-risk
python -m risk_data.collect          # needs Kaggle credentials; skip if data/processed already exists
python -m risk_data.clean
python -m risk_data.train_final      # writes models/model.pkl and models/metrics.json
python -m pytest -q                  # everything should pass
```

Check the files exist: `ls models/` shows `model.pkl` and `metrics.json`.
If `train_final` fails, stop and message Helen (she owns it); do not edit the code.

## 2. Start the demo (two terminals, both in the repo root, both with `conda activate cap3764-risk`)

Start both with `python -m ...`, not the bare `uvicorn` / `streamlit` commands. The bare commands can
pick up a different Python installed on the machine (older scikit-learn, version warning when the model
loads); `python -m` always uses the active conda env.

**Terminal 1: API**
```bash
python -m uvicorn risk_api.main:app --port 8000
```
Open http://localhost:8000/health in a browser. You should see `"status": "ok"` and
`"model_loaded": true`. If `model_loaded` is false or you get 503, the model files are missing: redo step 1.

**Terminal 2: web app**
```bash
python -m streamlit run app/streamlit_app.py
```
It opens http://localhost:8501. The sidebar should say **API is running**.
The page menu at the top of the sidebar also has **Presentation**, the slide deck (same app, local or live).

Make the sample file for the batch part (Terminal 2 before starting Streamlit, or a third tab):
```bash
python scripts/make_sample_batch.py --rows 50 --with-id    # writes data/processed/sample_batch.csv
```

### Live version (no setup)

The same app and API also run on Render's free plan:

- App: https://cap3764-team2-risk.onrender.com
- API docs: https://cap3764-team2-risk-api.onrender.com/docs

Open both about five minutes before presenting: free services sleep when idle and the first request can
take about a minute. The app uses a private API inside its own service; the public API is a separate
instance built from the same code. Before trusting the numbers in section 3 on the live version, open
https://cap3764-team2-risk-api.onrender.com/health and check the threshold is about **0.12**. If it
shows 0.54 the service is still on the older model and needs a redeploy from `main`; use the local run
instead. The batch sample file still has to be made locally (command above) before uploading it.

## 3. Demo script (about 3 to 4 minutes)

1. **Show the API is real (20 s).** Open http://localhost:8000/docs, expand `POST /predict`, point out the
   14 inputs. Say the app only talks to this API, never to the model directly.
2. **Single company (60 s).** In the app, **Single company** tab, pick the sector and type these real
   rows from the dataset (copy exactly), then click **Predict**:

   | Field | Company A (labeled at risk) | Company B (labeled not at risk) |
   |-------|-----------------------------|---------------------------------|
   | Industry sector | Energy | Technology |
   | Total Assets | 206466910.66 | 467613244.34 |
   | Current Assets | 77388885.18 | 172524177.03 |
   | Current Liabilities | 3096632.21 | 21222455.93 |
   | Net Income | 19753849.91 | 69915724.12 |
   | Revenue | 62490029.26 | 37765801.09 |
   | Operating Income | 4374302.0482 | 4909554.1417 |
   | Return on Assets | 0.0957 | 0.1495 |
   | Working Capital Ratio | 24.99 | 8.13 |
   | Stock Price Close | 466.21 | 990.46 |
   | Volatility Index | 10.1 | 39.49 |
   | GDP Growth Rate | -4.3 | 6.66 |
   | Interest Rate | 2.07 | 5.78 |
   | Inflation Rate | 7.37 | 7.88 |

   Expected at the default cut-off (0.12): Company A **86.1%**, flagged at risk; Company B **8.9%**, not
   flagged. **Change the sector to Technology for Company B.** The box stays on Energy after Company A, and
   with Energy left selected B scores 11.9%, which is just above the cut-off and gets flagged. Honest
   framing: these two rows were picked because they come out right; the model is weak (reduced-set test AP
   about 0.34 to 0.38 vs 0.16 for guessing) and at this low cut-off most of the companies it flags are
   false alarms. Do **not** hide that; say "this is why it is a screening aid, not a decision maker".
3. **Cut-off (30 s).** Untick "Use the model's default cut-off" and move the slider up: fewer companies get
   flagged. Explain the trade-off: more flagged means more false alarms, fewer means more missed risk.
4. **Batch (60 s).** **Batch (CSV)** tab, upload `data/processed/sample_batch.csv`, click **Score file**.
   Show "Companies scored" (should be **50**), "Flagged as at risk" (should be **25**), the table, and click
   **Download results (CSV)**.
5. **Error handling (30 s, optional).** Upload an empty or wrong CSV: the app shows a readable message,
   not a crash.
6. **Close with the caveat** shown in the yellow box: screening aid, not validated on independent data.

## 4. If something breaks

| Symptom | Fix |
|---------|-----|
| App says "Cannot reach the risk API" | Terminal 1 is not running, or wrong port. Restart `python -m uvicorn ...`; if the API is elsewhere set `RISK_API_URL` before `python -m streamlit run` |
| scikit-learn version warning when the API starts | A different Python is running it. Stop it, `conda activate cap3764-risk`, start it with `python -m uvicorn ...` |
| `/health` returns 503 or `model_loaded: false` | `models/` is empty: run `python -m risk_data.train_final` |
| `ModuleNotFoundError: fastapi` / `streamlit` | Env is stale: `conda env update -f environment-cap3764-final-project.yml --prune` |
| Port already in use | Use `--port 8001` in the uvicorn command and set `RISK_API_URL=http://localhost:8001` |
| Batch upload rejected | The CSV is missing a column. Regenerate it with `make_sample_batch.py` |
| Nothing works 10 minutes before | Use the **fallback**: show a pre-recorded screen capture (record one during the rehearsal) and the API `/docs` page |

**Fallback mock (only if the real API cannot start, and say so out loud):** `python scripts/mock_api.py`
starts a fake API whose scores are made up. Never present its numbers as results.

## 5. Q&A cheat sheet (numbers must come from executed notebooks)

- *Why is the all-features model 100% and this one weak?* The label looks rule-generated from
  `Debt_Equity_Ratio` and `Cash_Flow`; trees just rediscover the rule (notebook 06).
- *Why so many false alarms?* Class imbalance (about 16% at risk) and weak signal once the rule features
  are removed. The cut-off that maximizes F1 on validation data is low (0.12), so the final model catches
  most labeled-at-risk companies but flags many others: test precision 0.17, recall 0.69
  (`models/metrics.json`). Raising the cut-off trades missed risk for fewer false alarms.
- *Can it predict future distress?* No: one observation per company, no future outcome, so this is
  classification, not forecasting (see the executive summary limitations).
- *How was the cut-off chosen?* On the validation split (20% of the data), by maximizing F1, never on the
  test set. The model was then refit on train plus validation and the test set was scored once.
- *Is the remaining signal real?* Mostly not: the label is "debt-to-equity above 2.5 or negative cash flow",
  and net income is a near copy of cash flow. Without those the models are close to guessing. That finding,
  not the score, is our main result.
- *Which dataset version?* Kaggle version 1, pinned in `collect.py` and verified by SHA-256 (`docs/DATA.md`).
