---
name: update-documentation
description: Audit and synchronize technical repository documentation (README.md, GEMINI.md, requirements.txt, methodological guides, notebook summaries, compiled notebook telemetry) and scientific manuscript/figure QA across projects. Invoked via /update-documentation.
---

# Documentation & Manuscript Synchronization (`/update-documentation`)

> **Global adaptive skill (`~/.gemini/config/skills/update-documentation/`).** Automatically adapts to the active Git repository structure to keep technical docs, dependency lists, notebook telemetry, and scientific manuscript assets 100% synchronized. When generating HTML documentation, pair with `visual-identity` (`tokens.css`) for consistent colors and typography (`Geist` + `Fraunces`).

---

## Step 1: Run Automated Documentation & Manuscript Audit

Run [audit_docs_sync.py](./scripts/audit_docs_sync.py) with `--compile-nbs` from the repository root (prefer `.venv\Scripts\python.exe` when `.venv` exists):

```powershell
.venv\Scripts\python.exe "C:\Users\linde\.gemini\config\skills\update-documentation\scripts\audit_docs_sync.py" --compile-nbs
```

This command automatically inspects the active repository and executes every applicable check:
1. If `scripts/compile_nbs.py` exists, recompiles all active `notebooks/*.ipynb` code cells into `docs/telemetry/nb_compiled_phase_*.txt`.
2. If `requirements.txt` and a `### Dependencies` code block in `README.md` exist, verifies exact 1-to-1 package parity.
3. If `notebooks/*.ipynb` exists, verifies every active notebook is listed in `README.md` (and has a matching `docs/summary/*_summary.txt` when `docs/summary/` exists).
4. If a local manuscript QA validator exists (e.g., `.agents/skills/*/scripts/validate_manuscript.py`), runs it with `--strict`.

---

## Step 2: Synchronize Dependencies & Environment (`requirements.txt`, `README.md`, `env.py`)

If new third-party imports were introduced in `src/` or `notebooks/`:
1. Add the package to `requirements.txt` (and `pyproject.toml` if dependencies are declared there).
2. Mirror the exact dependency entry in `README.md` under `### Dependencies` (when present).
3. If the project includes a Colab runtime bootstrap (e.g., `src/*/utils/env.py`), update its package list if needed.

---

## Step 3: Synchronize Architecture & Methodological Documentation

Inspect `git status --short` and recent `git diff` across `src/`, `scripts/`, `notebooks/`, and `.agents/`:
1. **Utility Modules & Scripts (`src/`, `scripts/`)**: Ensure new or refactored modules and CLI scripts are reflected in `GEMINI.md` and `README.md` (`Repository Structure`).
2. **Pipeline Notebooks (`notebooks/`)**: Ensure workflow descriptions in `README.md`, methodological guides (`docs/planning/methodological_guide.md`), and `docs/summary/*_summary.txt` match the current implementation and metrics.
3. **Agent Customizations (`.agents/rules/`, `.agents/skills/`)**: Keep `.agents/` structure descriptions in `README.md` and `GEMINI.md` up to date.

---

## Step 4: Synchronize Manuscript Sections, Figures & Literature (When Present)

When any manuscript section (`docs/manuscript/sections/ms_*.md`), reference, or publication figure (`outputs/figures/`) was modified:
1. **Literature Catalog (`scientific_literature_research`)**: Verify every cited reference with a DOI is formatted in APA style and synced in `docs/references/master_literature_review.txt`.
2. **Word Red/Yellow Diff Guides**: When the workspace maintains `docs/manuscript/sections/highlighted/*_HIGHLIGHTED.md`, update the corresponding guide following the project's local manuscript QA skill (e.g., `brainmli_manuscript_qa`).
3. **Word Budgets & Figure Specs (`q1-article`, `elsevier-figures`)**:
   - If manuscript prose/tables were substantially edited, check section word budgets via `C:\Users\linde\.gemini\config\skills\q1-article\scripts\manuscript_metrics.py docs/manuscript/sections`.
   - If publication figures under `outputs/figures/` were added or regenerated, verify physical DPI, LZW compression, RGB mode, and column widths via `C:\Users\linde\.gemini\config\skills\elsevier-figures\scripts\audit_figures.py outputs/figures/manuscript`.
4. **Final Verification**: Re-run the global audit script and confirm zero errors:
   ```powershell
   .venv\Scripts\python.exe "C:\Users\linde\.gemini\config\skills\update-documentation\scripts\audit_docs_sync.py"
   ```

---

## Step 5: Context Window Hygiene (`/compact` Recommendation)

Because `/compact` is a user-side chat UI slash command and cannot be invoked programmatically by the agent, always conclude `/update-documentation` responses by recommending that the user run `/compact` if the conversation history has grown long after documentation and manuscript audits.
