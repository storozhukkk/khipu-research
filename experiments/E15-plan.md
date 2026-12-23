# E15 · Can any global cutoff meet both E13 targets?

2026-12-23 UTC · [Issue #23](https://github.com/storozhukkk/khipu-research/issues/23) ·
[T01](../theories/current/README.md) · @storozhukkk with OpenAI Codex (design,
implementation, analysis and recount). Base `489323f5a4ab89cdaecc1f75251d2a62c667956c`.

I know [E11](E11.md) and [E13](E13.md), including all eight block summaries,
the Ica example and E13’s missed joint target. I checked the catalogue,
[S05](../SOURCES.md) G712 and G750 on revisions and arithmetic, and the
[S09 protocol](https://github.com/wil-pe/khipu-okr-matching/blob/a3abebdedbd9f0199364fa1d369b771b6e628c59/prereg/step15_copies.md).
These records were selected for numerical similarity. I have not scored the
global sweep. The [forecast](E15-forecast.csv) has SHA-256
`c78b44b3044cb5960ff557eb8a817d9aff48b102676aea3c1f719fbe2a14a64f`.

Record size, repetitions or recording conventions may give an untouched
display stronger scores than a correct repair elsewhere. I predict **neither**
method can keep 90% of its own equal-block recovery with at most 12 alerts.
One feasible method refutes this prediction and leaves calibration worth
testing. This retrospective analysis can bound a class of thresholds on
familiar trials only. It cannot measure transfer or confirm historical readings.

1. Verify S01 and regenerate the sealed [E11 forecast](E11-forecast.sha256).
   Keep its [12 pairs](E11-plan.md), aliases, spans, directions, eligibility
   rules and missingness barriers. No extra features or ranking changes.
   Only after checking the digest reveal E11’s single positive ±1 trial labels
   to the scorer. Require 2,206 altered trials, 354 frequency and 300 paired
   hits, and 24 alerts per method on eight untouched controls.
2. Per method start by withholding everything. Admit one entire distinct
   score tuple at a time in descending lexicographic order until all original
   proposals are accepted. Keep ties together across blocks and trials, with
   one inclusive floor for everyone. Keep each original slot, including empty
   ones. Never backfill or change the order. Only the matching object,
   position and original value count as an exact repair. Abstentions score zero.
3. At every budget 0–24 maximize the mean of the eight within-block hit rates
   over policies issuing at most that many control alerts. Among equal optima
   prefer the strictest policy. Divide by the unfiltered mean for retention.
   Use exact fractions for decisions. Report alerts, hits, unused slots,
   per-block losses at 12 and the cheapest budget reaching 90%. Show the score
   step crossing 12, or a failure example. Plot E13's fold-specific results
   separately. Its rule differs from this global sweep.
4. Rerun the search dropping each block in turn, including Leymebamba, with
   at most ten of 21 control slots. Treat these as sensitivity checks. Stop
   after these settings. One feasibility question over an exhaustive finite
   grid, no statistical tests or population intervals on these dependent edits.
   Withdraw on leakage into the rankings, a broken seal, baseline drift or
   disagreement with the raw recount. Record any deviations in the study.

After the standard build, run `python scripts/reading_repair.py freeze`,
`python scripts/score_cutoffs.py` and `python experiments/check_score_cutoffs.py`.
The same agent scores the results and checks them by rebuilding the raw S01
rankings and counting how many control scores equal or exceed each hit.
