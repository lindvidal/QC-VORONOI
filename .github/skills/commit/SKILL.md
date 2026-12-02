---
name: commit
description: Execute sequential git commits (v0000 - <summary>), pre-commit QA gates, and remote repository push across any project. Invoked via /commit or when the user asks to commit and push.
---

# Commit & Telemetry Workflow (`/commit`)

> **Global adaptive skill (`~/.gemini/config/skills/commit/`).** Honors project-specific Git & Telemetry rules (such as `.agents/rules/git_workflow.md` when present). Follow Windows PowerShell syntax (`;` chaining, not `&&`) and prefer `.venv\Scripts\python.exe` when `.venv` exists in the repository.

---

## Phase 1: Context Inspection, Version Calculation & Pre-Commit QA Gate

1. **Inspect Dirty Working Tree:**
   - Run `git status --short` and `git diff --stat`.
   - Confirm only intended files will be staged; **never** run `git add -A` when unrelated dirty files exist.
2. **Pre-Commit Manuscript QA Gate (Conditional):**
   - If the active project has modified or untracked files under `docs/manuscript/` and a local manuscript validator (e.g., `.agents/skills/brainmli_manuscript_qa/scripts/validate_manuscript.py`), run it with `--strict` before staging:
     ```powershell
     .venv\Scripts\python.exe .agents/skills/brainmli_manuscript_qa/scripts/validate_manuscript.py --strict
     ```
   - Fix any reported citation, numbering, figure link, or Word diff parity errors before proceeding.
3. **Determine Sequential Version (`v{N:04d}`):**
   - Run the global helper script from the repository root to inspect the latest `v0000` tag, telemetry mode, and pending files without mutating anything:
     ```powershell
     .venv\Scripts\python.exe "C:\Users\linde\.gemini\config\skills\commit\scripts\sync_telemetry.py" --dry-run
     ```
   - Always zero-pad `N` to 4 digits (`v0756`, `v0004`, not `v756`).

---

## Phase 2: Primary Commit (`v{N:04d}`)

1. **Format:**
   - Header: `v{N:04d} - <concise imperative summary in English>`
   - Body: verbose bullet points explaining *what* changed and *why* (verification, edge cases, schema/citation checks).
   - Mandatory trailer:
     ```text
     Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
     ```
2. **Stage Selectively, Commit & Fold Telemetry:**
   - Note for Windows sandbox agents: try `git add <paths>; git commit ...` in Standard Sandbox Mode first; if `.git/index.lock: Permission denied` blocks execution, retry with `BypassSandbox: true` and an identical `toolSummary`.
   - If the repository uses `scripts/github_logger.py`, run `sync_telemetry.py` right after the primary commit, stage `docs/telemetry/log_github_lastrun.csv` and `docs/telemetry/log_github_lastrun.docx`, and run `git commit --amend --no-edit` so telemetry is included in `v{N:04d}` without creating a second commit.

---

## Phase 3: Verification & Remote Push

1. Push commits immediately and verify clean status on the edited files:
   ```powershell
   git push origin main; git status --short
   ```
   *(On Windows sandboxed shells, `git push` may require `BypassSandbox: true` due to Schannel / network isolation.)*
2. **Context Window Hygiene (`/compact` Recommendation):** Because `/compact` is a user-invoked chat UI slash command that the agent cannot execute directly, conclude every `/commit` completion summary by reminding the user to run `/compact` to compact the conversation context before starting the next task.
