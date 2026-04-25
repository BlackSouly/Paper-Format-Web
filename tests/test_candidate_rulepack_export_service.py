from __future__ import annotations

import csv
import io
from pathlib import Path
from zipfile import ZipFile

from webapp.services.candidate_rulepack_export import (
    RULE_FILES,
    export_selected_candidates_rulepack,
)


def _candidate_summary() -> dict[str, object]:
    return {
        "document_rules": [
            {
                "candidate_id": "CAND-001",
                "target_domain": "document_rules",
                "selected": True,
                "candidate_property": "page_margin_top",
                "candidate_value": "2.54cm",
                "source_text": "Document margin setting",
            },
            {
                "candidate_id": "CAND-004",
                "target_domain": "document_rules",
                "selected": False,
                "candidate_property": "ignored_property",
                "candidate_value": "ignored_value",
                "source_text": "Unselected candidate",
            },
        ],
        "paragraph_rules": [
            {
                "candidate_id": "CAND-002",
                "target_domain": "paragraph_rules",
                "selected": True,
                "candidate_property": "font_name",
                "candidate_value": "SimSun",
                "source_text": "Paragraph font setting",
            },
            {
                "candidate_id": "CAND-003",
                "target_domain": "paragraph_rules",
                "selected": True,
                "candidate_property": "",
                "candidate_value": "",
                "source_text": "Incomplete selected candidate",
            },
        ],
        "numbering_rules": [],
        "table_rules": [],
        "special_object_rules": [],
        "report_schema": [],
    }


def _read_csv_rows(archive: ZipFile, name: str) -> list[dict[str, str]]:
    with archive.open(name) as handle:
        text = io.TextIOWrapper(handle, encoding="utf-8-sig", newline="")
        return list(csv.DictReader(text))


def test_export_selected_candidates_rulepack_exports_edited_complete_rows(
    tmp_path: Path,
) -> None:
    result = export_selected_candidates_rulepack(
        summary=_candidate_summary(),
        selected_candidate_ids={"CAND-001", "CAND-002", "CAND-003"},
        rules_dir=tmp_path / "rules",
        output_dir=tmp_path / "outputs",
    )

    assert result.zip_path.is_file()
    assert result.selected_count == 3
    assert result.exported_count == 2
    assert result.skipped_count == 1

    with ZipFile(result.zip_path) as archive:
        names = set(archive.namelist())
        assert names == set(RULE_FILES)

        document_rows = _read_csv_rows(archive, "document_rules.csv")
        paragraph_rows = _read_csv_rows(archive, "paragraph_rules.csv")

    assert document_rows == [
        {
            "rule_id": "CAND-001",
            "priority": "100",
            "property_name": "page_margin_top",
            "value": "2.54cm",
            "scope": "document",
        }
    ]
    assert paragraph_rows == [
        {
            "rule_id": "CAND-002",
            "priority": "100",
            "match_type": "text",
            "match_value": "Paragraph font setting",
            "target_property": "font_name",
            "target_value": "SimSun",
        }
    ]


def test_export_selected_candidates_rulepack_skips_incomplete_selected_rows(
    tmp_path: Path,
) -> None:
    result = export_selected_candidates_rulepack(
        summary=_candidate_summary(),
        selected_candidate_ids={"CAND-003"},
        rules_dir=tmp_path / "rules",
        output_dir=tmp_path / "outputs",
    )

    assert result.selected_count == 1
    assert result.exported_count == 0
    assert result.skipped_count == 1

    with ZipFile(result.zip_path) as archive:
        document_rows = _read_csv_rows(archive, "document_rules.csv")
        paragraph_rows = _read_csv_rows(archive, "paragraph_rules.csv")

    assert document_rows == []
    assert paragraph_rows == []
