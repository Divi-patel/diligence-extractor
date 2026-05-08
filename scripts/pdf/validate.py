from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from triage import TriageResult

MIN_SIZE_BYTES = 10_000
MIN_UNIQUE_TOKENS = 100
LINE_LENGTH_WARN = 500
LINE_LENGTH_FAIL = 5_000
REPEAT_RATIO_CEILING = 0.30


@dataclass
class ValidateResult:
    passed: bool
    confidence: float
    checks: dict
    failed_checks: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _top_repeat_ratio(lines: list[str]) -> float:
    non_blank = [line for line in lines if line.strip()]
    if not non_blank:
        return 0.0
    counts = Counter(non_blank)
    most_common_count = counts.most_common(1)[0][1]
    return most_common_count / len(non_blank)


def validate(md_path: Path | None, triage: TriageResult) -> ValidateResult:
    if md_path is None or not Path(md_path).exists():
        return ValidateResult(
            passed=False, confidence=0.0,
            checks={"exists": False},
            failed_checks=["output file missing"],
        )

    md_path = Path(md_path)
    text = md_path.read_text(errors="replace")
    lines = text.splitlines()
    tokens = set(text.split())

    size = md_path.stat().st_size
    pages = max(triage.page_count, 1)

    content_lines = [line for line in lines if "data:image" not in line]
    b64_image_count = len(lines) - len(content_lines)
    max_content_line = max((len(line) for line in content_lines), default=0)

    checks = {
        "size_bytes": size,
        "size_per_page": round(size / pages, 1),
        "unique_tokens": len(tokens),
        "line_count": len(lines),
        "content_line_count": len(content_lines),
        "embedded_images": b64_image_count,
        "max_line_length": max_content_line,
        "heading_count": sum(1 for line in lines if line.startswith("#")),
        "top_repeat_ratio": round(_top_repeat_ratio(content_lines), 3),
    }

    failed: list[str] = []
    warnings: list[str] = []

    if size < MIN_SIZE_BYTES and triage.page_count > 2:
        failed.append(f"size {size}B < {MIN_SIZE_BYTES}B for {pages}-page doc")

    if len(tokens) < MIN_UNIQUE_TOKENS:
        failed.append(f"unique tokens {len(tokens)} < {MIN_UNIQUE_TOKENS} — watermark-only output suspected")

    if max_content_line > LINE_LENGTH_FAIL:
        failed.append(f"line length {max_content_line} > {LINE_LENGTH_FAIL} — multi-col flatten almost certain")
    elif max_content_line > LINE_LENGTH_WARN:
        warnings.append(f"line length {max_content_line} > {LINE_LENGTH_WARN} — could be long paragraph (docling) or multi-col flatten; manual review")

    if checks["top_repeat_ratio"] > REPEAT_RATIO_CEILING:
        failed.append(f"top-line repeat ratio {checks['top_repeat_ratio']} > {REPEAT_RATIO_CEILING} — running header/watermark leak")

    confidence = max(0.0, 1.0 - 0.25 * len(failed) - 0.1 * len(warnings))

    return ValidateResult(
        passed=not failed,
        confidence=round(confidence, 2),
        checks=checks,
        failed_checks=failed,
        warnings=warnings,
    )


if __name__ == "__main__":
    import json
    import sys

    from triage import classify

    pdf = Path(sys.argv[1])
    md = Path(sys.argv[2])
    triage_result = classify(pdf)
    result = validate(md, triage_result)
    print(json.dumps(result.to_dict(), indent=2))
