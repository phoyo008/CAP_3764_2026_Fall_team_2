# Free Render deployment

This setup runs one public Streamlit web service. FastAPI stays private inside the same service, and Streamlit calls it at `http://127.0.0.1:8000`. The dataset and trained model are generated during the build and are not committed to GitHub.

## Create the service

After this branch is merged, sign in to Render and create a **New Web Service** connected to `phoyo008/CAP_3764_2026_Fall_team_2`. Choose the `main` branch and the **Free** instance type. Set:

- Runtime: Python 3
- Build command: `pip install -r deploy/requirements.txt && pip install --no-deps -e . && python -m risk_data.collect && python -m risk_data.clean && python -m risk_data.train_final`
- Start command: `python deploy/start_service.py`
- Health check path: `/_stcore/health`
- `PYTHON_VERSION`: `3.11.16`
- `RISK_API_URL`: `http://127.0.0.1:8000`
- Secret environment variable: `KAGGLE_API_TOKEN`

Create a Kaggle API token in your Kaggle account and enter it directly in Render's secret environment settings. **Do not put the token in GitHub, this file, or chat.** KaggleHub uses the token to download the pinned project dataset during the build; the collector verifies its checksum before training.

When the build finishes, Render provides a public `onrender.com` URL. Share that Streamlit URL for the demo. The app is public to anyone with the link.

## Free-service behavior

Render's free web service may sleep after a period without requests, so the first visit can take about a minute while it wakes. Open the URL before class and wait for the app to finish loading. The free service is suitable for a class demo; it is not a continuously available production deployment.

Keep the app's caveat visible during the demo: its scores are screening aids, not validated predictions.
