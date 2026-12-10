# CAP 3764 — Corporate Financial Risk Assessment (Team 2)

Final project for CAP 3764, Fall 2026. The repo covers the full data science lifecycle:
data collection, cleaning, numerical and categorical EDA, classification modeling with
feature importance, leakage/sensitivity checks and hyperparameter tuning, an executive
summary, and deployment of the final model behind a FastAPI service with a Streamlit front end.

**Dataset:** [Corporate Financial Risk Assessment Dataset](https://www.kaggle.com/datasets/zoya77/corporate-financial-risk-assessment-dataset)
(Kaggle) — 5,000 company records (3,575 after cleaning), 20 columns covering financial figures
(Total_Assets, Revenue, Debt_Equity_Ratio, ...), macro indicators (GDP_Growth_Rate,
Inflation_Rate), Industry_Sector, and a binary Financial_Risk_Label.

## Dataset at a Glance

| Item | Detail |
|------|--------|
| Source | Kaggle — `zoya77/corporate-financial-risk-assessment-dataset`, **version 1**, SHA-256 verified on download ([data card](docs/DATA.md)) |
| Raw size | 5,000 rows x 20 columns |
| Time span | 2015-03-31 to 2024-12-31 (`Date`) |
| Numerical variables | Total_Assets, Total_Liabilities, Current_Assets, Current_Liabilities, Net_Income, Revenue, Operating_Income, Cash_Flow, Debt_Equity_Ratio, Return_on_Assets, Working_Capital_Ratio, Stock_Price_Close, Volatility_Index, GDP_Growth_Rate, Interest_Rate, Inflation_Rate |
| Categorical variables | Industry_Sector (6 sectors), Financial_Risk_Label (0/1, 1 = at risk) |
| Identifiers | Company_ID, Date |
| Class balance | ~16.1% at risk, ~83.9% not at risk |

**Project goal:** understand which financial and macroeconomic characteristics are associated
with a company being labeled financially at risk, test whether a model can screen for it, and
be explicit about how far the result can be trusted (the label turns out to be rule-generated,
see *Modeling*).

## Setup

Requires [conda](https://docs.conda.io/) (Miniconda or Anaconda) and a free
[Kaggle account](https://www.kaggle.com/) for the data download.

```bash
git clone https://github.com/phoyo008/CAP_3764_2026_Fall_team_2.git
cd CAP_3764_2026_Fall_team_2

# run from the project root: the file also installs the local risk_data package
conda env create -f environment-cap3764-final-project.yml
conda activate cap3764-risk

python -m ipykernel install --user --name cap3764-risk --display-name "Python (cap3764-risk)"
```

All package versions are pinned in `environment-cap3764-final-project.yml`. After changing
dependencies, update it with `conda env update -f environment-cap3764-final-project.yml --prune`.
In JupyterLab, select the **Python (cap3764-risk)** kernel for every notebook.

## Getting the Data

The `data/` folders are empty on `main` on purpose: the dataset belongs to Kaggle and is
gitignored. Recreate it with the two scripts below (see *Reproduce the Analysis*). They
download the CSV to `data/raw/` and write the cleaned file to `data/processed/cleaned_data.csv`.
Manual alternative: download **version 1** of the dataset from the Kaggle link above and unzip
the CSV into `data/raw/corporate-financial-risk-assessment-dataset/`.

**Dataset versioning.** `collect.py` requests a pinned Kaggle version (not "latest") and stops
if the file's SHA-256 does not match the value stored in the code, so every clone analyses the
same bytes. Version, checksums, lineage and how to move to a new version are in
[`docs/DATA.md`](docs/DATA.md).

## Reproduce the Analysis

Run from the project root inside the `cap3764-risk` environment:

```bash
python src/risk_data/collect.py   # 1. download pinned dataset version, verify checksum -> data/raw/
python src/risk_data/clean.py     # 2. clean -> data/processed/cleaned_data.csv
python -m pytest -q               # 3. run the tests for src/risk_data
jupyter lab                       # 4. open the notebooks with the "Python (cap3764-risk)" kernel
```

Data files are gitignored, so steps 1-2 must be run once on each machine.

Run the notebooks in numeric order (00, 01, 02, 04, 05, 06, 07, 08). There is no `03`: the
numbers follow the lifecycle stages and modeling starts at 04. Every notebook loads data
through `risk_data`, so they only need `data/raw/` and `data/processed/` from steps 1-2.
To execute them all without opening JupyterLab (from the project root):

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

## Run the Deployed Demo

The final model is served by a FastAPI service, and a Streamlit app is the front end. Run from the
project root inside the `cap3764-risk` environment, after the two data steps above. The model file is
generated locally and is not committed.

```bash
python -m risk_data.train_final                    # 1. train the final model -> models/model.pkl, models/metrics.json
python -m uvicorn risk_api.main:app --port 8000    # 2. terminal 1: the API; check http://localhost:8000/health
python -m streamlit run app/streamlit_app.py       # 3. terminal 2: the app at http://localhost:8501
python scripts/make_sample_batch.py --rows 50 --with-id   # sample CSV for the app's Batch tab
```

Start the services with `python -m ...` so they use the active environment. The full demo script and
fixes for common problems are in [`docs/DEMO.md`](docs/DEMO.md); the interface between the model, API and
app is in [`docs/DEPLOYMENT_CONTRACT.md`](docs/DEPLOYMENT_CONTRACT.md). A free hosted copy is described in
[`deploy/RENDER.md`](deploy/RENDER.md).

## Project Structure

````
data/
├── raw/                          # untouched downloads (gitignored)
└── processed/                    # cleaned datasets (gitignored)
notebooks/
├── 00_data_cleaning.ipynb        # cleaning + missing-value strategy (Lilly)
├── 01_eda_numerical.ipynb        # numerical EDA (Helen)
├── 02_eda_categorical.ipynb      # categorical EDA (Jorlfran)
├── 04_modeling.ipynb             # core models and evaluation (Pablo)
├── 05_feature_importance.ipynb   # (Helen)
├── 06_leakage_and_sensitivity.ipynb  # (Jorlfran)
└── 07_tuning.ipynb               # (Lilly)
reports/figures/                  # exported charts
tests/                            # pytest tests for src/risk_data
scripts/sync_skills.sh            # mirrors .agents/skills/ into .claude/skills/
docs/TEAM_WORKFLOW.md             # task assignments, feedback fixes, reviewers, timeline
docs/MODELING_NOTES.md            # evaluation protocol, target-construction findings, notebook briefs
docs/DATA.md                      # data card: pinned dataset version, checksums, lineage
docs/DEPLOYMENT_CONTRACT.md       # interface between model files, predict module, API and app
docs/DEMO.md                      # live demo run guide
.github/workflows/tests.yml       # runs pytest on every pull request
AGENTS.md                         # rules for AI agents and teammates
.agents/skills/                   # agent skills (Codex); mirrored in .claude/skills/ (Claude Code)
src/risk_data/
├── collect.py                    # pinned, checksum-verified Kaggle download (Pablo)
├── clean.py                      # dedup, dtype conversion, median fill (Lilly)
├── modeling.py                   # train/validation/test split, pipelines, CV, threshold, metrics (Pablo)
└── predict.py                    # loads the saved model, scores one company or a batch (Pablo)
environment-cap3764-final-project.yml  # pinned conda environment (cap3764-risk)
pyproject.toml                    # makes src/risk_data installable (pip install -e .)
```

## Data Collection & Cleaning

- `collect.py` downloads the pinned dataset version with `kagglehub`, copies the CSV into
  `data/raw/` and verifies its SHA-256 checksum.
- `clean.py` reports missing values (none found), drops duplicate `Company_ID`/`Date`
  rows (**1,425 removed, 5,000 -> 3,575**), converts `Date` to datetime and
  `Industry_Sector`/`Financial_Risk_Label` to categorical, fills any numeric gaps with the
  median, and asserts no duplicates or NaNs remain.
- After cleaning, each `Company_ID` appears once, so the data behaves as a cross-section
  rather than a company time series.

## Exploratory Data Analysis

**Numerical** (`notebooks/01_eda_numerical.ipynb`): summary statistics (mean, median, std, skew,
kurtosis) for every numeric column, histograms/KDE and box plots, correlation heatmap,
financial ratios by risk label, IQR outlier audit, and a raw-vs-cleaned row audit.
Figures are saved to `reports/figures/numerical_*.png`.

**Categorical** (`notebooks/02_eda_categorical.ipynb`): counts and proportions for
`Industry_Sector` and `Financial_Risk_Label`, mean ratios and at-risk rate by sector,
static bar charts, one interactive Plotly chart, and a chi-square test.

Preliminary insights:
- Finance has the highest at-risk rate (19.2%) vs. 16.1% overall; Retail (14.0%) and
  Technology (14.5%) are lowest.
- The sector differences are **not statistically significant** (chi-square p = 0.18).
- Ratio differences between sectors are small and inconsistent.

## Modeling

Shared code lives in `src/risk_data/modeling.py` (stratified split, preprocessing fitted on
the training set only, cross-validation, threshold selection, metrics), so every modeling
notebook uses the same split and pipelines. Because only ~16% of rows are at risk, results are
reported as precision, recall, F1, ROC-AUC and PR-AUC, not accuracy alone.

**Evaluation protocol.** The data is split 60/20/20 into train, validation and test
(`make_train_val_test_split`, seed 42). Models are fitted and cross-validated on train;
models, feature sets and the classification threshold are compared and chosen on validation;
the test set is scored **once**, for the final model only. This replaces the second-submission
setup, where several notebooks scored on the test set. Details and the per-notebook status:
[`docs/MODELING_NOTES.md`](docs/MODELING_NOTES.md).

**Main finding.** `Financial_Risk_Label` is reproduced almost exactly by a rule on
`Debt_Equity_Ratio` and `Cash_Flow`, so near-perfect scores with all features are not
predictive performance. Notebook 06 and `docs/MODELING_NOTES.md` document the rule, its proxy
columns, and what is left once they are removed.

| Notebook | What it does |
|----------|--------------|
| `04_modeling.ipynb` | Baseline and core classifiers, cross-validation, validation metrics and ROC/PR curves, threshold chosen on validation data |
| `05_feature_importance.ipynb` | Which features drive the gradient boosting model |
| `06_leakage_and_sensitivity.ipynb` | Checks whether the label is reproduced by a simple rule (leakage) and how results change with the setup (sensitivity) |
| `07_tuning.ipynb` | Cross-validated hyperparameter search |

Findings and briefs are in [`docs/MODELING_NOTES.md`](docs/MODELING_NOTES.md). The headline results
are in the executive summary (`reports/executive_summary.md`).

## Team & GitHub Workflow

| Person   | Branch                    | Task                                                         | PR |
|----------|---------------------------|--------------------------------------------------------------|----|
| Pablo    | setup/scaffolding         | Repo structure, conda env, .gitignore, module stubs, README  | #1, #2 |
| Pablo    | feature/data-collection   | `collect.py` — automated download via kagglehub              | #5 |
| Lilly    | feature/data-cleaning     | `clean.py` — dedup, missing values, dtype conversion         | #3 |
| Helen    | feature/eda-numerical     | Summary stats, distributions, correlations, outliers         | #7 |
| Jorlfran | feature/eda-categorical   | Categorical breakdowns, summary tables, visualizations       | #6 |

Every task was developed on its own branch and merged into `main` through a pull request.

### Second submission: task assignments

Full details, review rotation and timeline: [`docs/TEAM_WORKFLOW.md`](docs/TEAM_WORKFLOW.md).

| Person   | Branch                           | Task |
|----------|----------------------------------|------|
| Pablo    | `feature/modeling`               | Modeling module, tests and `04_modeling.ipynb` |
| Lilly    | `feature/cleaning-notebook`      | `00_data_cleaning.ipynb` with documented missing-value handling |
| Lilly    | `feature/model-tuning`           | `07_tuning.ipynb` |
| Jorlfran | `feature/categorical-eda-update` | Update categorical EDA to use `risk_data` |
| Jorlfran | `feature/leakage-sensitivity`    | `06_leakage_and_sensitivity.ipynb` |
| Jorlfran | `docs/final-repo-check`          | Fresh-clone reproducibility run, README fixes |
| Helen    | `docs/numerical-eda-cleanup`     | Tidy numerical EDA, modeling implications |
| Helen    | `feature/feature-importance`     | `05_feature_importance.ipynb` |
| Helen    | `docs/executive-summary`         | Executive summary (max 600 words) |

### Working with AI agents

Read [`AGENTS.md`](AGENTS.md) first. Run `/load-working` (Claude Code) or `$load-working` (Codex) to
sync with `main` and start your assigned task, and `/cap3764-handoff` or `$cap3764-handoff` when you are
done to verify, push, and prepare the PR.

## Submission Checklist

- [x] Team repo, per-task branches, pull requests with reviews
- [x] Conda environment (`environment-cap3764-final-project.yml`, pinned versions)
- [x] Installable `risk_data` package with pytest tests
- [x] Data collection module and cleaning notebook with documented missing-value strategy
- [x] Numerical and categorical EDA with tables and visualizations
- [x] Modeling, feature importance, leakage/sensitivity and tuning notebooks
- [x] Fresh-clone reproducibility check (env, collect, clean, tests, every notebook)
- [ ] Executive summary (`reports/executive_summary.md`, max 600 words)
- [ ] Slide deck
- [ ] 10-minute YouTube video: link — _TBD_
- [ ] Peer-review forms (each member)
