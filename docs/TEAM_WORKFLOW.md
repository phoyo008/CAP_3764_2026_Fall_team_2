# Second Submission — Team Workflow

Goal: one cohesive, reproducible project (collect → clean → EDA → model → report) that
addresses the feedback from submission 1. Every task is its own branch, its own PR with a
real description, and a review from a *different* teammate.

## Task assignments

Every member owns distinct pieces of the pipeline, opens their own PRs, and reviews others.
Pablo already did the setup and the core modeling code, so Pablo takes **no new work** beyond
the modeling PR and reviews. See `docs/MODELING_NOTES.md` for findings and briefs.

| # | Owner | Branch | Deliverable |
|---|-------|--------|-------------|
| 1 | Pablo | `feature/modeling` | `src/risk_data/modeling.py`, `tests/`, `notebooks/04_modeling.ipynb`, `scikit-learn`/`pytest` pinned in the env. **Already built; this PR goes first** so everyone can import it |
| 2 | Lilly | `feature/cleaning-notebook` | `notebooks/00_data_cleaning.ipynb`: run `risk_data.clean`, before/after row counts, documented missing-value strategy (numeric = median; categorical = none found, state the rule) |
| 3 | Lilly | `feature/model-tuning` | `notebooks/07_tuning.ipynb` (brief in MODELING_NOTES) |
| 4 | Jorlfran | `feature/categorical-eda-update` | Update `02_eda_categorical.ipynb`: load via `risk_data`, comments, section headers, remove unused cells |
| 5 | Jorlfran | `feature/leakage-sensitivity` | `notebooks/06_leakage_and_sensitivity.ipynb` (brief in MODELING_NOTES) |
| 6 | Helen | `docs/numerical-eda-cleanup` | Tidy `01_eda_numerical.ipynb`; add a short "what this means for modeling" cell |
| 7 | Helen | `feature/feature-importance` | `notebooks/05_feature_importance.ipynb` (brief in MODELING_NOTES) |
| 8 | Helen | `docs/executive-summary` | `reports/executive_summary.md` (max 600 words, template sections) from executed results |
| 9 | Jorlfran | `docs/final-repo-check` | Fresh-clone run (env, collect, clean, every notebook top to bottom) and README/checklist fixes |

Per person: Pablo 1 PR, Lilly 2, Jorlfran 3, Helen 3. Pablo's other contribution is review (below).

## Review rotation (so PR activity is balanced)

Every PR needs one reviewer who is not the author, and the reviewer leaves at least one real comment.

| PR | Author | Reviewer |
|----|--------|----------|
| 1 | Pablo | Lilly |
| 2, 3 | Lilly | Pablo (2), Helen (3) |
| 4, 5, 9 | Jorlfran | Lilly (4), Pablo (5), Helen (9) |
| 6, 7, 8 | Helen | Jorlfran (6), Lilly (7), Pablo (8) |

Reviews: Pablo 3, Lilly 3, Helen 2, Jorlfran 1. Each PR description: what changed, why, how to
test it, and results from executed output.

## Rubric alignment

