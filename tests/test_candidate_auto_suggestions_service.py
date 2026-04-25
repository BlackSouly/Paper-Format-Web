from webapp.services.candidate_auto_suggestions import (
    apply_candidate_auto_suggestions_to_candidate,
    suggest_candidate,
)


def test_suggest_candidate_covers_supported_terminology() -> None:
    cases = [
        ("宋体正文", ("font_name", "SimSun", "explicit_terminology_mapping:宋体")),
        ("小四正文", ("font_size", "12pt", "explicit_terminology_mapping:小四")),
        ("标题居中", ("alignment", "center", "explicit_terminology_mapping:居中")),
        ("文字加粗", ("bold", "true", "explicit_terminology_mapping:加粗")),
        (
            "首行缩进2字符",
            ("first_line_indent", "0.74cm", "explicit_terminology_mapping:首行缩进2字符"),
        ),
        ("1.5倍行距", ("line_spacing", "18pt", "explicit_terminology_mapping:1.5倍行距")),
        ("上边距2.54cm", ("page_margin_top", "2.54cm", "explicit_terminology_mapping:上边距2.54cm")),
    ]

    for source_text, expected in cases:
        suggestion = suggest_candidate({"source_text": source_text})
        assert suggestion is not None
        assert (
            suggestion.suggested_property,
            suggestion.suggested_value,
            suggestion.suggestion_source,
        ) == expected
        assert suggestion.suggestion_confidence_label == "确定性建议"


def test_suggest_candidate_returns_none_for_non_matching_text() -> None:
    assert suggest_candidate({"source_text": "这是一个没有明确格式术语的句子"}) is None


def test_apply_candidate_auto_suggestions_prefills_missing_fields_only() -> None:
    candidate = {
        "source_text": "宋体小四，首行缩进2字符，1.5倍行距",
        "candidate_property": "",
        "candidate_value": "",
    }

    updated = apply_candidate_auto_suggestions_to_candidate(candidate)

    assert updated["suggested_property"] == "font_name"
    assert updated["suggested_value"] == "SimSun"
    assert updated["suggestion_source"] == "explicit_terminology_mapping:宋体"
    assert updated["suggestion_confidence_label"] == "确定性建议"
    assert updated["candidate_property"] == "font_name"
    assert updated["candidate_value"] == "SimSun"


def test_apply_candidate_auto_suggestions_preserves_existing_values() -> None:
    candidate = {
        "source_text": "宋体小四，首行缩进2字符，1.5倍行距",
        "candidate_property": "font_size",
        "candidate_value": "11pt",
    }

    updated = apply_candidate_auto_suggestions_to_candidate(candidate)

    assert updated["suggested_property"] == "font_name"
    assert updated["suggested_value"] == "SimSun"
    assert updated["candidate_property"] == "font_size"
    assert updated["candidate_value"] == "11pt"
