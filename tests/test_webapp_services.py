from pathlib import Path
from zipfile import ZipFile

import pytest

from paper_format_normalizer.rules import RULE_FILES
from webapp.services.jobs import create_job_paths
from webapp.services.rulepacks import extract_and_validate_rulepack
from webapp.services.uploads import save_uploaded_bytes


def test_create_job_paths_creates_expected_directories(tmp_path: Path) -> None:
    paths = create_job_paths(tmp_path)

    assert paths.root.exists()
    assert paths.uploads.exists()
    assert paths.outputs.exists()
    assert paths.rules.exists()


def test_save_uploaded_bytes_persists_payload(tmp_path: Path) -> None:
    destination = tmp_path / "uploads" / "paper.docx"

    saved_path = save_uploaded_bytes(destination, b"document-bytes")

    assert saved_path == destination
    assert destination.read_bytes() == b"document-bytes"


def test_extract_and_validate_rulepack_rejects_missing_csv(tmp_path: Path) -> None:
    zip_path = tmp_path / "rules.zip"
    with ZipFile(zip_path, "w") as handle:
        handle.writestr(
            "document_rules.csv",
            "rule_id,priority,property_name,value,scope\n",
        )

    with pytest.raises(ValueError, match="Missing rule files"):
        extract_and_validate_rulepack(zip_path, tmp_path / "rules")


def test_extract_and_validate_rulepack_extracts_valid_rulepack(tmp_path: Path) -> None:
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "sample_rules"
    zip_path = tmp_path / "rules.zip"
    with ZipFile(zip_path, "w") as handle:
        for name in RULE_FILES:
            handle.write(fixtures_dir / name, arcname=name)

    extracted_dir = extract_and_validate_rulepack(zip_path, tmp_path / "rules")

    assert extracted_dir == tmp_path / "rules"
    for name in RULE_FILES:
        assert (extracted_dir / name).is_file()
