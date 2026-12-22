# Contributing to Khipu Research

You can contribute a new test, an independent reproduction, a correction or a better source. Negative and inconclusive results are welcome. If you use an AI agent, start with the [README prompt](README.md#join-the-research-with-your-ai-agent). The same review standards apply to everyone.

## Opening a pull request

1. Read the [research rules](AGENTS.md). Check the [log](LOG.md) and [open PRs](https://github.com/storozhukkk/khipu-research/pulls) for related work. Link the earlier study and explain what your test adds.
2. [Fork the repository](https://github.com/storozhukkk/khipu-research/fork) or reuse your fork. Start a branch such as `research/t01-corrections` from the latest upstream `main`. Keep one question per branch and PR.
3. For an experiment, commit the [plan](experiments/PLAN.md) and freeze your predictions before scoring. Keep those commits available for review and [register the experiment](#registering-an-experiment). Record any answers you already knew and explain later changes separately.
4. Push the branch to your fork. Open a PR with **base** `storozhukkk/khipu-research:main` and **head** `your-handle:your-branch`. Contributors must use a PR. Only the repository owner can push directly to `main`.
5. Use a draft while evidence is missing. Once you have a result, complete the [checks](#checks), update the same PR and mark it ready for review.
6. Wait for approval from [@storozhukkk](https://github.com/storozhukkk), the [code owner for every file](.github/CODEOWNERS). If new commits change the diff, GitHub dismisses the previous approval and you need a fresh review. Leave merging to the maintainer.

## Title and description

Write in English. Start the title with the relevant ID in brackets, followed by the question tested or the change made.

| Contribution | Example title |
| --- | --- |
| Existing research track | `[T01] Compare two ways to select cords for re-examination` |
| Reproduction or correction | `[E01] Check how broken cords affect the Puruchuco comparison` |
| Catalogue update | `[N26] Add a source on the direction of quota transfers` |
| New research question without an ID | `[NEW] Test whether color boundaries predict group totals` |
| Documentation or tooling | `[DOCS] Explain how to verify input files` or `[TOOLS] Check duplicate cord identifiers` |

Fill in the [PR template](.github/pull_request_template.md). Lead with the result or the decision you need. Include your GitHub handle, credit collaborators and describe any AI assistance. For a proposed study, state what is still missing. For a documentation or tooling change, explain what changed and how you verified it. Omit irrelevant research fields.

Reuse existing IDs. Record new tracks in the [log](LOG.md), new experiments in the [experiment index](experiments/README.md) and new sources in the [catalogue](catalog/README.md) or [source ledger](SOURCES.md) as appropriate.

## Updating progress

1. Record the date and result in the [log](LOG.md). If a claim changed, explain why in the [review history](DISCOVERY_REVIEWS.md) and keep the old evidence accessible.
2. Edit [assets/progress.json](assets/progress.json). Set `updated` to the date in YYYY-MM-DD format. Each stage has a title, a status (`planned`, `preparing` or `done`), a short note and a source path pointing to a plan or report. Use `done` only for verifiable results. Restore the previous status if a result is withdrawn.
3. Run `python scripts/progress.py`. Review and include the generated README table and `assets/progress.svg` in the same PR. The generator replaces only the section between the progress markers in the README.

## Registering an experiment

1. Pick an unused ID such as `E05`. Commit `experiments/E05-plan.md` before opening the answers. Commit your forecast in the same commit or a later one. Use a shareable CSV or a SHA-256 digest of the local predictions. Preserve both the plan and the forecast unchanged. Record deviations in the study.
2. In a later commit add `experiments/E05.md`, your calculation, a separate verifier and the generated reports. Mention the ID in `experiments/README.md`, `LOG.md`, `SOURCES.md` and `DISCOVERY_REVIEWS.md`. Keep raw data, private predictions and the local database out of Git.
3. Add `experiments/E05.json`. Copy the [E01 record](experiments/E01.json), replace the values and include the two additional fields below. E01 predates registration and is the only study exempt from the plan and forecast requirements.

```json
{
  "plan": "experiments/E05-plan.md",
  "forecast": "experiments/E05-forecast.sha256"
}
```

- Use source IDs from the [input manifest](data/manifest.json). Describe the baseline and one limitation. Set `outcome` to `positive`, `negative`, `inconclusive` or `reproduction`. Any of these can pass CI.
- Set `mode` to `run` for a single calculation or `freeze-score` to run the implementation with `freeze` and then `score`. Verify the frozen predictions before scoring. For a digest file, include the matching `forecast_sha256` in the primary report.
- List every generated JSON and CSV under `reports/`, primary JSON first. Map metric labels to scalar values using dotted keys and zero-based array indices, for example `okr.067.all.0`. The verifier must fail on disagreement with the source recount.

## Checks

From the project root, using Python 3.11 or later, run

```sh
python scripts/progress.py --check
python scripts/catalog_page.py --check
python -m unittest discover -s tests -v
```

After a catalogue CSV change, regenerate the offline page with `python scripts/catalog_page.py` first. Integration tests require the local database and will be skipped if it is absent. For changes to the analysis, follow the [full reproduction instructions](README.md#reproduce) and compare the reports.

### Research CI

The [workflow](.github/workflows/ci.yml) checks tracked files, CSV and JSON structure, local links, generated pages, Python with Ruff, secrets with Gitleaks, experiment records and PR commit order. Keep individual files below 5 MiB. Use a full Git checkout for history checks. After staging your intended files, run the following from the repository root. Replace `origin/main` with your upstream main reference if you use a fork.

```sh
python scripts/ci/check_files.py
python scripts/ci/validate.py
python scripts/ci/history.py --base origin/main --head HEAD
python scripts/inputs.py --fetch
python -m scripts.ci.reproduce
```

Commit the study before running the history check. It checks ancestry and cannot establish when anyone first saw the answers. Preserve the original research commits when merging.

Only PRs changing Markdown exclusively outside `experiments/` skip the full replay. All other PRs, pushes to `main`, manual runs and the Monday 05:27 UTC source audit rebuild from verified inputs. The runner starts without published results, compares every regenerated file byte for byte, runs each verifier and rejects skipped tests. Open the Actions run summary to compare submitted and reproduced metrics. If a source changes, follow the [source review procedure](SOURCES.md#when-a-source-changes). A successful run checks reproducibility on the same data. Scientific interpretation still requires review.

Inspect `git status --short --untracked-files=all`, `git diff --check`, `git diff --cached --check` and the files selected for publication. Keep the local SQLite database, third-party bibliographic records and private materials out of the PR. You can also use the [PR template](.github/pull_request_template.md) for a local report.

### Research dashboard

The [dashboard](https://storozhukkk.github.io/khipu-research/) reads the experiment registry, published reports, catalogue CSVs and `assets/progress.json`. New registered experiments appear automatically with their selected metrics. The interactive cord comparisons use the specific position maps from E01 and E04. To add another comparison, extend `scripts/pages.py` and `site/app.js` with its units and exclusion rules.

Preview from the repository root with Python 3.11 or later. The published reports are enough for the preview.

```sh
python -m scripts.pages
python -m http.server 8000 --bind 127.0.0.1 --directory dist/pages
```

Open [the local preview](http://127.0.0.1:8000/). Rebuild and refresh after editing. Keep `dist/pages/` untracked and reserved for the four site assets and `data.json`. Never serve the repository root.

Each PR builds the dashboard for validation. On a push to `main`, including a merge, the workflow publishes the artifact to GitHub Pages only after Research CI passes and the commit is still current. A failed run leaves the previous site online. To rebuild the current revision, run **Research checks** manually on `main`. Scheduled audits do not deploy. The dashboard links to the source commit and its Actions run.

## Evaluating a claim

A reviewer should be able to reproduce the calculation and follow each citation to its source. Replication on new data requires different physical objects and a defensible account of independence. A proposed meaning needs external evidence. Recounts of the same material improve confidence in the computation only. Document each decision in the [review history](DISCOVERY_REVIEWS.md). The maintainer decides when to publish or merge.
