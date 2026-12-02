"""Global adaptive helper CLI for sequential v0000 commit versioning and optional GitHub telemetry sync."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


def find_project_root(start: Path | None = None) -> Path:
    """Walk upward from start (or Path.cwd()) to locate the enclosing Git repository root."""
    cur = (start or Path.cwd()).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / ".git").exists():
            return candidate
    return cur


def run_git(project_root: Path, *args: str) -> str:
    """Run a read-only git command inside project_root and return stripped stdout."""
    result = subprocess.run(
        ["git", *args],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def get_version_info(project_root: Path) -> tuple[int, int]:
    """Return (last_version, next_version) parsed from the latest v0000 - <summary> commit."""
    try:
        latest = run_git(project_root, "log", "-n", "15", "--oneline")
    except subprocess.CalledProcessError:
        return 0, 1
    match = re.search(r"\bv(\d+)\s*-\s*", latest)
    last_v = int(match.group(1)) if match else 0
    return last_v, last_v + 1


def main() -> int:
    """Inspect working tree / versions or regenerate GitHub telemetry CSV/DOCX logs if configured."""
    parser = argparse.ArgumentParser(description="Global sequential commit inspector & optional telemetry generator.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print next sequential versions and git status without writing telemetry.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help="Explicit repository root path (defaults to auto-detecting from CWD).",
    )
    args = parser.parse_args()

    project_root = find_project_root(args.project_root)
    has_telemetry = (project_root / "scripts" / "github_logger.py").exists()

    last_v, next_v = get_version_info(project_root)
    status = run_git(project_root, "status", "--short")
    print(f"Project root   : {project_root}")
    print(f"Latest version : v{last_v:04d}")
    print(f"Next primary   : v{next_v:04d}")
    if has_telemetry:
        print(f"Telemetry mode : amend into v{next_v:04d}")
    else:
        print("Telemetry mode : (none - scripts/github_logger.py not present)")
    print(f"Working tree   :\n{status or '  (clean)'}")

    if args.dry_run:
        return 0

    if not has_telemetry:
        print("[INFO] No scripts/github_logger.py found in this repository; skipping telemetry generation.")
        return 0

    os.environ["PROJECT_ROOT"] = str(project_root).replace("\\", "/")
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from scripts.github_logger import generate_git_log

    generate_git_log()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
