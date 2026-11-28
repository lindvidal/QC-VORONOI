# Implementation Plan: English Standardization & Article Methodology Diagrams

## Goal Description
Standardize all documentation and manuscript seed files across `QC-VORONOI` into academic English, embed a full **Article Methodology & Two-Stage Architecture SVG diagram** in [article_overview.html](file:///d:/Projetos/QC-VORONOI/docs/article_overview.html), and generate an editable Draw.io XML diagram at `docs/manuscript/figures/methodology_workflow.drawio`.

## Proposed Changes
1. **English Translation (`docs/`):**
   - `docs/manuscript/sections/ms_01_introduction.md`
   - `docs/manuscript/sections/ms_02_methodology.md`
   - `docs/manuscript/sections/ms_03_results.md`
   - `docs/manuscript/sections/ms_04_discussion_conclusions.md`
   - `docs/legacy_qc_pipeline_documentation.md`
   - `docs/planning/methodological_guide.md`
   - `docs/planning/two_stage_cross_network_plan.md`
2. **HTML Diagram (`docs/article_overview.html`):**
   - Add an end-to-end vector SVG pipeline diagram covering Ingestion (`UNIPLU-HQ` + `UNIPLU-RAW`), MIT Discretization, Level 1 Gate, Level 2–3 Delaunay Point-Out + Hybrid Vote, Stage 1 Cross-Network Calibration (`2014–2023`), and Stage 2 Multi-Network Held-Out Test (`2024–2025`).
3. **Draw.io Diagram (`docs/manuscript/figures/methodology_workflow.drawio`):**
   - Create an editable native Draw.io XML (`mxGraphModel`) diagram using the Okabe-Ito publication palette.

## Verification
- Verify zero unintended Portuguese prose across `src/`, `notebooks/`, `docs/`, and `tests/`.
- Validate XML syntax of `methodology_workflow.drawio` with `xml.etree.ElementTree`.
- Run `pytest -v` and `scripts/compile_nbs.py`.
