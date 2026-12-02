"""Unpack, validate XML/tokens, and repack Microsoft Word (.docx) OOXML archives."""

from __future__ import annotations

import argparse
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

RAW_MD_PATTERNS = (
    (r"\*\*[^*\n]{2,}\*\*", "raw bold '**...**'"),
    (r"^#{1,6}\s+\w+", "raw Markdown heading '#'"),
    (r"</?(?:mark|del|ins)\b[^>]*>", "raw HTML diff tag '<mark>/<del>'"),
)


def validate_docx(docx_path: Path) -> int:
    """Validate ZIP integrity, parse all XML parts, and scan word/document.xml for leaked Markdown."""
    if not zipfile.is_zipfile(docx_path):
        print(f"[FAIL] Not a valid ZIP/DOCX archive: {docx_path}")
        return 1

    issues: list[str] = []
    with zipfile.ZipFile(docx_path, "r") as zf:
        bad = zf.testzip()
        if bad:
            issues.append(f"Corrupted ZIP entry: {bad}")
        names = set(zf.namelist())
        if "word/document.xml" not in names:
            issues.append("Missing required part: word/document.xml")

        for name in sorted(names):
            if name.endswith(".xml") or name.endswith(".rels"):
                try:
                    ET.fromstring(zf.read(name))
                except ET.ParseError as exc:
                    issues.append(f"Malformed XML in {name}: {exc}")

        if "word/document.xml" in names:
            root = ET.fromstring(zf.read("word/document.xml"))
            paragraphs = []
            for p in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
                txt = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                if txt.strip():
                    paragraphs.append(txt)
            full_text = "\n".join(paragraphs)
            for pat, label in RAW_MD_PATTERNS:
                matches = re.findall(pat, full_text, flags=re.MULTILINE)
                if matches:
                    issues.append(f"Detected {len(matches)} {label} occurrence(s) in body text")

    if issues:
        print(f"[WARN] {docx_path.name}: {len(issues)} issue(s) found:")
        for i in issues:
            print(f"  - {i}")
        return 1
    print(f"[PASS] {docx_path.name}: valid OOXML structure and clean body text.")
    return 0


def unpack_docx(docx_path: Path, out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(docx_path, "r") as zf:
        zf.extractall(out_dir)
    print(f"[OK] Unpacked {docx_path} -> {out_dir}")
    return 0


def pack_docx(src_dir: Path, out_docx: Path) -> int:
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(src_dir.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(src_dir).as_posix())
    print(f"[OK] Packed {src_dir} -> {out_docx}")
    return validate_docx(out_docx)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate, unpack, or repack .docx OOXML files.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Validate .docx XML well-formedness and leaked Markdown")
    p_val.add_argument("docx", type=Path)

    p_unp = sub.add_parser("unpack", help="Unpack .docx into a directory")
    p_unp.add_argument("docx", type=Path)
    p_unp.add_argument("out_dir", type=Path)

    p_pak = sub.add_parser("pack", help="Repack unpacked OOXML directory into .docx and validate")
    p_pak.add_argument("src_dir", type=Path)
    p_pak.add_argument("out_docx", type=Path)

    args = parser.parse_args()
    if args.cmd == "validate":
        return validate_docx(args.docx.resolve())
    if args.cmd == "unpack":
        return unpack_docx(args.docx.resolve(), args.out_dir.resolve())
    return pack_docx(args.src_dir.resolve(), args.out_docx.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
