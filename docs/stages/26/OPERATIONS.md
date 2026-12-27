# Operations: running two loyalty services

Fictional company, synthetic data, simulated roles. **Nothing is hosted.** What is measured ran on one computer. The rest is a plan and says so.

## Every day while both run (plan)

| Check | Who | If it is wrong |
|---|---|---|
| Each service agrees with itself: `GET /v1/reconciliation` | Engineering operations | Stop new batches to that service |
| The day's records give the same answers in both services | Release gate | Name the records and stop the next wave |
| No member is in both services | Engineering operations | Stop both, use the state files to see who has the member |
| Events are handed over: nothing waits in the outbox for more than an hour (assumption) | Platform team | Start the hand-over again. A repeat is safe |
| The expiry ran once this month | Loyalty business owner | Start it. A second run changes nothing |

## Goals (synthetic · target, not measured in use)

| Goal | Why |
|---|---|
| 0 records with two answers | Points are exact |
| A batch is posted or refused within 15 minutes | Stores send one batch a day |
| Any wave can go back within one working day | The steps are the same as in the drill |

No speed is claimed: 120 records say nothing about a full day of a store chain.

## When it breaks

| What you see | Cause | Do this | Tried by |
|---|---|---|---|
| 503 `DIRECTORY_UNAVAILABLE` | The member directory does not answer | Nothing posted. Send the same batch again later | `test_directory_unavailable_posts_nothing` |
| 503 `DATABASE_UNAVAILABLE` | PostgreSQL does not answer | Wait for it, then send again with the same key | `test_rest_contract` |
| 422 `BAD_FILE` | Damaged file | Nothing posted. Ask the store for a new file | `test_malformed_batch_refused` |
| 409 `KEY_CONFLICT` | The same key with other content | Look at both files. Never invent a new key to get past it | `test_rest_contract` |
| 409 `EVENT_TIME_MISSING` at the expiry | The earlier release wrote entries | The ledger refuses edits, so the times cannot be filled in. Export the state, import it into a new database, and run the expiry there | `test_previous_code_runs_on_new_schema` for the refusal, and the JUnit test `noExpiryWhileAnEventTimeIsMissing` for the way out |
| The service died in a batch | Any crash | Start it and send the same batch with the same key | `test_replay_after_crash` |
| It refuses to start after an update | A migration failed | Start the earlier program. The schema is as before | `test_failed_migration_rolls_back` |

## A wave goes back

One wrong balance is enough. The [five steps](ARCHITECTURE.md#moving-members) were tried with 2 of 12 members and a crash in the middle. Send members no message until the balances are reconciled.

## Changing a rule

1. The loyalty business owner approves a new version of the [rules](BUSINESS_SPEC.md).
2. Records for the new rule are worked out by hand.
3. Both services change, and the old service's answers are saved again under the new version.
4. The gate runs. A service on an older rule version is stopped, even if its answers match.

## Clean up

`python -m meridian reset` removes the synthetic database, and containers and networks with this stage's label. The Maven caches (`s26-maven-8`, `s26-maven-21`) stay, so that the next build is quick.
