---
name: peer-review
description: >-
  Conducts rigorous Q1 scientific mock peer reviews and drafts structured point-by-point
  Response to Reviewers (Rebuttal Letters) for Hydrology, Climatology, Environmental
  Engineering, and Machine Learning manuscripts. Use whenever auditing manuscript readiness
  prior to journal submission, evaluating methodological/statistical claims against data,
  or responding to journal referee reports.
---

# Q1 Scientific Peer Review & Rebuttal Workflow (`peer-review`)

Adapted from `K-Dense-AI/scientific-agent-skills/skills/peer-review` specifically for **Hydrology, Hydroclimatology, Water Resources, and Applied Machine Learning** journals (e.g., *Journal of Hydrology*, *Water Resources Research*, *Atmospheric Research*, *International Journal of Climatology*, *Hydrological Sciences Journal*).

---

## Mode A: Pre-Submission Mock Peer Review (Referee Simulation)

Act as an independent, constructive, rigorous Q1 Associate Editor / Reviewer. Never rubber-stamp prose—verify every claim against the repository's code, tables, and figures:

### 1. Claim-to-Evidence & Provenance Audit
- Map every quantitative claim in Abstract, Results, Discussion, and Conclusions directly to its supporting Table, Figure, or data artifact.
- Flag unsupported causal claims, unstated sample exclusions, or mismatches across sections (e.g., station counts `N`, trial counts, metric decimals).

### 2. Hydrological & ML Methodological Scrutiny
Check the six classic rejection triggers in hydroclimatic ML papers:
1. **Data Leakage & Split Design:** Confirm strict separation of preprocessing (`StandardScaler`), HPO (`Optuna` CV), and bias correction (`Quantile Mapping`) onto training data only. Verify whether evaluation measures *temporal generalization*, *spatial interpolation across monitored gauges*, or *ungauged spatial extrapolation*, and ensure the scope is explicitly declared.
2. **Baseline Fairness:** Confirm deterministic hydrological benchmarks (e.g., IDW, Kriging, climatology) are evaluated under transparent, comparable protocols—and if restricted to a specific partition by design, ensure that constraint is explicitly justified in Methods/Results.
3. **Physical Realism & Instrument Thresholds:** Check treatment of zero-inflation, tipping-bucket detection limits (e.g., `0.2 mm`), negative predictions, and extreme-tail underestimation ($\alpha < 1$, negative ME in tree ensembles).
4. **Multi-Objective Metric Decomposition:** Verify efficiency metrics (`KGE` decomposed into $r, \alpha, \beta$) are paired with scale-preserving error metrics (`MAE`, `ME`) so over-smoothing artifacts are not misread as superior skill.
5. **Statistical Rigor:** Check non-parametric assumptions, block definitions (`Friedman`), multiple-comparison adjustments (`Holm–Bonferroni`, `Nemenyi`), effect sizes, and spatial-dependence caveats (`statistical-ml-audit`).
6. **Non-Stationarity / Holdout Drift:** Check whether validation $\rightarrow$ temporal holdout degradation is transparently diagnosed rather than downplayed.

### 3. Reproducibility, Figures & Journal Fit
- Verify target journal length/front-matter compliance via `q1-article` (`manuscript_metrics.py`) and figure quality via `elsevier-figures` (`audit_figures.py`).
- Deliver the review structured exactly like a real Q1 referee report:
  1. **Editorial Summary & Overall Recommendation** (*Accept / Minor Revision / Major Revision / Reject & Resubmit* if submitted today)
  2. **Major Comments** (numbered `[M1]`, `[M2]`, ... with exact file/line references and concrete remedies)
  3. **Minor & Editorial Comments** (`[m1]`, `[m2]`, ... clarity, typography, tables, citations)

---

## Mode B: Point-by-Point Response to Reviewers (*Rebuttal Letter*)

When responding to actual journal editor and reviewer comments, load [rebuttal_templates.md](./references/rebuttal_templates.md) and follow three rules:
1. **100% Coverage:** Address **every** editor comment and **every** sub-point of every reviewer (`Reviewer 1 — Comment 3a`, `3b`) sequentially without skipping or merging distinct criticisms.
2. **Evidence-Backed Polite Tone:** Acknowledge valid critiques constructively; when respectfully disagreeing, cite specific physical mechanisms, sensitivity tests, or Q1 literature (`scientific_literature_research`).
3. **Verbatim Change Traceability:** Every response must include **(i) Response** and **(ii) Exact Manuscript Action** quoting the revised text with section/page/line numbers.
