---
name: markitdown-doc-converter
description: Automatically converts rich documents (DOCX, PPTX, XLSX, HTML, or text-heavy PDFs) into structured Markdown using Microsoft MarkItDown via MCP tool or CLI before analyzing or summarizing them.
---

# MarkItDown Document Converter Skill

## Purpose
This skill establishes the standard workflow for ingesting complex or binary office documents (`.docx`, `.pptx`, `.xlsx`, `.html`, `.pdf`, etc.). Instead of brittle binary reads or ad-hoc parsers, use MarkItDown to convert documents into clean, structured Markdown.

---

## When to Use MarkItDown vs. Native `read_file`
- **Use MarkItDown (`convert_to_markdown`) for:** `.docx`, `.pptx`, `.html`, structural `.xlsx` previews, and multi-page `.pdf` documents when you primarily need structured text, headings, or Markdown tables.
- **Use `pandas` / `openpyxl` directly for:** `.xlsx` workbooks requiring exact floating-point cell precision, formula values, or multi-sheet numeric audits.
- **Use native `read_file` directly for:** Page images (`.png`, `.jpg`, `.jpeg`) or visual `.pdf` pages where inspecting figure layouts, color scales, equations, charts, or diagram topology matters.
- **Large document guardrail:** For very large `.pdf`/`.docx` conversions, save the output into `<appDataDir>\brain\<conversation-id>\scratch\` and read it in bounded line ranges instead of dumping the full document into context; delete scratch files afterward.

---

## Execution Interfaces (Priority Order)

### 1. Primary: MCP Server (`markitdown`)
`markitdown` is configured in `~/.gemini/config/mcp_config.json` via `markitdown-mcp`. **Always prefer this interface first**—it runs natively without hitting local terminal sandbox path blocks.
- **Server Name:** `markitdown`
- **Tool Name:** `convert_to_markdown`
- **Arguments:**
  - `uri` (string): URI pointing to the target file, e.g., `file:///D:/Projetos/documento.docx`.
- **Invocation:** Call `call_mcp_tool(ServerName="markitdown", ToolName="convert_to_markdown", Arguments={"uri": "file:///path/to/document.pdf"})`.

### 2. Fallback CLI: `markitdown.exe`
Use only when the MCP server is unavailable. Note that on Windows the binary (`C:\Users\linde\.local\bin\markitdown.exe`) resides outside typical workspace sandboxes and may require sandbox bypass approval to execute:
1. Write intermediate output inside your conversation scratch directory (`<appDataDir>\brain\<conversation-id>\scratch\<filename>.md`).
2. Run conversion:
   ```powershell
   markitdown "<path/to/document.ext>" -o "<scratch_path/file.md>"
   ```
3. Read the converted Markdown with `read_file`.
4. Delete the intermediate scratch file afterward:
   ```powershell
   Remove-Item -Path "<scratch_path/file.md>" -Force -ErrorAction SilentlyContinue
   ```
