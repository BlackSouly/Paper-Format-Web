import csv
from dataclasses import dataclass
from pathlib import Path

from paper_format_normalizer.normalize import benchmark_normalize_document
from paper_format_normalizer.conversion import prepare_phase1_input
from paper_format_normalizer.normalize import normalize_document
from paper_format_normalizer.rules import load_rule_set


@dataclass(frozen=True)
class WebNormalizationResult:
    normalized_docx: Path
    report_csv: Path
    annotated_docx: Path
    benchmark_csv: Path | None


def run_web_normalization(
    *,
    document_path: Path,
    rules_dir: Path,
    output_dir: Path,
    with_benchmark: bool,
) -> WebNormalizationResult:
    working_input = prepare_phase1_input(document_path)
    rule_set = load_rule_set(rules_dir)
    normalized_docx, report_csv, annotated_docx = normalize_document(
        working_input,
        rule_set,
        output_dir,
    )
    benchmark_csv: Path | None = None
    if with_benchmark:
        benchmark_result = benchmark_normalize_document(
            working_input,
            rule_set,
            output_dir,
        )
        benchmark_csv = output_dir / "benchmark_summary.csv"
        _write_benchmark_summary(benchmark_csv, benchmark_result.timings)

    return WebNormalizationResult(
        normalized_docx=normalized_docx,
        report_csv=report_csv,
        annotated_docx=annotated_docx,
        benchmark_csv=benchmark_csv,
    )


def _write_benchmark_summary(path: Path, timings: dict[str, float]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "value"])
        writer.writeheader()
        for metric, value in timings.items():
            writer.writerow({"metric": metric, "value": f"{value:.6f}"})
