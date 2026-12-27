# Contract suite

It shows that the new service gives the same answers as the old one, or it names the records where it does not. Fictional company, synthetic data.

```
python -m meridian contract
```

This needs Docker. It builds both services, runs them for real, and saves the result to [`contract_run.json`](../../../reports/stage-26/contract_run.json) only if every check passed. A saved run belongs to one exact version of the code. If the code changes, `demo` refuses the old run.

## Three questions, because one is not enough

| Check | Question | Why it is not enough alone |
|---|---|---|
| Reconciliation | Does each service agree with itself? | It passes with every planted fault |
| Parity | Do both services agree with each other? | Both could share a mistake |
| Records worked out by hand | Do both agree with the rules? | It covers only the chosen records |

A fourth opinion is [`check_batch.py`](../../../loyalty/contract/check_batch.py): the rules once more, in Python.

## What is compared

| File | One line for each | Catches |
|---|---|---|
| `postings.csv` | posted record, with member, type and points | wrong points |
| `rejected.csv` | rejected record, with its reason | a wrong decision or a wrong reason |
| `ignored.csv` | repeat that was ignored | a repeat that posts, or a record that vanishes |
| `balances.csv` | member | mistakes that add up |
| `summary.json` | batch | missing records |

All must be identical to the byte. There is no tolerance. The monthly expiry adds `expiry.csv` and `balances_after_expiry.csv` under the same rule, and the state file is compared as well.

## In which order it was built

1. The owner of the project approved the rules.
2. An AI model worked out 50 records and 10 expiry cases from the rules, one by one. The documents call them "worked out by hand". No person did it.
3. Two more sessions wrote the services at the same time, from the two pages and the input files. Neither saw the other's code or the answer for any single record. The contract page did show the expected totals of the 120 records: 79 posted, 8 ignored, 33 rejected.
4. The old service's answers were checked against the 50 records and saved with checksums. Two of the 10 expiry cases ran in both services. The Python check of the rules covers all 10.
5. Only then was the new service brought in and compared.

The commits of this branch show steps 2, 4 and 5 in that order. **The limit:** the same AI model did all of it.

## Planted faults

Each one is a switch in the new service, off unless a drill turns it on. The records that must be named were written down in [`planted_faults.json`](../../../loyalty/contract/planted_faults.json) before the services existed.

| Fault | What it does |
|---|---|
| `half-up` | Half a point is rounded up and not to the even number |
| `replay-posted-twice` | A repeated record posts again |
| `early-reversal-dropped` | A reversal that arrives before its purchase is rejected at once |
| `checks-reordered` | Two checks change places, so the reason is wrong |
| `overdraft-allowed` | A redemption goes through without enough points |

**The 120 records alone would have missed `checks-reordered`.** Its counts and points were the same as the old service's in both sets. Only two records worked out by hand found it, by the reason for a rejection. That is why both sets go through the gate.

A sixth version holds a [saved change that an AI model wrote](../../../loyalty/contract/patches/generated-change.patch). It looks reasonable and it is wrong. It was planted on purpose, so it is not a mistake that somebody caught by chance.

## Failures that are tried

| What | Test |
|---|---|
| The service dies in the middle of a batch, or after it handed over its events | `test_replay_after_crash` |
| Eight senders at once | `test_two_workers_post_once` |
| A purchase while the expiry runs | `test_expiry_and_a_batch_at_the_same_time` |
| Member directory missing | `test_directory_unavailable_posts_nothing` |
| A damaged file, an unknown event version | `test_malformed_batch_refused`, `test_events_carry_schema_version` |
| A migration that fails halfway, earlier code on the newer schema | `test_failed_migration_rolls_back`, `test_previous_code_runs_on_new_schema` |
| A group of members moved and moved back, with a crash | `test_wave_rollback_returns_to_old_service` |
| 24 months against 730 days | `test_24_months_is_not_730_days` |

## Rules for the suite

- Nobody edits a saved answer to make a test pass. A changed rule needs a new rule version, a decision and a new run.
- A stopped run is kept.
- Without Docker these tests show as skipped, never as passed.
