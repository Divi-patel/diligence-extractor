from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

from convert import convert
from triage import classify
from validate import validate


def _safe_stem(name: str, index: int) -> str:
    stem = re.sub(r"[^\w\-. ]", "_", Path(name).stem)
    stem = re.sub(r"\s+", "_", stem).lower()
    return f"{index:02d}_{stem[:60]}"


def process_one(pdf_path: Path, out_dir: Path, index: int) -> dict:
    stem = _safe_stem(pdf_path.name, index)
    triage_result = classify(pdf_path)
    convert_result = convert(pdf_path, triage_result, out_dir, stem)

    validate_result = None
    if convert_result.output_path:
        md_full = out_dir.parent / convert_result.output_path
        validate_result = validate(md_full, triage_result)

    return {
        "source_pdf": str(pdf_path),
        "stem": stem,
        "run_timestamp": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "triage": triage_result.to_dict(),
        "convert": convert_result.to_dict(),
        "validate": validate_result.to_dict() if validate_result else None,
    }


def _gather_pdfs(path: Path) -> list[Path]:
    if path.is_file():
        return [path] if path.suffix.lower() == ".pdf" else []
    return sorted(p for p in path.rglob("*.pdf") if p.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description="Diligence PDF pipeline: triage → route → convert → validate")
    parser.add_argument("input", type=Path, help="PDF file or directory containing PDFs")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for .md + manifest")
    args = parser.parse_args()

    input_path: Path = args.input
    out_dir: Path = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    pdfs = _gather_pdfs(input_path)
    if not pdfs:
        print(f"No PDFs found under {input_path}")
        return 1

    manifest_path = out_dir / "manifest.json"
    existing = json.loads(manifest_path.read_text()) if manifest_path.exists() else []

    print(f"Processing {len(pdfs)} PDF(s) → {out_dir}")
    entries = list(existing)
    for i, pdf in enumerate(pdfs, start=len(existing) + 1):
        print(f"  [{i}] {pdf.name}")
        entry = process_one(pdf, out_dir, i)
        entries.append(entry)
        manifest_path.write_text(json.dumps(entries, indent=2))

        tool = entry["convert"]["tool"]
        v = entry["validate"]
        if entry["convert"].get("skipped_reason"):
            print(f"      skipped: {entry['convert']['skipped_reason']}")
        elif v:
            status = "PASS" if v["passed"] else "FAIL"
            conf = v.get("confidence", 0)
            tag = f"tool={tool} status={status} conf={conf}"
            if v.get("failed_checks"):
                tag += f" fails={v['failed_checks']}"
            if v.get("warnings"):
                tag += f" warnings={v['warnings']}"
            print(f"      {tag}")

    print(f"\nManifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
