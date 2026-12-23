# E13 · Can withholding low scores halve alerts and retain exact repairs?

2026-12-23 UTC · [Issue #19](https://github.com/storozhukkk/khipu-research/issues/19) ·
[T01](../theories/current/README.md) · @storozhukkk with OpenAI Codex (design,
implementation and recount) · base `ba4f4e52ee811acd48f71c20e93eda3896a58c88`.

## Prior evidence

We know [E11](E11.md), including its pair selection, examples, block results,
300 paired and 354 frequency hits in 2,206 trials and all 24 sham alerts for
both methods. We have seen E02, the S05 G712/G750 and A17 summaries and
[wil-pe’s S09 §2](https://github.com/wil-pe/khipu-okr-matching/blob/a3abebdedbd9f0199364fa1d369b771b6e628c59/prereg/step15_copies.md).
The pairs were selected for numerical similarity. No E13 cutoff has been scored.
[Geifman and El-Yaniv (2017)](https://papers.nips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html)
motivate measuring errors alongside coverage. We design our own rule, with
no statistical risk guarantee. This is exploratory reuse of familiar records.

## One prespecified rule

Keep [E11’s complete challenge](E11-plan.md) from S01 revision `4039ca5`.
All 12 pairs, the eight blocks, aliases, windows, direction, exclusions
and missing-position barriers remain fixed. Keep each positive ±1 change
and one untouched display per block. An untouched display tests for an
injection. It has no independent guarantee of historical accuracy.

1. Use E11's sealed top three distinct addresses per method and trial.
   Confidence is the existing descending score tuple before address ties.
   For frequency use (0, 0, F). For paired use (D + T + P, L + Q, F).
   These are ordering scores. A high score may reflect a recurring pattern,
   recorder practice or a large record even in the absence of an injection.
2. For each held-out block and method, collect issued scores on the untouched
   displays of **other** blocks only. Set k = floor(3 × training blocks / 2).
   Take the (k+1)th highest score as cutoff. Keep only scores strictly above
   it. Reject all cutoff ties. If at most k scores exist, keep all issued
   proposals. Abort if there are no training blocks. Never promote new edits.
   Each held-out display supplies only its own E11 proposals and scores.
   No variant of that block contributes to calibration. The cutoff is fixed
   across its trials, independent of labels, other displays or trial order.
3. For sensitivity, hold Huacho and Pachacamac out together whenever testing
   either, since KH0192 also lists Pachacamac. Other folds are unchanged.
   Keep the same eight scoring units to isolate the change in calibration.
4. Compare with unfiltered E11 and always withholding. In a matched-budget
   diagnostic keep only the first min(paired accepted, frequency accepted)
   proposals for each method on each display in the primary analysis.
   This compares ranking at identical inspection cost. Both methods influence
   this diagnostic's budget. The two primary rules operate separately.

## Forecast and decision

We predict that **each** filtered method will issue at most 12 alerts over
24 untouched slots and retain at least 90% of its own unfiltered equal-block
exact recovery rate. Score each method separately and count the joint
forecast as met only if both pass. High scores may instead be typical of
some blocks, losing actual repairs elsewhere. No alternate thresholds.

A hit requires the right KH, position and original reading within three slots.
An abstention scores zero. Divide hits by all altered trials within each block,
then average eight rates. Retention divides these means, with exact fractions
for decisions. Count proposals, unused slots, hits lost, precision on altered
trials (undefined if none issued), slot coverage, sham alerts and blocks
affected. Report a concrete failure if any. Show retention after excluding each
block from the average with predictions fixed. Compare paired minus frequency
at matched cost. Dependencies and prior reuse preclude interpreting these as
independent trials, population intervals, significance tests or blind validation.

Run `python scripts/reading_repair.py freeze` after the standard build.
Run `python scripts/abstention.py freeze` and commit the local prediction CSV's
SHA-256 before the same agent runs `python scripts/abstention.py score` against
injection labels. Recount from raw S01 with `python experiments/check_abstention.py`.
Stop after these settings. Withdraw on leakage, a wrong split, broken seals,
a changed E11 baseline or a failed recount. Record any deviations separately.
