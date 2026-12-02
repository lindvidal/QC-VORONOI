"""Lossless PDF inspection, merging, and page slicing on Windows via pypdf."""

from __future__ import annotations

import argparse
from pathlib import Path

from pypdf import PdfReader, PdfWriter

PT_TO_MM = 25.4 / 72.0


def parse_page_spec(spec: str, total_pages: int) -> list[int]:
    """Parse 1-based page specification like '1-3,5,8-10' into 0-based indices."""
    indices: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start = max(1, int(start_s))
            end = min(total_pages, int(end_s))
            indices.extend(range(start - 1, end))
        else:
            p = int(part)
            if 1 <= p <= total_pages:
                indices.append(p - 1)
    return indices


def cmd_info(pdf_path: Path) -> int:
    reader = PdfReader(str(pdf_path))
    n_pages = len(reader.pages)
    dims = ""
    if n_pages > 0:
        box = reader.pages[0].mediabox
        w_mm = float(box.width) * PT_TO_MM
        h_mm = float(box.height) * PT_TO_MM
        dims = f"{w_mm:.1f} x {h_mm:.1f} mm"
    meta = reader.metadata or {}
    title = getattr(meta, "title", None) or "-"
    creator = getattr(meta, "creator", None) or "-"
    print(f"File    : {pdf_path.name}")
    print(f"Pages   : {n_pages}")
    print(f"Page 1  : {dims}")
    print(f"Title   : {title}")
    print(f"Creator : {creator}")
    return 0


def cmd_merge(output_path: Path, inputs: list[Path]) -> int:
    writer = PdfWriter()
    total = 0
    for inp in inputs:
        reader = PdfReader(str(inp))
        for page in reader.pages:
            writer.add_page(page)
            total += 1
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        writer.write(f)
    print(f"[OK] Merged {len(inputs)} file(s) ({total} pages) -> {output_path}")
    return 0


def cmd_slice(input_path: Path, output_path: Path, pages_spec: str) -> int:
    reader = PdfReader(str(input_path))
    idxs = parse_page_spec(pages_spec, len(reader.pages))
    if not idxs:
        print(f"[FAIL] No valid pages matched '{pages_spec}' (document has {len(reader.pages)} pages).")
        return 1
    writer = PdfWriter()
    for i in idxs:
        writer.add_page(reader.pages[i])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        writer.write(f)
    print(f"[OK] Extracted {len(idxs)} page(s) -> {output_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect, merge, or slice PDF files via pypdf.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Show PDF page count, dimensions (mm), and metadata")
    p_info.add_argument("pdf", type=Path)

    p_merge = sub.add_parser("merge", help="Merge multiple PDFs into one")
    p_merge.add_argument("-o", "--output", type=Path, required=True)
    p_merge.add_argument("inputs", nargs="+", type=Path)

    p_slice = sub.add_parser("slice", help="Extract 1-based page ranges (e.g. 1-4,7)")
    p_slice.add_argument("input", type=Path)
    p_slice.add_argument("output", type=Path)
    p_slice.add_argument("--pages", required=True, help="1-based page spec, e.g. '1-5,8'")

    args = parser.parse_args()
    if args.cmd == "info":
        return cmd_info(args.pdf.resolve())
    if args.cmd == "merge":
        return cmd_merge(args.output.resolve(), [p.resolve() for p in args.inputs])
    return cmd_slice(args.input.resolve(), args.output.resolve(), args.pages)


if __name__ == "__main__":
    raise SystemExit(main())
