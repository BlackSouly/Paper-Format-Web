from __future__ import annotations

from dataclasses import dataclass


SUGGESTION_CONFIDENCE_LABEL = "确定性建议"
SUGGESTION_SOURCE_LABEL = "explicit_terminology_mapping"


@dataclass(frozen=True)
class CandidateSuggestion:
    suggested_property: str
    suggested_value: str
    suggestion_source: str
    suggestion_confidence_label: str = SUGGESTION_CONFIDENCE_LABEL


_SUGGESTION_RULES: tuple[dict[str, object], ...] = (
    {"suggested_property": "font_name", "suggested_value": "SimSun", "phrases": ("宋体",)},
    {"suggested_property": "font_name", "suggested_value": "SimHei", "phrases": ("黑体",)},
    {"suggested_property": "font_name", "suggested_value": "KaiTi", "phrases": ("楷体",)},
    {"suggested_property": "font_name", "suggested_value": "FangSong", "phrases": ("仿宋",)},
    {
        "suggested_property": "font_name",
        "suggested_value": "Times New Roman",
        "phrases": ("Times New Roman",),
    },
    {"suggested_property": "font_size", "suggested_value": "12pt", "phrases": ("小四",)},
    {"suggested_property": "font_size", "suggested_value": "16pt", "phrases": ("三号",)},
    {"suggested_property": "font_size", "suggested_value": "14pt", "phrases": ("四号",)},
    {"suggested_property": "font_size", "suggested_value": "10.5pt", "phrases": ("五号",)},
    {"suggested_property": "alignment", "suggested_value": "center", "phrases": ("居中",)},
    {"suggested_property": "alignment", "suggested_value": "left", "phrases": ("左对齐",)},
    {"suggested_property": "alignment", "suggested_value": "right", "phrases": ("右对齐",)},
    {"suggested_property": "alignment", "suggested_value": "justify", "phrases": ("两端对齐",)},
    {"suggested_property": "bold", "suggested_value": "true", "phrases": ("加粗",)},
    {
        "suggested_property": "first_line_indent",
        "suggested_value": "0.74cm",
        "phrases": ("首行缩进2字符", "首行缩进2字"),
    },
    {
        "suggested_property": "line_spacing",
        "suggested_value": "18pt",
        "phrases": ("1.5倍行距",),
    },
    {
        "suggested_property": "page_margin_top",
        "suggested_value": "2.54cm",
        "phrases": ("上边距2.54cm",),
    },
    {
        "suggested_property": "page_margin_bottom",
        "suggested_value": "2.54cm",
        "phrases": ("下边距2.54cm",),
    },
    {
        "suggested_property": "page_margin_left",
        "suggested_value": "3.18cm",
        "phrases": ("左边距3.18cm",),
    },
    {
        "suggested_property": "page_margin_right",
        "suggested_value": "3.18cm",
        "phrases": ("右边距3.18cm",),
    },
)


def apply_candidate_auto_suggestions(
    candidates: list[dict[str, object]],
) -> list[dict[str, object]]:
    for candidate in candidates:
        apply_candidate_auto_suggestions_to_candidate(candidate)
    return candidates


def apply_candidate_auto_suggestions_to_candidate(
    candidate: dict[str, object],
) -> dict[str, object]:
    suggestion = suggest_candidate(candidate)
    candidate["suggested_property"] = ""
    candidate["suggested_value"] = ""
    candidate["suggestion_source"] = ""
    candidate["suggestion_confidence_label"] = ""

    if suggestion is None:
        return candidate

    candidate["suggested_property"] = suggestion.suggested_property
    candidate["suggested_value"] = suggestion.suggested_value
    candidate["suggestion_source"] = suggestion.suggestion_source
    candidate["suggestion_confidence_label"] = suggestion.suggestion_confidence_label

    if _is_blank(candidate.get("candidate_property")):
        candidate["candidate_property"] = suggestion.suggested_property
    if _is_blank(candidate.get("candidate_value")):
        candidate["candidate_value"] = suggestion.suggested_value
    return candidate


def suggest_candidate(candidate: dict[str, object]) -> CandidateSuggestion | None:
    source_text = str(candidate.get("source_text") or "")
    match = _find_best_match(source_text)
    if match is None:
        return None

    rule, phrase = match
    return CandidateSuggestion(
        suggested_property=str(rule["suggested_property"]),
        suggested_value=str(rule["suggested_value"]),
        suggestion_source=f"{SUGGESTION_SOURCE_LABEL}:{phrase}",
    )


def _find_best_match(source_text: str) -> tuple[dict[str, object], str] | None:
    best_match: tuple[int, int, int, dict[str, object], str] | None = None
    for rule_index, rule in enumerate(_SUGGESTION_RULES):
        for phrase in rule["phrases"]:
            phrase_text = str(phrase)
            phrase_index = source_text.find(phrase_text)
            if phrase_index == -1:
                continue
            candidate_match = (phrase_index, -len(phrase_text), rule_index, rule, phrase_text)
            if best_match is None or candidate_match < best_match:
                best_match = candidate_match
    if best_match is None:
        return None
    _, _, _, rule, phrase = best_match
    return rule, phrase


def _is_blank(value: object) -> bool:
    return value is None or str(value).strip() == ""
