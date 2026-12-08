"""Write a sample CSV for the Streamlit batch tab.

Takes a random sample of rows from data/processed/cleaned_data.csv and keeps only the 14 model
input columns from docs/DEPLOYMENT_CONTRACT.md (no identifiers, no label, no leakage columns).

Run from the repo root:
    python scripts/make_sample_batch.py                 # 50 rows -> data/processed/sample_batch.csv
    python scripts/make_sample_batch.py --rows 20 --with-id
"""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEANED_PATH = ROOT / "data" / "processed" / "cleaned_data.csv"
OUTPUT_PATH = ROOT / "data" / "processed" / "sample_batch.csv"

# Must match app/api_client.py (a test checks this) and the contract.
FEATURE_COLUMNS = [
    "Industry_Sector",
    "Total_Assets", "Current_Assets", "Current_Liabilities",
    "Net_Income", "Revenue", "Operating_Income",
    "Return_on_Assets", "Working_Capital_Ratio",
    "Stock_Price_Close", "Volatility_Index",
    "GDP_Growth_Rate", "Interest_Rate", "Inflation_Rate",
]


def make_sample_batch(df, n_rows=50, seed=42, with_id=False):
    """Return a random sample of df with only the model input columns."""
    needed = FEATURE_COLUMNS + (["Company_ID"] if with_id else [])
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in the cleaned data: {', '.join(missing)}")
    sample = df.sample(n=min(n_rows, len(df)), random_state=seed)
    return sample[needed].reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rows", type=int, default=50, help="number of companies to sample (default 50)")
    parser.add_argument("--with-id", action="store_true", help="also keep Company_ID (the API passes it through)")
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()

    if not CLEANED_PATH.exists():
        raise SystemExit(f"{CLEANED_PATH} not found. Run `python src/risk_data/collect.py` then `python src/risk_data/clean.py`.")

    sample = make_sample_batch(pd.read_csv(CLEANED_PATH), args.rows, with_id=args.with_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(args.output, index=False)
    print(f"Wrote {len(sample)} rows x {sample.shape[1]} columns to {args.output}")


if __name__ == "__main__":
    main()
