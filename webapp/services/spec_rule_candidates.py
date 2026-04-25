from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from paper_format_normalizer.conversion import prepare_phase1_input
from paper_format_normalizer.parse import ParsedBodyParagraph, parse_docx
from webapp.services.candidate_auto_suggestions import (
    apply_candidate_auto_suggestions_to_candidate,
)


_DOMAIN_ORDER = (
    "document_rules",
    "paragraph_rules",
    "numbering_rules",
    "table_rules",
    "special_object_rules",
    "report_schema",
)

_MATCH_DOMAIN_ORDER = (
    "document_rules",
    "numbering_rules",
    "table_rules",
    "special_object_rules",
    "report_schema",
    "paragraph_rules",
)

_DOMAIN_LABELS = {
    "document_rules": "文档级规则",
    "paragraph_rules": "段落级规则",
    "numbering_rules": "编号规则",
    "table_rules": "表格规则",
    "special_object_rules": "特殊对象规则",
    "report_schema": "报告字段",
}

_DOMAIN_OBJECTS = {
    "document_rules": "document",
    "paragraph_rules": "paragraph",
    "numbering_rules": "numbering",
    "table_rules": "table",
    "special_object_rules": "special_object",
    "report_schema": "report_schema",
}

_DOMAIN_KEYWORDS = {
    "document_rules": ("页面设置", "页边距", "上边距", "下边距", "左边距", "右边距", "页码"),
    "paragraph_rules": ("正文", "标题", "摘要", "关键词"),
    "numbering_rules": ("一级标题", "二级标题", "三级标题", "编号"),
    "table_rules": ("表格", "表头", "单元格"),
    "special_object_rules": ("页眉", "页脚"),
    "report_schema": ("修改报告", "报告字段", "输出字段"),
}


@dataclass(frozen=True)
class RuleCandidateResult:
    summary_path: Path
    data: dict[str, object]


def extract_rule_candidates(
    document_path: Path,
    output_dir: Path,
) -> RuleCandidateResult:
    if document_path.suffix.lower() != ".docx":
        raise ValueError("仅支持 .docx 学校规范文档")

    working_input = prepare_phase1_input(document_path)
    parsed = parse_docx(working_input)
    paragraphs = [
        paragraph
        for paragraph in parsed.paragraphs
        if isinstance(paragraph, ParsedBodyParagraph) and paragraph.text.strip()
    ]

    data: dict[str, object] = {
        "input_name": document_path.name,
        "working_input_name": working_input.name,
        "paragraph_count": len(paragraphs),
        "candidate_count": 0,
        "metadata": {
            "supported_input": ".docx",
            "summary_file": "rule_candidate_summary.json",
            "domain_order": list(_DOMAIN_ORDER),
            "domain_labels": _DOMAIN_LABELS,
        },
        "domain_summary": [],
        "document_rules": [],
        "paragraph_rules": [],
        "numbering_rules": [],
        "table_rules": [],
        "special_object_rules": [],
        "report_schema": [],
    }

    candidate_id = 1
    for paragraph_index, paragraph in enumerate(paragraphs, start=1):
        matches = _match_candidate_domains(paragraph.text)
        if not matches:
            continue
        for domain, keywords in matches:
            candidate = _build_candidate(
                candidate_id=candidate_id,
                target_domain=domain,
                source_text=paragraph.text,
                source_paragraph_index=paragraph_index,
                source_style_name=paragraph.style_name,
                matched_keywords=keywords,
            )
            apply_candidate_auto_suggestions_to_candidate(candidate)
            data[domain].append(candidate)
            candidate_id += 1

    data["candidate_count"] = sum(len(data[domain]) for domain in _DOMAIN_ORDER)
    data["domain_summary"] = [
        _build_domain_summary(domain, data[domain]) for domain in _DOMAIN_ORDER
    ]

    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "rule_candidate_summary.json"
    summary_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8-sig",
    )
    return RuleCandidateResult(summary_path=summary_path, data=data)


def _match_candidate_domains(text: str) -> list[tuple[str, list[str]]]:
    matches: list[tuple[str, list[str]]] = []
    for domain in _MATCH_DOMAIN_ORDER:
        keywords = [keyword for keyword in _DOMAIN_KEYWORDS[domain] if keyword in text]
        if keywords:
            matches.append((domain, keywords))
    return matches


def _build_candidate(
    *,
    candidate_id: int,
    target_domain: str,
    source_text: str,
    source_paragraph_index: int,
    source_style_name: str | None,
    matched_keywords: list[str],
) -> dict[str, object]:
    return {
        "candidate_id": f"CAND-{candidate_id:03d}",
        "target_domain": target_domain,
        "target_domain_label": _DOMAIN_LABELS[target_domain],
        "target_object": _DOMAIN_OBJECTS[target_domain],
        "selected": False,
        "candidate_property": "",
        "candidate_value": "",
        "suggested_property": "",
        "suggested_value": "",
        "suggestion_source": "",
        "suggestion_confidence_label": "",
        "source_text": source_text,
        "source_paragraph_index": source_paragraph_index,
        "source_style_name": source_style_name or "",
        "matched_keywords": matched_keywords,
        "confidence_label": "候选待确认",
        "notes": "当前仅做候选提取，不直接生成正式规则；只有被勾选且属性与值完整的候选，才会写入草案规则包。",
    }


def _build_domain_summary(
    domain: str,
    candidates: list[dict[str, object]],
) -> dict[str, object]:
    keyword_pool: list[str] = []
    for candidate in candidates:
        for keyword in candidate["matched_keywords"]:
            if keyword not in keyword_pool:
                keyword_pool.append(keyword)

    return {
        "domain": domain,
        "label": _DOMAIN_LABELS[domain],
        "count": len(candidates),
        "target_object": _DOMAIN_OBJECTS[domain],
        "matched_keywords": keyword_pool,
        "sample_candidate_ids": [
            candidate["candidate_id"] for candidate in candidates[:3]
        ],
    }
