"""Global adaptive documentation, dependency, notebook inventory, and manuscript QA auditor."""

from __future__ import annotations

import argparse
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


def check_requirements_parity(project_root: Path) -> tuple[list[str], str]:
    """Verify requirements.txt lines match the mirrored block in README.md when present."""
    req_path = project_root / "requirements.txt"
    readme_path = project_root / "README.md"
    if not req_path.exists() or not readme_path.exists():
        return [], "SKIP    requirements.txt or README.md not present in repository."

    req_lines = [
        line.strip()
        for line in req_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    readme_text = readme_path.read_text(encoding="utf-8")
    match = re.search(
        r"### Dependencies.*?```text\r?\n(.*?)```",
        readme_text,
        flags=re.DOTALL,
    )
    if not match:
        return [], f"OK      requirements.txt present ({len(req_lines)} packages; no mirrored '### Dependencies' block in README.md)."

    readme_deps = [
        line.strip()
        for line in match.group(1).splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    errors: list[str] = []
    missing_in_readme = sorted(set(req_lines) - set(readme_deps))
    extra_in_readme = sorted(set(readme_deps) - set(req_lines))
    if missing_in_readme:
        errors.append(f"Packages in requirements.txt missing from README.md: {missing_in_readme}")
    if extra_in_readme:
        errors.append(f"Packages in README.md missing from requirements.txt: {extra_in_readme}")
    return errors, "OK      requirements.txt and README.md dependency blocks match."


def check_notebook_inventory(project_root: Path) -> tuple[list[str], str]:
    """Verify active notebooks/*.ipynb have corresponding summaries and README listings when present."""
    nb_dir = project_root / "notebooks"
    readme_path = project_root / "README.md"
    if not nb_dir.exists() or not readme_path.exists():
        return [], "SKIP    No notebooks/ directory in this repository."

    notebooks = sorted(
        nb.stem for nb in nb_dir.glob("*.ipynb") if ".ipynb_checkpoints" not in str(nb)
    )
    if not notebooks:
        return [], "SKIP    No active *.ipynb files in notebooks/."

    summary_dir = project_root / "docs" / "summary"
    has_summaries = summary_dir.exists()
    readme_text = readme_path.read_text(encoding="utf-8")

    errors: list[str] = []
    for stem in notebooks:
        if has_summaries and not (summary_dir / f"{stem}_summary.txt").exists():
            errors.append(f"Missing notebook summary: docs/summary/{stem}_summary.txt")
        if f"{stem}.ipynb" not in readme_text:
            errors.append(f"Notebook not listed in README.md: {stem}.ipynb")
    return errors, "OK      All active notebooks are documented in README.md and docs/summary/."


def run_compile_nbs(project_root: Path) -> int:
    """Execute scripts/compile_nbs.py if present in the active repository."""
    script = project_root / "scripts" / "compile_nbs.py"
    if not script.exists():
        print("SKIP    scripts/compile_nbs.py not present in this repository.")
        return 0
    res = subprocess.run(
        [sys.executable, str(script)],
        cwd=project_root,
        capture_output=True,
        text=True,
    )
    print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr.strip(), file=sys.stderr)
    return res.returncode


def sync_manuscript_docx(project_root: Path) -> int:
    """Rebuild submission Word (.docx) files when any canonical ms_*.md is newer than the compiled .docx."""
    builder = project_root / "scripts" / "build_manuscript_docx.py"
    clean_dir = project_root / "docs" / "manuscript" / "sections" / "clean"
    out_docx = project_root / "docs" / "manuscript" / "submission" / "Manuscript_1_DR_Lindemberg.docx"
    if not builder.exists() or not clean_dir.exists():
        return 0
    md_files = list(clean_dir.glob("ms_*.md"))
    if not md_files:
        return 0
    latest_md = max(p.stat().st_mtime for p in md_files)
    if out_docx.exists() and out_docx.stat().st_mtime >= latest_md:
        print("OK      Submission Word (.docx) files are up to date with ms_*.md.")
        return 0
    print("── Rebuilding Submission Word (.docx) Files ──")
    res = subprocess.run([sys.executable, str(builder)], cwd=project_root, capture_output=True, text=True)
    if res.stdout.strip():
        print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr.strip(), file=sys.stderr)
    return res.returncode


def run_manuscript_qa(project_root: Path) -> int:
    """Execute any local .agents/skills/*/scripts/validate_manuscript.py --strict if present."""
    validators = sorted(
        (project_root / ".agents" / "skills").glob("*/scripts/validate_manuscript.py")
    ) if (project_root / ".agents" / "skills").exists() else []

    if not validators:
        print("SKIP    No local validate_manuscript.py configured in .agents/skills/.")
        return 0

    rc = 0
    for script in validators:
        res = subprocess.run(
            [sys.executable, str(script), "--strict"],
            cwd=project_root,
            capture_output=True,
            text=True,
        )
        print(res.stdout.strip())
        if res.returncode != 0:
            print(res.stderr.strip(), file=sys.stderr)
            rc = res.returncode
    if rc == 0:
        rc = sync_manuscript_docx(project_root)
    return rc


def main() -> int:
    parser = argparse.ArgumentParser(description="Global adaptive documentation & manuscript sync auditor.")
    parser.add_argument(
        "--compile-nbs",
        action="store_true",
        help="Recompile notebook code cells via scripts/compile_nbs.py when present.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help="Explicit repository root path (defaults to auto-detecting from CWD).",
    )
    args = parser.parse_args()

    project_root = find_project_root(args.project_root)
    all_errors: list[str] = []

    if args.compile_nbs:
        print("── Compiling Notebook Sources ──")
        if run_compile_nbs(project_root) != 0:
            all_errors.append("compile_nbs.py failed")

    print("── Checking Requirements & README Parity ──")
    req_errors, req_msg = check_requirements_parity(project_root)
    if req_errors:
        all_errors.extend(req_errors)
        for err in req_errors:
            print(f"ERROR   {err}")
    else:
        print(req_msg)

    print("── Checking Notebook & Summary Inventory ──")
    nb_errors, nb_msg = check_notebook_inventory(project_root)
    if nb_errors:
        all_errors.extend(nb_errors)
        for err in nb_errors:
            print(f"ERROR   {err}")
    else:
        print(nb_msg)

    print("── Running Strict Manuscript QA ──")
    if run_manuscript_qa(project_root) != 0:
        all_errors.append("validate_manuscript.py --strict reported issues")

    if all_errors:
        print(f"\nFAILED  {len(all_errors)} documentation audit issue(s) found.")
        return 1

    print("\nOK      All technical and scientific documentation checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
