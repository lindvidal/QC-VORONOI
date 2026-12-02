# Clear & Human Academic Writing Guide

This guide establishes core prose, structural, and methodological-transparency standards for Q1 manuscripts, theses, and technical reports. Clear writing is not simplistic writing: it enables readers to understand exactly what you did, what you found, and how far those findings generalize without guesswork.

Pair with [anti_ai_slop.md](./anti_ai_slop.md) to eliminate generic LLM filler and verify sentence density.

---

## 1. Core Reader Principle

The reader is not inside your head. They do not carry your implicit knowledge of the study domain, dataset quirks, preprocessing exclusions, or local acronyms. Confusing scientific prose usually stems from assuming shared context. Before drafting any paragraph, ask what the reader must know to follow the next sentence.

---

## 2. Sentence & Paragraph Craft

- **One idea per paragraph:** Each paragraph develops a single claim. If you need *"Moreover"* mid-paragraph to pivot subjects, split it into two paragraphs.
- **Topic-sentence reverse outline:** The opening sentence of each paragraph states its core claim; remaining sentences substantiate, quantify, or qualify it. Read only the first sentence of every paragraph across a section—together they should tell the section's complete logical story.
- **Active voice when agency matters:** Prefer *"We excluded 12 duplicate station records"* over *"12 duplicate records were excluded"* when methodological ownership matters. Reserve passive voice for routine physical actions where the agent is self-evident (*"Samples were stored at 4 °C"*).
- **Verbs over nominalizations:** Write *"We analyzed"* rather than *"An analysis was conducted on"*. Hunt for *"performance of"*, *"execution of"*, *"implementation of"*, and replace with direct verbs.
- **Numbers carry units, period, and source:** Never write *"Error decreased by 30%"* in isolation. State from what baseline value to what value, over which window/partition, and from which table/figure or source.
- **Consistent terminology:** Define technical terms and acronyms once on first occurrence and use the exact same label thereafter. Alternating between *"dataset"*, *"sample"*, *"corpus"*, and *"archive"* for stylistic variety signals to careful reviewers that you mean different entities.
- **No decorative boldface in running prose:** Let syntax and structure carry emphasis. Keep boldface strictly for headings, table headers, and explicit figure/table lead-ins (`**Figure 1.**`).
- **Avoid em-dash crutches:** Frequent em-dashes inserting parenthetical asides fragment reading flow. Replace with commas, parentheses, or separate sentences.
- **Logical connectors over decorative padding:** Connect clauses using explicit causal or contrastive links (*"because"*, *"therefore"*, *"whereas"*, *"although"*). Cut empty transitions (*"in this sense"*, *"accordingly"*, *"it is noteworthy that"*). Avoid choppy, disconnected telegraphic sentences too; preserve clear cause-and-effect flow.
- **Occam's Razor:** Cut every word whose removal changes zero meaning (*"actually"*, *"very"*, *"essentially"*, entire throat-clearing warm-up sentences).

---

## 3. Claim-Strength vs. Evidence-Strength Calibration

Match every verb directly to the inferential strength of your design:

| Evidence Level | Appropriate Verbs |
| :--- | :--- |
| Established fact backed by cited literature | *"is"*, *"shows"*, *"demonstrates"* |
| Strong empirical finding in your study | *"indicates"*, *"shows"* |
| Data-supported interpretation | *"suggests"*, *"points to"* |
| Observed pattern with caveats | *"appears to"*, *"tends to"* |
| Plausible untested mechanism | *"may"*, *"could"* |

- **One hedge per claim:** Never stack hedges (*"may potentially suggest"* stacks three).
- **Null results are not zero effect:** Non-significant tests do not prove *"no effect"*; report that no statistically detectable difference was observed given the sample size and statistical power.

---

## 4. IMRaD Section Architecture (Quick Reference)

1. **Introduction (Why this study exists):** (i) Concrete problem framed with verified data and citations (never *"In recent years..."*); (ii) closest prior work; (iii) specific, evidence-backed research gap (*"Few studies..."* is weak; *"No prior benchmark evaluated X across Y..."* is concrete if verified); (iv) single-sentence objective or hypothesis at the end.
2. **Methods (Exact reproducible recipe):** Enable an independent group at another institution to reproduce every computational and physical step without emailing you.
3. **Results (What was observed):** Lead with the primary finding, report effect sizes and uncertainty intervals alongside *p*-values, interpret key patterns rather than narrating every cell of a table, and keep speculation out of Results.
4. **Discussion (What the results mean):** (i) Plain-language summary of main finding without repeating test stats; (ii) physical/algorithmic interpretation separating observed data from hypothesis; (iii) explicit agreement and divergence with prior studies and why; (iv) **Honest Limitations**; (v) concrete operational implications; (vi) closing take-home message.
5. **Abstract (Standalone miniature paper):** 1–2 sentences context, 1 sentence objective, 2–3 sentences methods, primary quantitative findings, bounded conclusion.

