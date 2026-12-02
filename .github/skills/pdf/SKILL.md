---
name: pdf
description: >-
  Inspects, merges, splits, extracts pages/metadata from, and generates PDF documents on
  Windows using pypdf, fpdf2, native visual read_file, and markitdown-doc-converter.
  Use whenever assembling journal submission PDFs, splitting/merging PDF pages, auditing
  PDF page counts/fonts, or generating formatted PDF reports.
---

# PDF Manipulation, Generation & Visual Inspection (`pdf`)

Adapted from Anthropic's official `pdf` skill architecture for **Windows + Python (`pypdf` + `fpdf2` + native visual `read_file`)**, eliminating dependencies on Linux-only CLI tools (`pdftk`, `qpdf`, `pdftoppm`).

## Tool Selection Matrix (Choose the Right Interface)

| Task | Preferred Tool | Notes |
|---|---|---|
| **Visual layout, figures, equations, page check** | Native `read_file` on `.pdf` | Renders visual layout directly; best for verifying charts, margins, and formulas. |
| **Structured text / table extraction to Markdown** | `markitdown-doc-converter` (`convert_to_markdown` MCP) | Fast text extraction; save large outputs to `scratch/` if > 30 pages. |
| **Merge, split, reorder, rotate, or inspect metadata** | [pdf_ops.py](./scripts/pdf_ops.py) (`pypdf`) | Deterministic lossless page manipulation (e.g., *Cover Letter* + *Manuscript* + *Supplementary*). |
| **Generate clean programmatic PDF reports** | `fpdf2` (`from fpdf import FPDF`) | Embed TrueType Unicode fonts (`Arial`/`DejaVu`) when rendering Portuguese diacritics or math symbols. |
| **Export scientific vector plots** | `matplotlib` (`pdf.fonttype = 42`) + `elsevier-figures` | Verify absence of Type 3 bitmap fonts via `audit_figures.py` or `pdf_ops.py info`. |

---

## Common Operations via `scripts/pdf_ops.py`

Run with the active Python environment (e.g., `.venv\Scripts\python.exe`):

1. **Inspect page count, page dimensions (mm), metadata & embedded fonts:**
   ```powershell
   .venv\Scripts\python.exe C:\Users\linde\.gemini\config\skills\pdf\scripts\pdf_ops.py info <file.pdf>
   ```
2. **Merge multiple PDFs (e.g., submission package):**
   ```powershell
   .venv\Scripts\python.exe C:\Users\linde\.gemini\config\skills\pdf\scripts\pdf_ops.py merge -o <combined.pdf> <part1.pdf> <part2.pdf>
   ```
3. **Extract a page range (`1`-indexed inclusive, e.g., pages `1-5`):**
   ```powershell
   .venv\Scripts\python.exe C:\Users\linde\.gemini\config\skills\pdf\scripts\pdf_ops.py slice <input.pdf> <output.pdf> --pages 1-5
   ```

---

## Guardrails
- **Never overwrite source baseline PDFs** (e.g., `Manuscript_1_DR_Lindemberg_May.10.2026.pdf` or published reference articles); always write manipulated outputs to a distinct filename or `scratch/`.
- **Unicode in `fpdf2`:** Standard built-in PDF core fonts (`Helvetica`, `Times`) only cover Latin-1 (`cp1252`) and fail on Unicode arrows/math (`→`, `≥`, `χ`). Register a Windows TrueType font (`C:\Windows\Fonts\arial.ttf`) or sanitize symbols when generating PDFs via `fpdf2`.
- **Visual verification:** After generating or merging a PDF, inspect key pages via `read_file` or `pdf_ops.py info` to confirm zero blank pages, rotated figures, or font substitution errors.
