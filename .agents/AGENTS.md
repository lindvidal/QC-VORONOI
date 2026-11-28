# Notebook Environment & Agent Standard

Whenever creating or refactoring a Jupyter Notebook in `notebooks/`, use this exact canonical first code cell so notebooks execute identically on local machines and Google Colab:

```python
# ── Environment & Path Setup ───────────────────────────────────────────────
import os
import sys
from pathlib import Path

try:
    import google.colab
    IN_COLAB = True
    from google.colab import drive
    drive.mount("/content/drive", force_remount=True)
except ImportError:
    IN_COLAB = False

if IN_COLAB:
    _root = Path("/content/drive/MyDrive/Projetos/QC-VORONOI")
else:
    _root = Path.cwd().parent if Path.cwd().name in ("notebooks", "src", "scripts") else Path.cwd()

for _p in [_root / "src", _root / "src" / "qc_voronoi"]:
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from qc_voronoi.utils.env import setup_environment

NOTEBOOK_NAME = "<Notebook_Filename.ipynb>"
env = setup_environment(notebook_name=NOTEBOOK_NAME)

DATA_PROCESSED = Path(env["DATA_PROCESSED"])
UNIPLU_HQ_DIR  = Path(env["UNIPLU_HQ_DIR"])
UNIPLU_RAW_DIR = Path(env["UNIPLU_RAW_DIR"])
RESULTS_DIR    = Path(env["RESULTS_DIR"])
FIGURES_DIR    = Path(env["FIGURES_DIR"])

print(f"Run mode      : {'Colab' if IN_COLAB else 'Local'}")
print(f"PROJECT_ROOT  : {env['PROJECT_ROOT']}")
print(f"UNIPLU_HQ_DIR : {UNIPLU_HQ_DIR}")
print(f"UNIPLU_RAW_DIR: {UNIPLU_RAW_DIR}")
```
