# Contributing to Khipu Research

Start with [AGENTS.md](AGENTS.md). Give each paper or computational project a stable ID in the [catalogue](catalog/README.md). For new work, reserve a T number in the [research log](LOG.md) and an E number in the [experiment index](experiments/README.md). Use one branch and one PR per question, for example `research/t01-corrections`. A reproducible counterexample is a useful result.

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
