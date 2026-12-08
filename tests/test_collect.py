"""Tests for risk_data.collect (no network: the Kaggle download is replaced by a local folder)."""

import hashlib

import pytest

from risk_data import collect


@pytest.fixture
def fake_download(tmp_path, monkeypatch):
    """Pretend kagglehub downloaded one CSV and record the handle that was requested."""
    cache = tmp_path / "cache"
    cache.mkdir()
    content = b"Company_ID,Date\nC1,2020-03-31\n"
    (cache / collect.RAW_CSV_NAME).write_bytes(content)
    requested = []

    def download(handle):
        requested.append(handle)
        return str(cache)

    monkeypatch.setattr(collect.kagglehub, "dataset_download", download)
    return {"sha256": hashlib.sha256(content).hexdigest(), "requested": requested}


def test_dataset_handle_pins_an_explicit_version():
    assert collect.DATASET_HANDLE == f"{collect.DATASET_SLUG}/versions/{collect.DATASET_VERSION}"
    assert isinstance(collect.DATASET_VERSION, int)


def test_file_sha256_matches_hashlib(tmp_path):
    path = tmp_path / "a.csv"
    path.write_bytes(b"abc")

    assert collect.file_sha256(path) == hashlib.sha256(b"abc").hexdigest()


def test_collect_downloads_the_pinned_version_and_verifies_it(tmp_path, fake_download):
    target = collect.collect(tmp_path / "raw", expected_sha256=fake_download["sha256"])

    assert fake_download["requested"] == [collect.DATASET_HANDLE]
    assert (target / collect.RAW_CSV_NAME).exists()
    assert target.name == collect.DATASET_SLUG.split("/")[-1]


def test_collect_fails_when_the_file_differs_from_the_pinned_checksum(tmp_path, fake_download):
    with pytest.raises(ValueError, match="checksum"):
        collect.collect(tmp_path / "raw", expected_sha256="0" * 64)


def test_collect_fails_when_no_csv_was_downloaded(tmp_path, monkeypatch):
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(collect.kagglehub, "dataset_download", lambda handle: str(empty))

    with pytest.raises(FileNotFoundError):
        collect.collect(tmp_path / "raw")


def test_pinned_checksum_matches_local_raw_file_when_present():
    path = collect.RAW_DATA_DIR / collect.DATASET_SLUG.split("/")[-1] / collect.RAW_CSV_NAME
    if not path.exists():
        pytest.skip("raw data not downloaded on this machine")

    assert collect.file_sha256(path) == collect.RAW_CSV_SHA256
