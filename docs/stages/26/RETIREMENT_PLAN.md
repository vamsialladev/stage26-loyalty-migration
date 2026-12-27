# Retirement plan for the old service

Fictional company, simulated roles. **Status: not funded.** The capacity plan has no engineer-weeks for it, so it falls after this year. The full record is DEC-260003 in [`decisions.json`](../../../exports/stage-26/decisions.json).

## All six must hold

| Condition | Today |
|---|---|
| Every member is on the new service | Open |
| Parity held for a full quarter-end (assumption: one is enough) | Open |
| Every reader of the old files is listed and moved | Open |
| No open difference and no waiting reversal | Shown on the fixed records |
| The way back was tried | Shown in a drill. It must be tried again in the last wave |
| The archive was restored and gave the saved answers | Shown in a drill. It must be done again with the last state |

The two drills would have to be repeated with real waves. The program counts what nobody has shown as open, and `test_one_open_condition_is_enough_to_keep_the_old_service` tries each one alone. Current state: [`retirement.json`](../../../reports/stage-26/retirement.json).

## Steps

| Step | Owner (simulated) | Proof |
|---|---|---|
| Stop new batches to the old service | Engineering operations lead | The last batch is reconciled |
| Archive source, program, image name, fixed records, saved answers and the last state | Head of Platform | Checksums |
| Restore the archive in a clean place | Engineering operations lead | The same five files |
| Remove access and scheduled jobs | Identity service owner | The access list is empty |
| Close what it depended on: the Java 8 image, the state file, the SOAP gateway | Head of Platform | The dependency table is updated |
| Record what must be kept, and until when | Loyalty business owner | A date and an owner |

**Going back.** Until the archive was restored once, the old service can simply be started again. After that, going back means a restore and a new run from saved input.

**The member directory stays.** The new service still uses it, through its adapter.

[Scenario 18](../../../fixtures/scenarios/18.json) tries both sides: retirement is refused while one condition is open, and the restored archive gives the saved answers on Java 8.
