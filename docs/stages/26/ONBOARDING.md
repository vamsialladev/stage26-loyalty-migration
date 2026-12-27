# Your first day with the loyalty services

Goal: run both services, see them agree, break one, and see the gate stop it. You need only this page. Fictional company, synthetic data.

## You need

- Docker, Python 3.11 or newer, and Git. **No Java and no Maven on your computer.**
- 15 GB of free disk space. The program refuses to build with less.
- The internet, the first time only: images and Java libraries are fetched.

## Run it

```
python -m meridian setup --services     checks Docker and disk space, and builds both services
python -m meridian contract             runs both, compares them, plants the faults and saves the run
python -m meridian demo                 rebuilds the results
python -m meridian serve                then open http://localhost:8026/modernization
python -m meridian reset                removes the synthetic database and what this stage started in Docker
```

Without Docker, skip the first two. `demo` then shows the saved run.

## Words you will meet

| Word | Meaning |
|---|---|
| Posting | One change of a member's points |
| Repeat | The same record sent again. It is ignored |
| Conflict | The same ID with other content. It is rejected |
| Early reversal | A reversal that arrives before the record it reverses. It waits until the end of the batch |
| Reconciliation | A service agrees with itself |
| Parity | Both services agree with each other |
| Gate | The program that compares and stops |
| Wave | A group of members that moves together |

## Find your way

| You look for | It is in |
|---|---|
| The rules | [BUSINESS_SPEC.md](BUSINESS_SPEC.md) |
| Files, addresses and error codes | [SERVICE_CONTRACT.md](SERVICE_CONTRACT.md) |
| The two services | [`loyalty/legacy`](../../../loyalty/legacy/README.md), [`loyalty/modern`](../../../loyalty/modern/README.md) |
| The records and the saved answers | [`loyalty/contract`](../../../loyalty/contract) |
| The gate | [`s26_gate.py`](../../../meridian/stages/s26_gate.py) |
| The whole run | [`s26_contract.py`](../../../meridian/stages/s26_contract.py) |

## Make a first change

1. Change one rule in the new service only, for example the points of Level 2.
2. Run `python -m meridian contract`. It says how many records have two answers and saves nothing.
3. Read the names of the failed checks. Then undo your change and run it again.

A real rule change starts with the rules and never with the code: see [Operations](OPERATIONS.md#changing-a-rule).

## When it does not work

| What you see | Cause | Do this |
|---|---|---|
| `Docker does not answer` | Docker is not running | Start it |
| `only … GB free` | Too little disk space | Free some space. Nothing is deleted for you |
| The new service starts slowly | The computer is busy | Wait. The program allows three minutes |
| `The saved contract run is out of date` | The code changed after the last run | Run `python -m meridian contract` |

## Before you ask for a review

- All tests pass, the gate too.
- No saved answer was edited.
- The pull request says where AI was used. See the [coding standards](AI_CODING_STANDARDS.md).

**Who decides (simulated):** the rules, the loyalty business owner. A release, the CTO. The service, the Head of Platform.
