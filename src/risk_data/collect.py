"""Download the Corporate Financial Risk Assessment dataset from Kaggle.

Owner: Pablo (feature/data-collection)

The dataset is pinned to one Kaggle version and checked against a SHA-256 checksum, so every
machine works from exactly the same bytes (see docs/DATA.md). If Kaggle publishes a new
version, nothing changes here until DATASET_VERSION and RAW_CSV_SHA256 are updated on purpose.
"""

import hashlib
import shutil
from pathlib import Path

import kagglehub

RAW_DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
DATASET_SLUG = "zoya77/corporate-financial-risk-assessment-dataset"
DATASET_VERSION = 1
DATASET_HANDLE = f"{DATASET_SLUG}/versions/{DATASET_VERSION}"
RAW_CSV_NAME = "Corporate_Financial_Risk_Assessment_Data.csv"
RAW_CSV_SHA256 = "50eb99e2ccd3dbcd40ba8d26188c5b5d01941ae5c9c8ca4eb41cc9edaf39af6d"
HASH_CHUNK_BYTES = 1024 * 1024


def file_sha256(path: Path) -> str:
    """Return the SHA-256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(HASH_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksum(path: Path, expected_sha256: str = RAW_CSV_SHA256) -> None:
    """Raise ValueError if the file is not byte-for-byte the pinned dataset."""
    actual = file_sha256(path)
    if actual != expected_sha256:
        raise ValueError(
            f"{path} does not match the pinned checksum (expected {expected_sha256}, "
            f"got {actual}). The file was modified or is a different dataset version; "
            "see docs/DATA.md before updating the pin."
        )


def collect(dest_dir: Path = RAW_DATA_DIR, expected_sha256: str = RAW_CSV_SHA256) -> Path:
    """Download the pinned dataset version into dest_dir, verify it, and return its folder.

    The files land in ``dest_dir/<dataset-name>/``, which is where
    ``risk_data.clean.clean`` looks for the CSV (it searches recursively).
    """
    cache_path = Path(kagglehub.dataset_download(DATASET_HANDLE))

    target = Path(dest_dir) / DATASET_SLUG.split("/")[-1]
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(cache_path, target, dirs_exist_ok=True)

    csv_path = target / RAW_CSV_NAME
    if not csv_path.exists():
        raise FileNotFoundError(f"Download finished but {RAW_CSV_NAME} was not found in {target}")
    verify_checksum(csv_path, expected_sha256)

    print(f"Dataset version {DATASET_VERSION} saved to {target} (checksum verified)")
    return target


if __name__ == "__main__":
    collect()
