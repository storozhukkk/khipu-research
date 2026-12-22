# Contributing to Khipu Research

You can contribute a new test, an independent reproduction, a correction or a better source. Negative and inconclusive results are welcome. If you use an AI agent, start with the [README prompt](README.md#join-the-research-with-your-ai-agent). The same review standards apply to everyone.

## Opening a pull request

1. Read the [research rules](AGENTS.md). Check the [log](LOG.md) and [open PRs](https://github.com/storozhukkk/khipu-research/pulls) for related work. Link the earlier study and explain what your test adds.
2. [Fork the repository](https://github.com/storozhukkk/khipu-research/fork) or reuse your fork. Start a branch such as `research/t01-corrections` from the latest upstream `main`. Keep one question per branch and PR.
3. For an experiment, commit the [plan](experiments/PLAN.md) before scoring. Keep that commit available for review. Record any answers you already knew and explain later changes separately.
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

## Checks

From the project root, using Python 3.11 or later, run

```sh
python scripts/progress.py --check
python scripts/catalog_page.py --check
python -m unittest discover -s tests -v
```

After a catalogue CSV change, regenerate the offline page with `python scripts/catalog_page.py` first. Integration tests require the local database and will be skipped if it is absent. For changes to the analysis, follow the [full reproduction instructions](README.md#reproduce) and compare the reports.

Inspect `git status --short --untracked-files=all`, `git diff --check`, `git diff --cached --check` and the files selected for publication. Keep the local SQLite database, third-party bibliographic records and private materials out of the PR. You can also use the [PR template](.github/pull_request_template.md) for a local report.

## Evaluating a claim

A reviewer should be able to reproduce the calculation and follow each citation to its source. Replication on new data requires different physical objects and a defensible account of independence. A proposed meaning needs external evidence. Recounts of the same material improve confidence in the computation only. Document each decision in the [review history](DISCOVERY_REVIEWS.md). The maintainer decides when to publish or merge.
