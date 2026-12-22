# Researching khipus

We ask which features of one khipu can predict independently verifiable information about another. We also study how cataloguing choices affect the evidence. Well-tested negative results and documented corrections are valuable contributions.

## Start here

1. Read the [README](README.md), [research log](LOG.md), [source ledger](SOURCES.md), [open questions](theories/current/README.md), [challenges to past claims](theories/failed/README.md) and [review history](DISCOVERY_REVIEWS.md). For autonomous research use the [bundled autoresearch skill](.agents/skills/autoresearch/SKILL.md).
2. Check the current branch, HEAD, working tree and relevant open PRs when a remote exists. Choose one question per branch. Identify the person responsible, the agents involved and their contributions. Only publish, submit data, open a PR or merge when the user has authorized the corresponding action. For authorized submissions, follow the [fork, title and PR instructions](CONTRIBUTING.md#opening-a-pull-request).
3. Find the closest earlier attempt in the catalogue and with `python scripts/find.py`. Check the original publication and its version. Distinguish a borrowed method, a reproduction, an extension, a test on new observations and a new conjecture.

## Before opening the answers

4. Preserve a [plan](experiments/PLAN.md) in a separate first commit or a dated local record with a checksum. For a research PR, [register the experiment](CONTRIBUTING.md#registering-an-experiment) and commit the plan and frozen forecast before the results. List objects already inspected and answers already read. Recounting them remains exploratory. Keep the original plan intact and record deviations separately.
5. Define the unit of analysis. Knots belong to cords, cords to groups, and groups to physical objects. Objects may belong to a related family or archive. Keep editions, drawings, alternate descriptions, fragments and suspected duplicates together within one split. Prevent leakage from filenames, notes and later editions. Withhold entire families or archives when testing transfer. State when independent observations are unavailable.

## Evidence and limitations

6. Retain original values, preservation state, missingness reasons, disputed readings and exclusion counts. A blank, a recorded zero, a knot of unknown value and a broken cord mean different things. Interpret administrative records within their historical and community context. A claim about the direction of information flow, units or word meaning needs external evidence.
7. Compare with a strong simple alternative. When relevant, preserve group structure, magnitude distributions, recorder and damage patterns in the controls. Repeat the entire search on null data. Report all attempted settings, multiple-testing adjustments, denominators, abstentions, errors, uncertainty by independent group and counterexamples.
8. Check the main result a second way from the original records. Include commands, aggregates, limitations and a condition for withdrawing the claim. A second calculation verifies arithmetic. Independent replication requires new observations. Check source terms before sharing datasets, third-party text or correspondence. Respect Andean knowledge holders and protect culturally sensitive information.

Update the log, source ledger, relevant study page, review history and any affected README claims. When a milestone changes or is withdrawn, edit `assets/progress.json` and run `python scripts/progress.py`. Follow [the contribution checks](CONTRIBUTING.md). Leave the question open if the evidence cannot resolve it.
