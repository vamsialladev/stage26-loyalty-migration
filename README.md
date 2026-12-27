# Loyalty migration: when may the new service take over?

> Published copy of a private working repository: Stage 26 only. The history of the working repository is not included.

A new Java 21 service should take over loyalty points from an old Java 8 one. When may it? **When both give the same answer for every record, one group of members at a time.** This repository has both services, and a release gate that compares every answer.

Meridian Global Group is fictional, all data is synthetic and every role is simulated. Nothing here is employment history, and nothing is deployed.

**Neither service calls an AI model.** An AI model wrote both of them.

**Demo video:** [watch it on the case study page](https://vamsialla.com/projects/loyalty-migration.html#demo) (AI-narrated, with captions and a transcript). To click through the steps yourself, use the [offline walkthrough](docs/stages/26/WALKTHROUGH.md).

**Live app:** not hosted. The app is a local demo, and two commands start it, with nothing to install. See [Run locally](#run-locally). The read-only [Results Explorer is live](https://stage26-loyalty-migration-explorer.streamlit.app/) (free hosting: may take about 30 seconds to wake). Its code is in [`explorer/`](explorer/).

**Case study:** [vamsialla.com/projects/loyalty-migration.html](https://vamsialla.com/projects/loyalty-migration.html)

![Decision page: move in two waves, approve the first only.](docs/stages/26/screenshots/decision.png)

## At a glance

| | |
|---|---|
| Recommendation | Move members in two waves. Approve the first wave only. The simulated CTO has not decided yet |
| Same answers | 120 of 120 fixed records, and 50 of 50 more whose answers an AI model had worked out from the rules, compared one by one (synthetic · measured) |
| Why a service's own totals are not enough | a planted rounding mistake changed 14 of 120 answers, and each service still agreed with its own totals. The gate named all 14 (synthetic · measured) |
| Worth | not known. The move costs $328,846 of engineer time and must save $109,615 a year to pay back in 3 years (synthetic · projected) |
| Built with | Java 8. Java 21, Spring Boot and PostgreSQL. Python standard library and SQLite for the gate and the app |
| AI used | none in the services. An AI model wrote both of them. No claim is made about developer speed |
| Outside cost | $0 |
| Tests | 273 in Python: 186 unit, 9 contract, 39 integration, 9 browser with accessibility checks, 4 for the Results Explorer page, and 26 that run the two loyalty services. 290 more in Java, 82 for the old service and 208 for the new one (`reports/stage-26/java_tests.json`) |
| CI | nine jobs on every push: lint, tests and audit on Python 3.11 and 3.12, rebuild of the saved results, browser, Results Explorer, both loyalty services, container, links, secret scan |
| Status | built and tested on one computer. No independent person has reviewed it. All rights reserved: you may read and fork it on GitHub. See [`LICENSE`](LICENSE) |

Built AI-assisted: an AI coding assistant (Claude Code) wrote the code, tests and documents from my brief. I approved the plan and the loyalty rules before the build, and I reviewed and approved the [14 design decisions](docs/DECISIONS.md) on 2026-12-26.

## Problem

A fictional chain of general stores keeps its loyalty points in an old batch job.

- **A new service is easy to write and hard to trust.** Half a point, a refund that arrives before its purchase, the same record sent twice: if one rule differs, some members have the wrong points.
- **The usual check misses it.** A service can agree with its own totals and still be wrong.
- **One cutover has no small way back.** One mistake reaches every member.

## What it does

1. **Runs two real services.** The old one on Java 8, the new one on Java 21 with PostgreSQL. Two AI sessions wrote them from the same two pages and input files, without seeing each other's code. Both saw the expected totals of the 120 records, and no answer for a single one.
2. **Compares every answer.** The same records go through both. One difference stops the release and is named, with the member and both answers.
3. **Breaks things on purpose:** five planted mistakes, a sixth planted change that an AI model wrote, crashes, eight senders at once, a failed database change.
4. **Moves a group of members, and moves it back,** with a crash in between.
5. **Leaves the decision to a person.** The one who recommends a release cannot approve it.

![Release page: both services agree with themselves, and 14 records have two answers.](docs/stages/26/screenshots/stopped.png)

The screenshots come from the working repository, where the notice at the top also links to another project.

Start with the [one-page decision](docs/stages/26/DECISION_MEMO.md). Then read the [architecture review](docs/stages/26/ARCHITECTURE.md),
[contract suite](docs/stages/26/CONTRACT_SUITE.md), [business case](docs/stages/26/BUSINESS_CASE.md) and [your first day](docs/stages/26/ONBOARDING.md).

## Architecture

```mermaid
flowchart LR
  F["Store records"] --> O["Old service, Java 8"]
  F --> N["New service, Java 21"]
  O --> G{"Same answers?"}
  N --> G
  G -->|no| S["Stopped, records named"]
  G -->|yes| C["CTO approves"]
```

| Folder | What it holds |
|---|---|
| [`loyalty/legacy`](loyalty/legacy/README.md), [`loyalty/modern`](loyalty/modern/README.md) | the two services |
| [`loyalty/contract`](loyalty/contract) | the fixed records and the saved answers |
| [`meridian/`](meridian) | the gate, the runner, and the local app that shows a saved run |

This is one stage of a larger portfolio, and "stage 26" in file names means this migration. The capacity plan is the file that stage 25, a workforce planner, exports.
It is synthetic and rests on assumptions. One loyalty case comes from the synthetic export of stage 28, a stage about daily operations that is not published. Only that one file of it is here. Stage 30 will read the export.

More: [diagrams and rules](docs/stages/26/ARCHITECTURE.md), [API contract](docs/API_CONTRACT.md), [decisions and reasons](docs/DECISIONS.md), [security](SECURITY.md).

## Results

Every figure comes from a file in [`reports/stage-26/`](reports/stage-26/). "Projected" means calculated from assumptions.

**Both services, one saved run** (synthetic · measured, [`contract_run.json`](reports/stage-26/contract_run.json)):

| | Old service | New service | With the planted rounding mistake |
|---|---|---|---|
| Posted | 79 | 79 | 80 |
| Ignored as repeats | 8 | 8 | 8 |
| Rejected | 33 | 33 | 32 |
| Records with another answer than the old service | | 0 of 120 | 14 of 120 |
| Agrees with its own totals | yes | yes | **yes** |

- **Checks:** 150 of 150 passed. 15 of them only say that a part of the run finished ([`acceptance.json`](reports/stage-26/acceptance.json)). **Planted faults:** 5 of 5 stopped, and so was a sixth planted change, written by an AI model.
- **Way back:** 2 of 12 members moved, the new service crashed in the middle of a batch, and they moved back. The old service's state then matched, to the byte, one that never moved anybody.
- **Expiry:** 24 calendar months, not 730 days. Two records tell the two apart, and both services got them right.

**What the move must save each year** (synthetic · projected, [`business_case.json`](reports/stage-26/business_case.json)):

| Effort | Engineer time | To pay back in 2 years | In 3 years | In 5 years |
|---|---|---|---|---|
| 20% less, 72 weeks | $263,077 | $131,538 | $87,692 | $52,615 |
| As planned, 90 weeks | $328,846 | $164,423 | $109,615 | $65,769 |
| 20% more, 108 weeks | $394,615 | $197,308 | $131,538 | $78,923 |

**Not measured yet:** what the old service costs a year, speed, and whether AI made the work faster.

## Design at scale

This section is a plan. The code runs on one computer.

**Model choice.** None. Loyalty points are exact arithmetic with one right answer, so a model would add cost, delay and a chance of being wrong. An AI model wrote the code, and the gate checks that code like any other.

**Personal data and separate customers.** The records hold made-up member numbers and no names. A real program would need its own encrypted store and keys for each company, and real sign-in instead of the demo personas.

**From 10,000 to 1 million users.** Only 170 records and 12 members were tried, so no speed is claimed. The new service posts one batch at a time, and that is the first limit.

| Members | What changes |
|---|---|
| 10,000 | one database server with a copy, and a queue for batches |
| 100,000 | a split by member, with one writer for each part ([how](docs/stages/26/ARCHITECTURE.md#how-it-scales)) |
| 1 million | regional databases and an archive for old entries |

**Monitoring and catching wrong answers.** There is no model to hallucinate. The risk is a wrong rule, so both services get the same records every day while both run, and one difference stops the next wave.
Nothing alerts anyone today. [Operations](docs/stages/26/OPERATIONS.md) lists what to watch.

**When it breaks.** A crash in the middle of a batch leaves nothing half done, and the same batch can be sent again. If the member directory does not answer, the whole batch waits. A failed database change leaves the earlier version working. Each of these has a test.
If the new service gives a wrong answer, the plan is that people give that group of members back to the old one. The way back was tried after a crash, not after a wrong answer.

## Run locally

You need Python 3.11 or newer. The demo works offline and needs no install and no Java. It shows a saved run of the two services. From this folder:

```
python -m meridian demo         rebuild the results from the saved run
python -m meridian serve        open http://localhost:8026/modernization
```

The [walkthrough](docs/stages/26/WALKTHROUGH.md) takes about eight minutes. To run both services yourself you need Docker and 15 GB of free disk space:

```
python -m meridian contract
```

To run the tests as well, set up the tools:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS or Linux)
python -m pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `python -m meridian test` | runs the tests. Those that start the services are skipped without Docker |
| `python -m meridian scenarios` | runs scenarios 16 a planted wrong change that an AI model wrote, 17 a file of an acquired company in euros, 18 a request to switch the old service off |
| `python -m meridian export` | writes the read-only snapshot to `dist/snapshot-26`, after a scan for private text |
| `python -m meridian reset` | deletes the synthetic database and this project's containers and networks, and refuses any other database file |

The browser tests also need:

```
python -m pip install -e ".[browser]"
python -m playwright install chromium
npm install --prefix . --no-save axe-core@4.14.1
```

Keep `--prefix .`: without it, npm may change packages in a parent folder.

To open the Results Explorer on your computer, in its own environment so the app stays free of dependencies:

```
python -m pip install -r explorer/requirements.txt
python -m streamlit run explorer/streamlit_app.py
```

It reads the saved files in `reports/stage-26/` and `exports/stage-26/`. It calls no model and saves nothing. A test fails if a figure on it differs from the saved report.

With Docker, `docker build -t loyalty-migration .` and `docker run --rm loyalty-migration` rebuild the results. That container does not serve the app and does not hold the two services.

## Limitations

- The same AI model wrote both services and the gate, and worked out the 50 extra records, in separate sessions. They could share a mistake.
- 170 records and 12 made-up members say nothing about speed or size.
- The old service was written for this project. "Old" is a role in the story.
- The member directory and the event broker are mocks, and the services have no sign-in.
- The 46 libraries of the new service were scanned once, on 2026-12-26: no published flaw ([`library_scan.json`](reports/stage-26/library_scan.json)). A new flaw can appear any day, and nothing scans them again by itself.
- Crash and reconnect tests depend on timing. On a heavily loaded computer, one of them can fail: the one that brings the database back did so once. It passed on GitHub and when the tests ran alone.
- The weeks, wages and capacity plans are assumptions.
- Personas are not sign-in. Do not put this on a network.
- The pages were tested in Chromium only. No screen-reader user has tested them.
- You can read this code, but it has no open-source licence ([`LICENSE`](LICENSE)). Please ask before reusing any of it.

Other work in this portfolio: [vamsialla.com/projects.html](https://vamsialla.com/projects.html).