| Rubric (20 pts each) | Where it is earned | Owners |
|----------------------|--------------------|--------|
| Data science lifecycle | 00 cleaning, 01/02 EDA, 04 to 07 modeling, summary: all phases connected | everyone |
| Reproducibility and technical rigor | pinned env, installable package, tests, data instructions, fresh-clone check (#9) | Pablo, Jorlfran |
| Modeling and evaluation | 04 core models, 05 importance, 06 leakage, 07 tuning, with honest limitations | Pablo, Helen, Jorlfran, Lilly |
| Communication and reporting | executive summary (#8) and labelled figures | Helen |
| GitHub collaboration | 9 PRs across 4 people, review rotation, descriptive commits | everyone |

Collaboration tips: commit small and often on your own branch; use descriptive commit messages
and PR descriptions; each person should also open a GitHub issue for their own task if they
want issue credit (optional, not created for you). Submit the peer-review form individually.

## Timeline

1. **Day 1**: Pablo pushes the modeling PR (#1); Lilly reviews and it merges. Everyone pulls `main`, recreates the env, and runs the load-working skill.
2. **Days 2 to 4**: Lilly (#2, #3), Jorlfran (#4, #5), Helen (#6, #7) in parallel. #3, #5 and #7 need the merged modeling module.
3. **Days 5 to 6**: Helen writes the executive summary (#8) from executed results; reviewers check numbers against notebooks.
4. **Day 7**: Jorlfran runs the fresh-clone check (#9) and fixes what fails.
5. **Before submitting**: each member files the peer-review form; README checklist updated.


---

# Third Submission: Deployment (FastAPI + Streamlit)

Due: presentation and live demo **Thursday, Dec 10** (5:00 to 7:00 PM). Executive summary, repo review,
deck on Canvas, and each member's peer-review form are due the same day.

Interface between all pieces: **`docs/DEPLOYMENT_CONTRACT.md`** (read it first; change it only by PR).
Same rules as before: one branch per task, one PR per task with a real description, reviewed by someone else,
conventional commits, never commit to `main`, never commit data or model files.

Pablo will not present, so he takes the largest share of code and reviews. Everyone else owns one code PR,
one smaller task, and part of the presentation.

## Second-submission feedback: who fixes what

The professor's five comments, mapped to owners. Details and exact steps are in the
"Third-submission briefs" table of `docs/MODELING_NOTES.md`. Each fix goes in the owner's own PR.

| Feedback | Fix | Owner | Status |
|----------|-----|-------|--------|
| Investigate target construction and leakage | Exploratory finding in MODELING_NOTES; re-derive in notebook 06 | Pablo (finding), Jorlfran (notebook) | finding written, notebook open |
| Improve dataset versioning | Pinned Kaggle version + SHA-256 check, `docs/DATA.md` | Pablo | done |
| Update repository documentation | README, DATA, MODELING_NOTES, contract; final README check | Pablo, Lilly | in progress |
| Avoid repeated use of the test set | Train/validation/test split in `modeling.py`; notebooks 04 to 07 use validation, test only in 08 | Pablo (module, 04), Helen (05, 08), Jorlfran (06), Lilly (07) | module and 04 done |
| Threshold from validation data | `select_threshold` helper; applied in `train_final` | Pablo (helper), Helen (final model) | helper done |
| Reduce redundant recommendations, add visualizations | Executive summary rewrite | Helen | open |
| Balance contributions, commit consistently | Small commits through the task, draft PRs early, real reviews | everyone | ongoing |

## Task assignments

| # | Owner | Branch | Deliverable |
|---|-------|--------|-------------|
| 10 | Pablo | `docs/deployment-contract` | `docs/DEPLOYMENT_CONTRACT.md` and this workflow section |
| 11 | Helen | `feature/final-model` | `src/risk_data/train_final.py`, `notebooks/08_final_model.ipynb`, `models/model.pkl` + `models/metrics.json` (generated, gitignored), tests |
| 12 | Pablo | `feature/predict-module` | `src/risk_data/predict.py`, unit tests, new pinned deps in the env yml |
| 13 | Jorlfran | `feature/fastapi-service` | `src/risk_api/`, `TestClient` tests |
| 14 | Lilly | `feature/streamlit-app` | `app/streamlit_app.py`, sample batch CSV script |
| 15 | Pablo | `chore/ci-docker` | GitHub Actions pytest workflow, `Dockerfile`, `docker-compose.yml`, smoke test, `docs/DEMO.md` |
| 16 | Helen | `docs/final-report` | Updated `reports/executive_summary.md` (feedback fixes + deployment paragraph, max 600 words) and deck skeleton |
| 17 | Jorlfran | `docs/deck-technical` | Deck sections: leakage, tuning, limitations, recommendations |
| 18 | Lilly | `docs/final-repo-check` | Fresh-clone run (env, train_final, API, Streamlit, tests), README and checklist update |

Per person: Pablo 4 (incl. contract), Helen 2, Jorlfran 2, Lilly 2. Pablo's extra load is because he is not presenting.

## Individual workflows

### Pablo (contract, predict module, CI/Docker, reviews)
1. Push `docs/deployment-contract`, open the PR, get Lilly or Helen to approve, merge. Day 1.
2. `feature/predict-module`: branch from `main` after the contract merges. Write tests first (RED), then
   `predict.py` (`load_artifacts`, `predict_one`, `predict_batch`) per the contract. Until Helen's artifact
   exists, test with a tiny pipeline fitted on a few cleaned rows. Add the pinned deps to the env yml
   (`fastapi`, `uvicorn`, `python-multipart`, `pydantic`, `httpx`, `streamlit`, `joblib`, `requests`),
   rebuild the env, run `pytest`. Open PR, reviewer: Jorlfran. Day 2.
3. `chore/ci-docker`: after the API and Streamlit PRs are merged, add the pytest workflow
   (`.github/workflows/`), Dockerfile and compose for API + Streamlit, a smoke test that hits `/health`
   and `/predict`, and `docs/DEMO.md` (exact commands, sample inputs, expected output, what to say if the
   demo fails) so Lilly can run the demo without him. Reviewer: Helen. Day 3 to 4.
4. Reviews: Jorlfran's API PR, Helen's report PR (check every number against executed notebook output).
   Leave at least one substantive comment on each.
5. Submit his own peer-review form.

### Helen (final model artifact, report, deck skeleton)
1. `feature/final-model`: branch from `main`. Write tests first: artifact loads, `metrics.json` has
   `threshold`, `features`, `test_metrics`, and feature list matches the contract.
2. Write `train_final.py` (run with `python -m risk_data.train_final`): `load_model_data`, `split_features`,
   drop `Debt_Equity_Ratio`, `Cash_Flow`, `Total_Liabilities`, `make_train_val_test_split`, fit the chosen
   pipeline on train only, pick the threshold on the **validation** part with `select_threshold` (never the
   test set), evaluate once on test at that threshold, write `models/model.pkl` (joblib) and `models/metrics.json`. Use the same
   `random_state` as the other notebooks.
3. `notebooks/08_final_model.ipynb`: explain the model choice and threshold with a precision/recall vs
   threshold chart saved to `reports/figures/`; state limitations honestly. Must pass Restart & Run All.
   Add `models/*` to `.gitignore` (keep `models/.gitkeep`). PR reviewer: Lilly. Day 1 to 2.
4. `docs/final-report`: after the demo works, update the executive summary with the 2nd-submission
   feedback and one deployment paragraph (max 600 words, numbers only from executed output). Build the
   deck skeleton (agenda, project topic and goal, dataset: variables, time span, source) and the problem
   and data slides. Reviewer: Pablo. Day 3 to 4.
5. Present the problem/data section. Submit the deck on Canvas. Submit her peer-review form.

### Jorlfran (FastAPI service, technical deck sections)
1. `feature/fastapi-service`: branch from `main`. Using the contract and a stub model, write tests first
   with `TestClient`: `/health` ok, `/predict` valid and invalid payload (422), `/predict/batch` valid CSV,
   empty CSV (400), missing columns (400), model files missing (503).
2. Implement `src/risk_api/main.py` with Pydantic request/response models; call only
   `risk_data.predict`. Run with `uvicorn risk_api.main:app` and check `/docs` works.
   Reviewer: Pablo. Day 2 to 3.
3. `docs/deck-technical`: slides for EDA key insights, leakage finding (rule-like label), reduced-feature
   results, tuning, limitations, recommendations, taking numbers from notebooks 05 to 07 only.
   Reviewer: Helen. Day 3 to 4.
4. Review Pablo's predict-module PR. Present the modeling, leakage and limitations sections.
   Submit his peer-review form.

### Lilly (Streamlit app, fresh-clone check, demo)
1. `feature/streamlit-app`: branch from `main`. Build `app/streamlit_app.py` against the API contract
   (mock the API responses until the service is merged): single-company form with the 14 inputs and
   sector dropdown, risk gauge or probability bar, threshold slider, batch CSV upload with results table
   and CSV download, friendly message if the API is down, short caveat text from the executive summary.
   API base URL from `RISK_API_URL`.
2. Add a small script to generate a sample batch CSV from `data/processed/cleaned_data.csv`
   (feature columns only). Reviewer: Jorlfran. Day 2 to 3.
3. Review Helen's `feature/final-model` PR (Day 1 to 2).
4. `docs/final-repo-check`: on a fresh clone, create the env, run collect, clean, `train_final`, start the
   API and Streamlit, run `pytest` and every notebook top to bottom. Fix README and checklist items that
   fail. Reviewer: Helen. Day 4.
5. Run the live demo in class using Pablo's `DEMO.md`. Present the deployment section.
   Submit her peer-review form.

## Review rotation

| PR | Author | Reviewer |
|----|--------|----------|
| 10 contract | Pablo | Lilly |
| 11 final model | Helen | Lilly |
| 12 predict module | Pablo | Jorlfran |
| 13 FastAPI | Jorlfran | Pablo |
| 14 Streamlit | Lilly | Jorlfran |
| 15 CI/Docker | Pablo | Helen |
| 16 final report | Helen | Pablo |
| 17 deck technical | Jorlfran | Helen |
| 18 repo check | Lilly | Helen |

## Timeline

| Day | Date | Goal |
|-----|------|------|
| 1 | Sun Dec 6 | Contract PR merged. Everyone pulls `main` and rebuilds the env. Helen and Pablo start the artifact and predict module; Jorlfran and Lilly start against stubs |
| 2 | Mon Dec 7 | Final model and predict module PRs merged. New deps pinned in the env yml |
| 3 | Tue Dec 8 | FastAPI and Streamlit PRs merged and cross-reviewed. Pablo starts CI/Docker and `DEMO.md` |
| 4 | Wed Dec 9 | Report, deck and repo-check PRs merged. Full demo rehearsal from a fresh clone. Deck frozen and submitted on Canvas |
| 5 | Thu Dec 10 | Present, demo, Q&A. Peer-review forms filed |

## Presentation split (10 to 15 min + Q&A)

| Section | Presenter |
|---------|-----------|
| Problem, dataset, cleaning | Helen |
| EDA insights, modeling, leakage, tuning, limitations | Jorlfran |
| Deployment architecture and live demo | Lilly |
| Q&A | everyone present (extra point for each active participant) |

Pablo does not present; he provides the technical notes for the deployment slides and the `DEMO.md` run guide.
