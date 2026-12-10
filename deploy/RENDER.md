# Free Render deployment

The project runs on Render's free plan as two web services, both built from the `main` branch of
`phoyo008/CAP_3764_2026_Fall_team_2`:

| Service | URL | What it serves |
|---------|-----|----------------|
| `cap3764-team2-risk` | https://cap3764-team2-risk.onrender.com | The Streamlit app and the Presentation page. FastAPI runs privately inside the same service and the app calls it at `http://127.0.0.1:8000`. |
| `cap3764-team2-risk-api` | https://cap3764-team2-risk-api.onrender.com/docs | The FastAPI service on its own, public, for showing `/docs`, `/health` and `/predict`. |

The two services are separate instances built from the same code, so they train the same model and give
the same scores. The app does not call the public API; it uses its own private one, so a sleeping API
service cannot break the app.

The dataset and the trained model are generated during each build and are not committed to GitHub.
No secrets are needed: the Kaggle dataset is public and `kagglehub` downloads it without a token; the
collector verifies its checksum before training.

## Settings

Both services: **New Web Service**, Runtime **Python 3**, branch `main`, instance type **Free**, and

- Build command: `pip install -r deploy/requirements.txt && pip install --no-deps -e . && python -m risk_data.collect && python -m risk_data.clean && python -m risk_data.train_final`
- Environment variable `PYTHON_VERSION`: `3.11.16`

App service (`cap3764-team2-risk`):

- Start command: `python deploy/start_service.py`
- Health check path: `/_stcore/health`
- Environment variable `RISK_API_URL`: `http://127.0.0.1:8000`

API service (`cap3764-team2-risk-api`):

- Start command: `python -m uvicorn risk_api.main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`

## Redeploys

Auto-deploy is on: every merge to `main` rebuilds both services, which takes about two to three minutes.
Avoid merging shortly before a demo. To confirm which model is live, open
https://cap3764-team2-risk-api.onrender.com/health and compare the threshold with `models/metrics.json`
from a local `python -m risk_data.train_final`.

## Free-service behavior

Free services sleep after a period without requests, so the first visit can take about a minute while
they wake. Open both URLs a few minutes before class and wait for them to load. The free plan is suitable
for a class demo; it is not a continuously available production deployment. Both URLs are public to
anyone with the link.

Keep the app's caveat visible during the demo: its scores are screening aids, not validated predictions.
