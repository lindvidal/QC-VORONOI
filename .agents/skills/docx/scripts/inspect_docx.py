"""Inspect a .docx file's structure, tables, images, and OOXML Track Changes / comments."""

from __future__ import annotations

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from docx import Document

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def inspect_docx(path: Path) -> int:
    if not path.exists():
        print(f"File not found: {path}")
        return 1

    doc = Document(str(path))
    paragraphs = [p for p in doc.paragraphs if p.text.strip()]
    total_words = sum(len(p.text.split()) for p in paragraphs)
    headings = [
        (p.style.name, p.text.strip()[:70])
        for p in paragraphs
        if p.style and p.style.name.startswith("Heading")
    ]

    ins_count = del_count = comment_count = media_count = 0
    with zipfile.ZipFile(path, "r") as zf:
        media_count = sum(1 for name in zf.namelist() if name.startswith("word/media/"))
        if "word/document.xml" in zf.namelist():
            root = ET.fromstring(zf.read("word/document.xml"))
            ins_count = len(root.findall(f".//{W_NS}ins"))
            del_count = len(root.findall(f".//{W_NS}del"))
        if "word/comments.xml" in zf.namelist():
            c_root = ET.fromstring(zf.read("word/comments.xml"))
            comment_count = len(c_root.findall(f".//{W_NS}comment"))

    print(f"File             : {path.name} ({path.stat().st_size / 1024:.1f} KB)")
    print(f"Non-empty paras  : {len(paragraphs):,}")
    print(f"Paragraph words  : {total_words:,}")
    print(f"Tables           : {len(doc.tables):,}")
    print(f"Embedded media   : {media_count:,}")
    print(f"Track Changes    : {ins_count:,} insertions (<w:ins>), {del_count:,} deletions (<w:del>)")
    print(f"Comments         : {comment_count:,}")

    if headings:
        print("\nHeadings preview (up to 15):")
        for style_name, text in headings[:15]:
            print(f"  [{style_name}] {text}")

    if doc.tables:
        print("\nTables preview (up to 10):")
        for idx, tbl in enumerate(doc.tables[:10], 1):
            print(f"  Table #{idx}: {len(tbl.rows)} rows x {len(tbl.columns)} cols")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect a .docx document's structure and OOXML revisions.")
    parser.add_argument("docx_path", type=Path, help="Path to the .docx file.")
    args = parser.parse_args()
    return inspect_docx(args.docx_path.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
