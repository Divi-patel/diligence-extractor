from __future__ import annotations

import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from triage import TriageResult

TOOL_BY_CLASS = {
    "financial_statement": "docling",
    "operational_report": "docling",
    "regulatory_form": "docling",
    "contract": "markitdown",
    "unknown": "markitdown",
}


@dataclass
class ConvertResult:
    tool: str
    output_path: str | None
    duration_sec: float
    exit_code: int
    stderr_excerpt: str
    skipped_reason: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _pick_tool(triage: TriageResult) -> str:
    if triage.scanned:
        return "needs_ocr"
    if triage.encrypted:
        return "needs_decrypt"
    return TOOL_BY_CLASS.get(triage.doc_class, "markitdown")


def _run_markitdown(pdf_path: Path, out_md: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "markitdown", str(pdf_path), "-o", str(out_md)],
        capture_output=True, text=True,
    )
    return proc.returncode, proc.stderr[-500:] if proc.stderr else ""


def _run_docling(pdf_path: Path, out_md: Path) -> tuple[int, str]:
    out_dir = out_md.parent
    proc = subprocess.run(
        [sys.executable, "-m", "docling.cli.main", str(pdf_path), "--to", "md", "--output", str(out_dir)],
        capture_output=True, text=True,
    )
    produced = out_dir / (pdf_path.stem + ".md")
    if produced.exists() and produced != out_md:
        produced.rename(out_md)
    return proc.returncode, proc.stderr[-500:] if proc.stderr else ""


def convert(pdf_path: Path, triage: TriageResult, out_dir: Path, stem: str) -> ConvertResult:
    pdf_path = Path(pdf_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tool = _pick_tool(triage)
    out_md = out_dir / f"{stem}.md"

    if tool in {"needs_ocr", "needs_decrypt"}:
        return ConvertResult(
            tool=tool, output_path=None, duration_sec=0.0,
            exit_code=0, stderr_excerpt="",
            skipped_reason=f"triage → {tool} (no converter wired up in this pipeline)",
        )

    start = time.time()
    if tool == "docling":
        code, stderr = _run_docling(pdf_path, out_md)
    else:
        code, stderr = _run_markitdown(pdf_path, out_md)
    duration = time.time() - start

    return ConvertResult(
        tool=tool,
        output_path=str(out_md.relative_to(out_dir.parent)) if out_md.exists() else None,
        duration_sec=round(duration, 2),
        exit_code=code,
        stderr_excerpt=stderr.strip(),
    )


if __name__ == "__main__":
    import json
    import sys

    from triage import classify

    pdf = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("./out")
    t = classify(pdf)
    c = convert(pdf, t, out, pdf.stem)
    print(json.dumps({"triage": t.to_dict(), "convert": c.to_dict()}, indent=2))
