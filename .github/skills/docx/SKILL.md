---
name: docx
description: >-
  Create, inspect, format, and revise Microsoft Word (.docx) documents and academic
  manuscripts on Windows using python-docx and native OOXML (<w:ins>/<w:del> Track
  Changes, academic three-line tables, captions, and embedded high-DPI figures).
  Use whenever generating or editing .docx files, compiling Markdown sections to Word,
  or producing tracked-changes manuscripts.
---

# Microsoft Word (`.docx`) Authoring & OOXML Revisions (`docx`)

Adapted from Anthropic's official `docx` skill for **Windows + Python (`python-docx`, `zipfile`, `xml.etree.ElementTree`, and `markitdown` MCP)**—no Linux `libreoffice`/`soffice` or `pandoc` dependency required.

---

## 1. Tool Routing (`docx` vs. `markitdown-doc-converter`)

- **Reading / summarizing existing `.docx`:** Use `markitdown-doc-converter` (`convert_to_markdown` MCP tool) for fast Markdown extraction, or run [inspect_docx.py](./scripts/inspect_docx.py) to audit paragraph/word counts, table dimensions, embedded media, comments, and `<w:ins>`/`<w:del>` Track Changes counts.
- **Creating new `.docx` manuscripts or reports:** Use `python-docx` (`from docx import Document`) following the academic layout standards below.
- **Applying native Word Track Changes (`<w:ins>` / `<w:del>`) or editing existing XML:** Unpack, edit `word/document.xml`, and repack/validate using [docx_ooxml_helpers.py](./scripts/docx_ooxml_helpers.py) and [ooxml_tracked_changes.md](./references/ooxml_tracked_changes.md).

---

## 2. Executable Helpers (`scripts/`)

```powershell
# Inspect paragraphs, words, tables, images, comments, and Track Changes in a .docx:
.venv\Scripts\python.exe C:\Users\linde\.gemini\config\skills\docx\scripts\inspect_docx.py <path/to/file.docx>

# Validate OOXML integrity and scan for accidentally leaked raw Markdown/HTML tags:
.venv\Scripts\python.exe C:\Users\linde\.gemini\config\skills\docx\scripts\docx_ooxml_helpers.py validate <path/to/file.docx>

# Unpack / repack a .docx archive when editing word/document.xml directly (use scratch dir!):
.venv\Scripts\python.exe C:\Users\linde\.gemini\config\skills\docx\scripts\docx_ooxml_helpers.py unpack <in.docx> <scratch_dir/unpacked>
.venv\Scripts\python.exe C:\Users\linde\.gemini\config\skills\docx\scripts\docx_ooxml_helpers.py pack <scratch_dir/unpacked> <out.docx>
```

---

## 3. Academic & Elsevier `.docx` Formatting Standards

1. **Page & Typography:**
   - Standard A4 or Letter margins (`2.54 cm` / `1 in`), single-column clean manuscript layout for Elsevier review (`Times New Roman` `12 pt` or `Arial` `11 pt`, `1.5` or `2.0` line spacing).
   - Never leave raw Markdown syntax (`**bold**`, `*italic*`, `` `code` ``, `# Heading`, `<mark>`, `<del>`) inside `.docx` runs—convert inline formatting into explicit `run.bold = True` / `run.italic = True` objects and always verify with `docx_ooxml_helpers.py validate`.
2. **Three-Line Scientific Tables (Booktabs / Elsevier Style):**
   - Editable Word tables only (never paste tables as images).
   - Top header rule, thin rule below header row, bottom rule—**no vertical borders** or heavy zebra fills.
   - Repeat table header across page breaks via `<w:tblHeader/>` on the header `<w:trPr>`.
3. **Figures & Captions:**
   - Embed `300 DPI` `.png` (RGB) previews sized to page text width (`~160 mm` in Word manuscript drafts) with sequential editable captions (`Figure 1. ...`) below figures and table captions (`Table 1. ...`) above tables.
4. **Native Word Track Changes:**
   - Read [ooxml_tracked_changes.md](./references/ooxml_tracked_changes.md) when converting `*_HIGHLIGHTED.md` diffs (`<del>...</del>` + `<mark>...</mark>`) or referee revisions into native Word `<w:del>` and `<w:ins>` revisions so co-authors and journal editors can *Accept/Reject* changes directly in Microsoft Word.
