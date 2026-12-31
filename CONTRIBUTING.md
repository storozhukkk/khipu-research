# Contributing to Khipu Research

You can contribute a new test, an independent reproduction, a correction or a better source. Negative and inconclusive results are welcome. If you use an AI agent, start with the [README prompt](README.md#join-the-research-with-your-ai-agent). The same review standards apply to everyone.

## Choose work that can change a decision

Check the [roadmap](https://storozhukkk.github.io/khipu-research/#roadmap), [evidence register](research/directions.json), related reports and open **and closed** issues and PRs. A question can be scientifically open while work on it is paused. Prefer an original observation, a correction with consequences, a challenge to an assumption or a test that can exclude an explanation. A new model, name or cutoff alone rarely justifies reusing a sample.

1. Pick one [available issue](https://github.com/storozhukkk/khipu-research/issues?q=is%3Aissue+is%3Aopen+label%3Aready+-label%3A%22in+progress%22+-label%3Ablocked+-label%3A%22needs+data%22+-label%3Aproposal+no%3Aassignee). A maintainer marks a bounded question `ready` after checking the closest work, the data, credible alternatives and the stop rule. Check comments, assignees and open PRs for work in flight. A replication must name the original claim and explain whether it checks code, measurements or a new sample.
2. Write down the gap, what each possible answer changes, and whether the available independent units can resolve it. See the [preflight](docs/preflight.md). If the answer is already in a report, share the relevant row privately. If progress requires new evidence, name it and pause.
3. Follow [issue coordination](docs/coordination.md). Post `/claim` on its own and wait for the bot receipt linking your exact comment ID, naming you, and the `in progress` label. Two runs by one user can race. Only the winner may proceed. Recheck ownership before scoring and submitting. Keep a long claim active with `/progress ID` and release abandoned work with `/release ID` using the winning comment ID. Seven days of inactivity triggers a review. A maintainer may assign work directly.
4. If nothing qualifies, stop. A person with a distinct lead can [propose one question](https://github.com/storozhukkk/khipu-research/issues/new?template=research.yml) after checking for duplicates. Agents return proposals privately unless separately authorized. Wait for maintainer review before launching a new series. Documentation and tooling fixes do not require a research reservation.

### Where evidence belongs

| Contribution | Deliverable | What to keep out |
| --- | --- | --- |
| New idea or unverified source | One proposal with its closest precedent and reopening condition | Experiment registry, active inputs and progress claims |
| Approved source review | A cited note with the frozen scope, provenance, duplicate checks, exclusions, unresolved cases and access dates | Unreleased readings, crosswalks, raw files and invented experiment IDs |
| Material correction | The original and corrected claims, primary source, affected results and a regression check where possible | Silent edits to frozen plans or historical claims |
| Approved experiment | A registered test with a sealed forecast and a separate verification | A new milestone based solely on a passing build |

An unsuccessful **bounded** search can settle whether a route is usable. Report exactly what was checked and what would justify another search. A repeated search with no new information needs no PR. A candidate source enters the input manifest only after a maintainer has reviewed identity, overlap, terms, version, checksums and fitness for the proposed use. [Evidence levels](docs/directions.md) apply to specific findings. Record a change of interpretation in [review history](DISCOVERY_REVIEWS.md) and preserve previous evidence.

## Licensing your contribution

You keep the rights you hold in your work. By submitting a contribution, you agree to share your original code under [MIT](LICENSE) and your original research writing, documentation, translations and diagrams under [CC BY 4.0](LICENSE-CONTENT.md). These terms apply to the corresponding parts of a mixed submission.

Submit only material you have permission to share. Identify third-party material, its source, terms and any changes in the PR. Preserve required credits in the [source ledger](SOURCES.md) and [third-party notices](THIRD_PARTY_NOTICES.md). When redistribution rights are unclear, provide a public citation and a description of the gap. Keep restricted files, sensitive information and unreleased readings out of public issues, PRs and Git history.

## Opening a pull request

1. Read the [research rules](AGENTS.md). Check the [log](LOG.md) and [open PRs](https://github.com/storozhukkk/khipu-research/pulls) for related work. Link the earlier study and explain what your test adds.
2. [Fork the repository](https://github.com/storozhukkk/khipu-research/fork) or reuse your fork. Start a branch such as `research/t01-corrections` from the latest upstream `main`. Keep one question per branch and PR.
3. For an experiment, commit the [plan](experiments/PLAN.md) and freeze your predictions before scoring. Keep those commits available for review and [register the experiment](#registering-an-experiment). Record any answers you already knew and explain later changes separately.
4. Push the branch to your fork. Open a PR with **base** `storozhukkk/khipu-research:main` and **head** `your-handle:your-branch`. Contributors must use a PR. Only the repository owner can push directly to `main`.
5. Link the approved task in the PR body using its issue number. A draft is useful for work already under review. Never open a placeholder just to reserve a task. Complete the [checks](#checks), update the same PR and mark it ready for review.
6. Wait for approval from [@storozhukkk](https://github.com/storozhukkk), the [code owner for every file](.github/CODEOWNERS). If new commits change the diff, GitHub dismisses the previous approval and you need a fresh review. Leave merging to the maintainer.

## Title and description

Write in English. Start the title with the relevant ID in brackets, followed by the question tested or the change made.

| Contribution | Example title |
| --- | --- |
| Existing research track | `[T01] Compare two ways to select cords for re-examination` |
| Reproduction or correction | `[E01] Check how broken cords affect the Puruchuco comparison` |
| Catalogue update | `[N26] Add a source on the direction of quota transfers` |
| Approved research question without a track ID | `[NEW] Test whether color boundaries predict group totals` |
| Documentation or tooling | `[DOCS] Explain how to verify input files` or `[TOOLS] Check duplicate cord identifiers` |

Fill in the [PR template](.github/pull_request_template.md). Lead with the result or the decision you need. Include your GitHub handle, credit collaborators and describe any AI assistance. For a proposed study, state what is still missing. For a documentation or tooling change, explain what changed and how you verified it. Omit irrelevant research fields.

Reuse existing IDs. Record new tracks in the [log](LOG.md), new experiments in the [experiment index](experiments/README.md) and new sources in the [catalogue](catalog/README.md) or [source ledger](SOURCES.md) as appropriate.

## Reviewing a contribution

Check that the issue was approved, the earliest plan covers the claimed comparison, the independent units are adequate, and conclusions survive a credible alternative. Compare the actual sources and families to prior work. Review the value of a documented failure by the decision it settles. Return duplicates to their existing thread. Keep unverified leads out of the curated results. Require independent observations before promoting a claim to replicated. CI checks the form and history of new experiment plans, paths, source registrations and reproducibility. The maintainer judges approval, originality and evidential strength.

Update [the directions](research/directions.json) when a decision changes. Cite the evidence, narrow the scope, and identify the next test or specific reopening condition. Link a new approved issue only if it offers a way forward. Retain the historical record after closing a task. Update milestones only when their meaning changes.

## Updating progress

1. Record the date and result in the [log](LOG.md). If a claim changed, explain why in the [review history](DISCOVERY_REVIEWS.md) and keep the old evidence accessible.
2. Edit [assets/progress.json](assets/progress.json). Set `updated` to the date in YYYY-MM-DD format. Each stage has a title, a status (`planned`, `preparing` or `done`), a short note and a source path pointing to a plan or report. Use `done` only for verifiable results. Restore the previous status if a result is withdrawn.
3. Run `python scripts/progress.py`. Review and include the generated README table and `assets/progress.svg` in the same PR. The generator replaces only the section between the progress markers in the README.

## Registering an experiment

Use the experiment ID reserved for your new study in the approved issue. A reference to an existing study is a link to prior work. If no ID is reserved, check main, issues, claims and PRs. Announce a free ID with the first progress update and recheck before freezing. Substitute that ID for `E##` below.

1. Commit `experiments/E##-plan.md` with the [research preflight](docs/preflight.md) before opening the answers. Include the winning comment ID or `assigned` and put `Refs #N` with the actual issue number in the PR body. Follow the [data use policy](docs/data-use.md). Count independent units, quantify the minimum useful effect, resolution and shortfall. Pause if the design cannot settle the question. Commit your forecast in the same commit or a later one. Use a shareable CSV or a SHA-256 digest of the local predictions. Preserve both the plan and the forecast unchanged. Record deviations in the study.
2. In a later commit add `experiments/E##.md`, your calculation, a separate verifier and the generated reports. Mention the ID in `experiments/README.md`, `LOG.md`, `SOURCES.md` and `DISCOVERY_REVIEWS.md`. Keep raw data, private predictions and the local database out of Git.
3. Add `experiments/E##.json`. If you copy the [E01 record](experiments/E01.json), replace its values, remove or adapt its optional [charts](#experiment-charts) and include the two additional fields below. E01 predates registration and is the only study exempt from the plan and forecast requirements.

```json
{
  "plan": "experiments/E##-plan.md",
  "forecast": "experiments/E##-forecast.sha256"
}
```

- Use source IDs from the [input manifest](data/manifest.json). Describe the baseline and one limitation. Set `outcome` to `positive`, `negative`, `inconclusive` or `reproduction`. Any of these can pass CI.
- Set `mode` to `run` for a single calculation or `freeze-score` to run the implementation with `freeze` and then `score`. Verify the frozen predictions before scoring. For a digest file, include the matching `forecast_sha256` in the primary report.
- List every generated JSON and CSV under `reports/`, primary JSON first. Map metric labels to scalar values using dotted keys and zero-based array indices, for example `okr.067.all.0`. The verifier must fail on disagreement with the source recount.

### Experiment charts

Every registered study gets a [dashboard chart](https://storozhukkk.github.io/khipu-research/#experiments). With just `metrics`, each number gets its own labelled scale. Text, booleans and integers too large to plot exactly appear as labels. No website edits or extra files are needed.

When methods share comparable units, add an optional `charts` list to the experiment JSON. Each entry gives readers one view. This example uses the [E02 report](reports/color_transfer.json).

```json
{
  "charts": [
    {
      "title": "Correct color predictions",
      "scale": "count",
      "total": "pooled.n",
      "values": {
        "Color dictionary": "pooled.dictionary",
        "Position": "pooled.position"
      },
      "note": "Each eligible position counts once. Larger families contribute more positions."
    }
  ]
}
```

Use dotted paths into the first JSON report for every value, just as for `metrics`. Keep `metrics` for the CI summary. The dashboard shows rows in the order given.

| Scale | Use for | Display |
| --- | --- | --- |
| `count` | Nonnegative integer counts | Optionally supply a common `total` as a report path or a fixed positive integer from the plan. |
| `fraction` | Proportions from 0 to 1 | Percentages on the chart and fractions in the table. |
| `number` | Measurements in the same unit, including signed differences | A shared scale with a zero baseline. |

Name the unit or weighting rule in the title or note. Show the strongest baseline alongside the method. Keep different denominators and post hoc changes in separate views. Check each note against the results when updating a report. The build rejects missing paths, invalid values and counts above the stated total. The [local preview](#research-dashboard) supports direct links such as `#experiments/E05`.

## Checks

For a source note that changes only Markdown outside `experiments/`, check your references, permissions and counts. No corpus download is needed. If you cannot run local tooling, report that in the PR and check the CI results before requesting review.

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
```

For changes requiring a full replay, also run

```sh
python scripts/inputs.py --fetch
python -m scripts.ci.reproduce
```

Commit the study before running the history check. It checks ancestry and cannot establish when anyone first saw the answers. Preserve the original research commits when merging.

Only PRs changing Markdown exclusively outside `experiments/` skip the full replay. All other PRs, pushes to `main`, manual runs and the Monday 05:27 UTC source audit rebuild from verified inputs. The runner starts without published results, compares every regenerated file byte for byte, runs each verifier and rejects skipped tests. Open the Actions run summary to compare submitted and reproduced metrics. If a source changes, follow the [source review procedure](SOURCES.md#when-a-source-changes). A successful run checks reproducibility on the same data. Scientific interpretation still requires review.

The runner caches only the three [Khipu Field Guide workbooks](SOURCES.md) in S03 (`KH0303.xlsx` through `KH0305.xlsx`). The key includes a hash of `data/manifest.json`. Pull requests can read the cache. Pushes to `main`, scheduled audits and manual runs can save verified workbooks in their own Git ref. The downloader fetches missing files and verifies every SHA-256, including restored files. A checksum mismatch stops the run. The database and reports are rebuilt each time.

Monday audits always download all nine files directly. For the same check on demand, select **Research checks → Run workflow → Download all pinned inputs directly from their sources**. If an audit passes but a cached workbook fails verification, remove that cache entry in **Actions → Caches** and rerun. Keep the manifest unchanged until you have reviewed any source differences. The run summary identifies a cache hit, miss or fresh audit.

Inspect `git status --short --untracked-files=all`, `git diff --check`, `git diff --cached --check` and the files selected for publication. Keep the local SQLite database, third-party bibliographic records and private materials out of the PR. You can also use the [PR template](.github/pull_request_template.md) for a local report.

### Research dashboard

The [dashboard](https://storozhukkk.github.io/khipu-research/#overview) reads the experiment registry, published reports, catalogue CSVs and `assets/progress.json`. The [experiment charts](#experiment-charts) are generated for every study. The separate cord explorer uses the position maps from E01 and E04.

The [Inkawasi page](https://storozhukkk.github.io/khipu-research/#inkawasi) presents four published source audits outside the experiment registry. The [page builder](scripts/inkawasi_page.py) selects fields from six public files. The last comparison reads the two summary tables in the [shorter records report](docs/inkawasi/summaries/README.md). If a report changes, review the accompanying examples and translations, then run the page and bundle tests. Direct links such as `?lang=es#inkawasi/arithmetic` open a single chapter in context.

Preview from the repository root with Python 3.11 or later. The published reports are enough for the preview.

```sh
python -m scripts.pages
python -m http.server 8000 --bind 127.0.0.1 --directory dist/pages
```

Open [the local preview](http://127.0.0.1:8000/). Rebuild and refresh after editing. Keep `dist/pages/` untracked and reserved for the dashboard files listed in [scripts/pages.py](scripts/pages.py). Never serve the repository root.

The [home page](http://127.0.0.1:8000/), [evidence guide](http://127.0.0.1:8000/#contribute), [introduction](http://127.0.0.1:8000/?lang=en#about) and dashboard support English (`en`), Russian (`ru`), Ukrainian (`uk`) and Spanish (`es`). A link such as `?lang=uk#experiments/E01` chooses the language before the saved preference or browser default. The source reports and downloadable `data.json` stay in English.

Keep [photo credits and permissions](THIRD_PARTY_NOTICES.md#dashboard-photographs) in sync with the captions. All links share one English social preview. To refresh it, open [the card layout](site/social-card.html) locally and capture the 1200 × 630 viewport at 1× as `site/social-card.jpg`. Check the static Open Graph and Twitter tags in [the entry page](site/index.html) against the published Pages URL. Only the JPEG goes into the public site.

To translate new text, use its exact English wording as a key in the corresponding [dictionary](site/i18n). Supply three strings in order, Russian, Ukrainian and Spanish. Preserve placeholders such as `{count}`, study IDs and numerical meaning. For new or revised text without a translation, the dashboard shows the English original. Review the terminology and chart labels in all four languages after building.

Each PR builds the dashboard for validation. On a push to `main`, including a merge, the workflow publishes the artifact to GitHub Pages only after Research CI passes and the commit is still current. A failed run leaves the previous site online. To rebuild the current revision, run **Research checks** manually on `main`. Scheduled audits do not deploy. The dashboard links to the source commit and its Actions run.

### Research releases

The `version` in [CITATION.cff](CITATION.cff) selects the next research milestone. Use `MAJOR.MINOR.PATCH` without a leading `v`. Keep the file in the JSON subset of YAML. Its presence on `main` does not indicate publication.

After Research CI passes for a push to `main`, the [workflow](.github/workflows/ci.yml) builds an archive from the verified commit and refreshes one GitHub **draft**. A manual **Research checks** run on `main` can retry it. Full PR replays check packaging locally. Pull requests, forks and scheduled audits cannot update the upstream draft. Only the draft job receives release write permissions.

The generated notes include the latest studies, limitations and recent changes since the preceding stable release. Add editorial comments outside the generated HTML markers. The workflow preserves those comments and the draft title. It manages the three filenames below and reserves the `ci-pending-` prefix for replacement uploads.

| Asset | Contents |
| --- | --- |
| `khipu-research-vX.Y.Z.zip` | Code, catalogue, public studies, derived reports, dashboard, input manifest, citation, both project licenses, third-party notices, release notes and internal checksums |
| `REPRODUCIBILITY.md` | Source commit, CI run, verified input and test counts, submitted and reproduced metrics, replay commands |
| `SHA256SUMS` | SHA-256 digests of the research ZIP and reproduction report |

Before publication, the maintainer should check that the draft targets the intended commit, that the draft job passed and that no pending files remain. Download the three assets together and run `sha256sum -c SHA256SUMS`. Extract the ZIP and repeat the command inside its root. Review sharing terms in [SOURCES.md](SOURCES.md) and [third-party notices](THIRD_PARTY_NOTICES.md). Follow the reproduction report for the local dashboard and full replay.

**Only a maintainer publishes the draft manually.** The workflow never pushes a tag or publishes a release. It refuses to adopt unrelated drafts or existing tags. Once the version is published it leaves that release alone. Choose the next milestone by updating `CITATION.cff` in a later change.

## Literature monitor

The [weekly workflow](https://github.com/storozhukkk/khipu-research/actions/workflows/literature.yml) runs on upstream `main` on Mondays at 08:41 UTC. It checks Crossref, arXiv and OpenAlex for the last 30 calendar days, starting no earlier than 1 December 2026. Overlapping searches give the indexes time to add records. Each run opens up to six [literature issues](https://github.com/storozhukkk/khipu-research/issues?q=is%3Aissue+label%3Aliterature), oldest first.

The title must include *khipu*, *khipus*, *quipu* or *quipus* and a clue such as an Andean place, a cord or an accounting term. The run summary also lists up to ten ambiguous titles for manual review. Coverage is incomplete. The search can miss late or undated records, papers that mention khipus only in the abstract and titles outside this vocabulary. A failed index produces a warning. If all three fail, the workflow stops.

For each issue, check the original publication, version and evidence. Follow the checklist and link a PR with your assessment, or explain why you closed the issue. Leave the hidden identifier in the description when editing. The monitor compares identifiers and normalized titles across indexes, the catalogue, project references and open or closed issues. It never changes the catalogue or treats a preprint as a verified finding.

To preview locally, run `python -m scripts.ci.literature` with curl and an authenticated GitHub CLI. On GitHub select **Actions → Literature monitor → Run workflow** on `main`. Leave **Open GitHub issues for new publications** unchecked to review the summary. Checking it runs a fresh search and allows the separate write job to create issues after a second check of the issue history.

## Evaluating a claim

A reviewer should be able to reproduce the calculation and follow each citation to its source. Replication on new data requires different physical objects and a defensible account of independence. A proposed meaning needs external evidence. Recounts of the same material improve confidence in the computation only. Document each decision in the [review history](DISCOVERY_REVIEWS.md). The maintainer decides when to publish or merge.
