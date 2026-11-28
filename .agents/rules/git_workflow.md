# Rule: Git & Telemetry Workflow

- **Commit Naming:** Use sequential 4-digit version prefixes `v0001 - <summary>` (`v{N:04d} - <summary>`).
- **Verbose Commit Bodies:** Include clear bullet points summarizing *what* changed, *why*, and what QA checks passed.
- **Telemetry Sync:** Run `python scripts/compile_nbs.py` and `python scripts/github_logger.py` to keep `docs/telemetry/` (`compiled_phase_*.txt`, `log_github_lastrun.csv`, `log_github_lastrun.docx`) synchronized.