---

## 5. Reproducible Methods Checklist

Include concrete values rather than parameter labels (*"10-fold spatial block cross-validation repeated 5 times with random seed 42"*, never simply *"cross-validation was applied"*):

- [ ] Named and justified study design and partition hygiene (`train` / `validation` / held-out `test`)
- [ ] Population/sample scope, inclusion and exclusion criteria with exact record counts lost at each screen
- [ ] Instruments, thresholds, and physical constants cited or configured cleanly
- [ ] Chronological procedure in past tense with clear agency
- [ ] Statistical tests, software versions, package versions, hyperparameters, random seeds, and missing-data rules
- [ ] Data, model, and code availability statements (repositories/DOIs or explicit access restrictions)
- [ ] Accurate AI assistance disclosure if used in drafting/code refactoring (never report unexecuted planned steps as completed)

---

## 6. Three-Part Honest Limitations Protocol

Never disguise a limitation as *"an opportunity for future research"* or falsely frame an unavoidable constraint as *"a deliberate methodological choice"*. Order limitations from most consequential to least consequential, and state three items for each:

1. **What the limitation is:** *"Held-out temporal gauges lacked dense representation above 1,200 m elevation."*
2. **What it prevents concluding:** *"Model error stability under extreme alpine precipitation regimes cannot be inferred from this holdout."*
3. **What mitigation or diagnostic was run (if any):** *"We stratified validation error by SRTM elevation bands to bound residual sensitivity across observed terrain."*

Add concrete future work only in a separate closing sentence when it directly addresses a verified limitation or empirical finding.

---

## 7. Before → After Craft Examples

*Bracketed values below illustrate structure only; always supply verified project numbers.*

- **Missing Topic Sentence**
  - **BEFORE:** *"We inspected 40 gauges. Missing months averaged 18%. Coastal stations behaved differently. Elevation varied widely. Most errors peaked in summer."*
  - **AFTER:** *"Seasonal precipitation regimes and topographic relief governed reconstruction error across the 40 gauges, peaking during convective summer months ([MAE_summer] vs. [MAE_winter] mm)."*
- **Nominalization & Passive Voice**
  - **BEFORE:** *"An execution of non-parametric pairwise testing was carried out for the verification of performance differences."*
  - **AFTER:** *"We compared model rankings using two-sided Friedman and Holm-adjusted Wilcoxon tests ($\alpha = 0.05$)."*
- **Undefined Metric**
  - **BEFORE:** *"The model achieved strong performance according to KGE."*
  - **AFTER:** *"XGB achieved a validation Kling–Gupta Efficiency (KGE) of [value] ($\text{MAE} = [x]$ mm), driven by higher correlation ($r = [y]$) despite variance compression ($\alpha = [z]$)."*
- **Decorative Connectors**
  - **BEFORE:** *"In this sense, the errors rose in sparse basins. Accordingly, distance mattered. Moreover, the slope sharpened in 2024."*
  - **AFTER:** *"Validation MAE increased with inter-gauge distance across sparse interior basins ([slope] mm km⁻¹), a spatial penalty that persisted during the 2024–2025 holdout."*

---

## 8. Final Clarity Checklist

- [ ] One main idea per paragraph; first sentences read sequentially tell the whole section story
- [ ] Active voice used where methodological ownership clarifies action; nominalizations pruned
- [ ] Every quantitative number pairs units, partition/period, and supporting source/table
- [ ] Technical terms and acronyms defined once and applied identically throughout
- [ ] Zero decorative body boldface, zero em-dash crutches, zero hollow transition padding
- [ ] Verb strength matches study design (`one calibrated hedge` rule respected)
- [ ] Methods give exact counts, software/seeds, and zero unexecuted steps
- [ ] Every limitation specifies its inferential boundary (never packaged as a cliché opportunity)
- [ ] Audited against [anti_ai_slop.md](./anti_ai_slop.md) and read aloud before submission
