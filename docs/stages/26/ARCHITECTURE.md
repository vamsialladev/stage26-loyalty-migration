# Architecture review: the loyalty migration

Meridian Global Group is fictional, the data is synthetic and every role is simulated. Nothing is deployed. The member directory and the event broker are **MOCKS**.

## The two services

```mermaid
flowchart LR
  files["Store batch files"] --> old["Old service<br/>Java 8"]
  files --> api["New service<br/>Java 21, Spring Boot"]
  dir["Member directory, SOAP<br/>MOCK"] --> old
  dir --> api
  old --> flat[("State file")]
  api --> pg[("PostgreSQL ledger")]
  api --> broker["Event broker<br/>MOCK"]
  old --> gate["Release gate"]
  api --> gate
  gate --> person["A person approves"]
```

| | Old service | New service |
|---|---|---|
| Runs on | Java 8. It also ran on Java 21 in a test, with the same answers to the 120 records | Java 21, Spring Boot |
| Keeps its data in | one text file, written again after each batch | PostgreSQL, with unique keys and a schema history |
| Two senders at once | not allowed. There is no lock | safe. Eight senders posted once in the test |
| Interface | command line and files | REST, files and versioned events |
| Rules | mixed with the batch job | plain Java without Spring or database |

Both follow the same two pages: the [rules](BUSINESS_SPEC.md) and the [service contract](SERVICE_CONTRACT.md).

## Keep or replace

| Component | Decision | Reason | What would change it |
|---|---|---|---|
| Points rules in code | Replace | Mixed with file handling, hard to test | Parity cannot be reached |
| State file | Replace | No unique keys. It keeps each used record, but not its batch, order or reject reason | None expected |
| Batch file format | Keep | Every store sends it | Stores move to events |
| SOAP member directory | Keep, behind an adapter | Another team owns it | That team offers a REST version |
| Reject codes | Keep | Support staff use them | None expected |
| Scheduler | Replace after wave 2 | It is needed while both services run | None expected |
| Reports that read the old files | Keep until retirement | Nobody has listed the readers | The list is complete |

**Technical debt on record.** Rules tied to file handling. State without constraints. No health check. SOAP messages read by hand. No owner for the batch file format. The debt is part of the story: it was put there by design.

## What each dependency does to us

| Dependency | Owner (simulated) | If it fails | Shown by |
|---|---|---|---|
| Store batch files | Store systems team | The whole batch is refused and can be sent again | `test_malformed_batch_refused` |
| Member directory, MOCK | Identity team | The whole batch is refused and nothing posts | `test_directory_unavailable_posts_nothing` |
| PostgreSQL | Platform team | The service answers 503 and works again when it is back | `test_rest_contract` |
| Event broker, MOCK | Platform team | Events wait in an outbox. After a crash they may arrive twice, with the same event ID | `test_replay_after_crash` |

## The release gate

```mermaid
sequenceDiagram
  participant H as Head of Platform
  participant G as Release gate
  participant O as Old service
  participant N as New service
  participant C as CTO
  G->>O: the fixed records
  G->>N: the same records
  G->>G: does each service agree with itself?
  G->>G: do both give the same five files?
  alt any difference
    G-->>H: stopped, with each record, member and both answers
  else no difference
    H->>C: recommends
    C->>G: approves. The server refuses the person who recommended
  end
```

The gate can only stop a release. It knows no points rule, so it cannot repeat a mistake in the points. It cannot see a mistake that both services share.

## Moving members

Groups are split **by member**. A split by store or by type of transaction would give one balance two writers.

1. Move the group's part of the state file to the new service. The numbers must match on arrival.
2. Send each record to its member's writer. Join the answers again into the five files.
3. To go back: stop new batches, export the group's state, make the old service the writer again.
4. Send the unfinished part to the old service. Used IDs are ignored, so nothing posts twice.
5. Reconcile, and reopen only when it matches.

`test_wave_rollback_returns_to_old_service` does all five, with a crash in the middle. Afterwards the old service's state equals, to the byte, that of an old service that never moved anybody.

**One limit found on the way.** A reversal can name a record of another member, or a record can reuse an ID that another member used. Such records must go to the service that knows the first ID, or the two services together would give another answer than one alone. [`s26_routing.py`](../../../meridian/stages/s26_routing.py) handles this, and random batches test it.

## Database changes

Migrations only add. Earlier code therefore runs on the newer schema, and `test_previous_code_runs_on_new_schema` shows it. A migration that fails halfway leaves nothing behind (`test_failed_migration_rolls_back`). There are no down-migrations.

One consequence: entries written by the earlier release have no event time. The expiry run then refuses to start, because it could not know the last activity of a member.

## How it scales

This is a plan. Only 170 records and 12 members were tried, on one computer.

| Step | What changes |
|---|---|
| One batch at a time, as today | Simple and safe, and it limits throughput |
| Many stores at once | Split by member number, one writer for each part |
| Many programs | One schema and one key for each tenant |

**Why no AI model.** Points are exact arithmetic with one right answer. A model would add cost, delay and a chance of being wrong. An AI model wrote the code, and the gate checks it like any other code.
