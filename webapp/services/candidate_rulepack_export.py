from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile


RULE_FILES = (
    "document_rules.csv",
    "paragraph_rules.csv",
    "numbering_rules.csv",
    "table_rules.csv",
    "special_object_rules.csv",
    "report_schema.csv",
)


@dataclass(frozen=True)
class DraftRulepackExportResult:
    zip_path: Path
    selected_count: int
    exported_count: int
    skipped_count: int


def export_selected_candidates_rulepack(
    *,
    summary: dict[str, object],
    selected_candidate_ids: set[str],
    rules_dir: Path,
    output_dir: Path,
) -> DraftRulepackExportResult:
    if not selected_candidate_ids:
        raise ValueError("至少选择一条候选规则后才能生成草案规则包。")

    rules_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    domain_candidates = _selected_candidates_by_domain(summary, selected_candidate_ids)
    document_rows, document_skipped = _document_rule_rows(
        domain_candidates["document_rules"]
    )
    paragraph_rows, paragraph_skipped = _paragraph_rule_rows(
        domain_candidates["paragraph_rules"]
    )

    _write_csv(
        rules_dir / "document_rules.csv",
        ["rule_id", "priority", "property_name", "value", "scope"],
        document_rows,
    )
    _write_csv(
        rules_dir / "paragraph_rules.csv",
        [
            "rule_id",
            "priority",
            "match_type",
            "match_value",
            "target_property",
            "target_value",
        ],
        paragraph_rows,
    )
    _write_csv(
        rules_dir / "numbering_rules.csv",
        [
            "rule_id",
            "priority",
            "match_type",
            "match_value",
            "target_property",
            "target_value",
        ],
        [],
    )
    _write_csv(
        rules_dir / "table_rules.csv",
        [
            "rule_id",
            "priority",
            "match_type",
            "match_value",
            "target_property",
            "target_value",
        ],
        [],
    )
    _write_csv(
        rules_dir / "special_object_rules.csv",
        [
            "rule_id",
            "priority",
            "object_type",
            "match_type",
            "match_value",
            "target_object_type",
        ],
        [],
    )
    _write_csv(
        rules_dir / "report_schema.csv",
        ["column_name", "order", "description"],
        [],
    )

    zip_path = output_dir / "draft_rulepack.zip"
    if zip_path.exists():
        zip_path.unlink()
    with ZipFile(zip_path, "w") as archive:
        for name in RULE_FILES:
            archive.write(rules_dir / name, arcname=name)

    return DraftRulepackExportResult(
        zip_path=zip_path,
        selected_count=len(selected_candidate_ids),
        exported_count=len(document_rows) + len(paragraph_rows),
        skipped_count=document_skipped + paragraph_skipped,
    )


def _selected_candidates_by_domain(
    summary: dict[str, object],
    selected_candidate_ids: set[str],
) -> dict[str, list[dict[str, object]]]:
    return {
        domain: [
            candidate
            for candidate in summary.get(domain, [])
            if candidate.get("candidate_id") in selected_candidate_ids
        ]
        for domain in RULE_FILES_TO_DOMAINS
    }


def _document_rule_rows(
    candidates: list[dict[str, object]],
) -> tuple[list[dict[str, object]], int]:
    rows: list[dict[str, object]] = []
    skipped = 0
    for candidate in candidates:
        property_name = _candidate_text(candidate, "candidate_property")
        value = _candidate_text(candidate, "candidate_value")
        if not property_name or not value:
            skipped += 1
            continue
        rows.append(
            {
                "rule_id": candidate["candidate_id"],
                "priority": 100,
                "property_name": property_name,
                "value": value,
                "scope": "document",
            }
        )
    return rows, skipped


def _paragraph_rule_rows(
    candidates: list[dict[str, object]],
) -> tuple[list[dict[str, object]], int]:
    rows: list[dict[str, object]] = []
    skipped = 0
    for candidate in candidates:
        property_name = _candidate_text(candidate, "candidate_property")
        value = _candidate_text(candidate, "candidate_value")
        match_value = _candidate_text(candidate, "source_text")
        if not property_name or not value:
            skipped += 1
            continue
        rows.append(
            {
                "rule_id": candidate["candidate_id"],
                "priority": 100,
                "match_type": "text",
                "match_value": match_value,
                "target_property": property_name,
                "target_value": value,
            }
        )
    return rows, skipped


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _candidate_text(candidate: dict[str, object], field_name: str) -> str:
    value = candidate.get(field_name)
    if value is None:
        return ""
    return str(value).strip()


RULE_FILES_TO_DOMAINS = {
    "document_rules": "document_rules.csv",
    "paragraph_rules": "paragraph_rules.csv",
    "numbering_rules": "numbering_rules.csv",
    "table_rules": "table_rules.csv",
    "special_object_rules": "special_object_rules.csv",
    "report_schema": "report_schema.csv",
}
