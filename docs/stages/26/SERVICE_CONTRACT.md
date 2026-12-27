# Meridian Circle: service contract 1.0

What goes in, what comes out, and in which format. The rules themselves are in `BUSINESS_SPEC.md`, version 1.0. Fictional company, synthetic data. Both services follow this page, so either one can be compared with the other to the byte.

## 1. Reading a batch file

- UTF-8 without a byte order mark. Lines end with a line feed. The last line may leave it out.
- The first line is exactly `txn_id,type,member_id,amount,currency,points,event_time,reverses_txn_id`.
- **The whole file is refused** if the header differs in any way, if the file is empty, if it is not valid UTF-8, or if it contains a carriage return or a zero character anywhere.
- Only the line feed ends a line, and only the comma separates fields. A quote is an ordinary character.
- Every later line is one record. **Line numbers start at 1 for the first record**, not for the header. An empty line is a record with one field, so it is `MALFORMED`.
- A header with no records is valid: zero records.
- Fields are taken as they are. Nothing is trimmed, and capital letters matter.

| Field | Accepted form |
|---|---|
| `amount` | An optional minus, 1 to 9 digits, then optionally a point and 1 or 2 digits. `+5`, `.5`, `5.`, `1e3` and an empty field are `BAD_AMOUNT` |
| `points` | An optional minus, 1 to 9 digits, then optionally a point and one or more digits. In this form, a point makes it `FRACTIONAL_POINTS`, also `5.0`. Anything outside this form is `BAD_AMOUNT`, also `5.` and `.5` |
| `event_time` | `YYYY-MM-DDTHH:MM:SSZ`, a real date and a real time, years 0001 to 9999. Hour 24 and second 60 are `BAD_TIME` |
| `txn_id` | Any text that is not empty |
| `member_id` | Any text that is not `MC-` and six digits is `UNKNOWN_MEMBER`, without asking the directory |

Digits are `0` to `9` only.

## 2. Points the rules leave open

These readings apply to both services.

| Case | Reading |
|---|---|
| A field that should be empty is filled, for example `points` on an EARN | No check refuses it. It is part of the content when a repeat is compared |
| A REVERSE without a target | The target can never be seen: `ORPHAN_REVERSAL` |
| A REVERSE that names itself | Its own ID is seen and not posted: `TARGET_NOT_POSTED` |
| A REVERSE whose target is a reversal that is still waiting | Seen and not posted: `TARGET_NOT_POSTED` |
| The second try of waiting reversals | After the last record, in file order, one at a time. Each sees what the one before it did |
| A waiting reversal at the end of a file | It does not wait for the next file. It is rejected as `ORPHAN_REVERSAL`, and its ID is used up |
| A `MALFORMED` line | Owns no ID, so a later line may use it |
| Activity | The UTC date of the event time of a posted EARN or REDEEM. The latest one counts, wherever it is in a file. A later reversal does not remove it |
| An expiry run in a month that already had one, also with another date | Nothing is posted. The first run's entries are the answer |
| An expiry run dated before some postings that are already there | The run looks at the balance now and at the latest activity now, not at the past |
| An old redemption is reversed after the points expired | The balance becomes positive with an old activity date, so the next month's run takes it |
| A purchase so small that it rounds to 0 points | Posted with 0 points. It counts as activity |
| A reversal that names an expiry entry | Expiry entries have no transaction ID: `ORPHAN_REVERSAL` |
| A purchase is reversed after its points expired | Posted as usual. The balance may become negative |

## 3. Output of one batch: five files

UTF-8, line feeds, a header, one line per item, a line feed at the end.

| File | Header | Order |
|---|---|---|
| `postings.csv` | `line,txn_id,member_id,type,points` | By line. Points are signed: a redemption is negative |
| `rejected.csv` | `line,txn_id,reason` | By line. `txn_id` is empty for `MALFORMED` |
| `ignored.csv` | `line,txn_id` | By line |
| `balances.csv` | `member_id,points` | By member. Everyone who ever had a posting, also with zero or less, as it was when this batch ended |
| `summary.json` | One line, no spaces, keys in this order | |

`{"records":120,"posted":79,"ignored":8,"rejected":33,"points_before":0,"points_posted":13205,"points_after":13205}`

`points_before` and `points_after` are the sum of all balances. **Reconciled means:** records = posted + ignored + rejected, and points_before + points_posted = points_after.

## 4. Output of one expiry run: two files

| File | Header | Content |
|---|---|---|
| `expiry.csv` | `member_id,points` | The entries of that month's run, as negative numbers, by member. Members who lost nothing are not listed |
| `balances_after_expiry.csv` | `member_id,points` | All balances now, as in `balances.csv` |

## 5. The state file

The old service keeps everything it knows in one text file. The new service can read and write the same format. That is how a group of members moves from one service to the other, and back.

```
circle-state,1
T,T-00001,EARN,MC-000001,124.36,USD,,2027-01-04T09:00:00Z,,posted,124
T,T-00004,EARN,MC-000005,-45.00,USD,,2027-01-04T09:21:00Z,,rejected,0
R,2027-01,2027-01-31
E,2027-01,MC-000001,-124
END,5
```

| Line | Meaning | Order |
|---|---|---|
| `circle-state,1` | Name and version | First |
| `T` | A used ID: its eight fields as received, `posted` or `rejected`, and the signed points (0 if rejected) | By transaction ID |
| `R` | An expiry run: month and run date | By month |
| `E` | An expiry entry: month, member, negative points | By month, then member |
| `END` | The number of lines before this one | Last |

- All ordering here and above is by UTF-8 bytes, never by language rules.
- A balance is the sum of a member's posted `T` lines and `E` lines. It is never stored apart, so it cannot disagree.
- A target is reversed if a posted `REVERSE` line names it.
- A file with a wrong first line, a wrong `END`, a repeated ID or an unreadable line is refused. It is never repaired.

## 6. The member directory, MOCK

A real one is a SOAP service of another team. Here it is a folder of recorded answers.

- The request for one member is built as a SOAP message. The answer is read from `<member_id>.xml`. If that file is missing, the directory answers with `NOT_FOUND.xml`, a SOAP fault with the text `MEMBER_NOT_FOUND`.
- The answer holds `memberId` and `level` in the namespace `urn:meridian:member-directory:v1`. Levels are `LEVEL_1`, `LEVEL_2`, `LEVEL_3`.
- **The directory is unavailable** if the folder or `NOT_FOUND.xml` is missing, or if an answer cannot be read, names another member, has an unknown level, or contains a document type or an outside entity. Then the whole batch is refused and nothing is written.
- Code, documents and logs say **MOCK**.

## 7. The old service: a command

```
java -jar legacy.jar batch  <file> <directory> <state> <out>
java -jar legacy.jar expire <date>             <state> <out>
```

`<file>` is the batch file. `<state>` is the state file, which may not exist yet. `<out>` is a folder that gets the output files. `<date>` is `YYYY-MM-DD`.

| Exit code | Text on standard error | Meaning |
|---|---|---|
| 0 | | Done. Outputs written, state replaced |
| 2 | `BAD_FILE` | Batch file refused |
| 3 | `DIRECTORY_UNAVAILABLE` | Whole batch refused |
| 4 | `USAGE` | Wrong arguments, or a date that does not exist |
| 5 | `BAD_STATE` | State file refused |

- After any code but 0, no output exists and the state is untouched.
- The new state is written to another file first and then moved into place, **after** the outputs.

## 8. The new service: REST

On port 8080 inside its container. JSON unless noted. Errors look like `{"error":{"code":"BAD_FILE","message":"..."}}`. No answer contains a stack trace.

| Request | Answer |
|---|---|
| `POST /v1/batches`, body `text/csv`, header `Idempotency-Key` | 201 with the summary and the batch ID. The same key and content: 200 with the first answer |
| `GET /v1/batches/{id}` | Summary and rejected records. The ID is the key. 404 |
| `GET /v1/batches/{id}/files/{name}` | One of the five files, unchanged for good. 404 |
| `GET /v1/balances` | `text/csv`, all balances now, as in `balances.csv` |
| `GET /v1/balances/{memberId}` | `member_id`, `points`, `last_activity`. 404 |
| `GET /v1/reconciliation` | `reconciled`, plus the figures: records in, posted, ignored and rejected over all batches, the sum of ledger entries, the sum of expiry entries, the sum of balances |
| `POST /v1/expiry-runs/{date}` | 201 with `month`, `run_date`, `members`, `points`. A month that already ran: 200 with the first answer |
| `GET /v1/expiry-runs/{month}` | `text/csv`, that month's `expiry.csv`. 404 |
| `POST /v1/events`, body `application/x-ndjson`, header `Idempotency-Key` | As `POST /v1/batches`, from events |
| `POST /v1/outbox/publish` | Hands waiting events to the MOCK broker. 200 with `published` |
| `GET /v1/state` | `text/csv`, the state file of everything here |
| `POST /v1/state`, body `text/csv` | 201 with `transactions`, `members`. Takes over members that this service has never seen |
| `GET /v1/health` | 200 with `status`, `java`, `schema_version`, `rules_version`, `drill`, `ledger_entries` |

| Refusal | Code |
|---|---|
| 400 `MISSING_KEY` | No key, or not 1 to 80 letters, digits, `.`, `_`, `-` |
| 409 `KEY_CONFLICT` | Same key, other content |
| 409 `ALREADY_HERE` | An imported state has an ID or a member that is already here |
| 409 `EVENT_TIME_MISSING` | An expiry run while a posted EARN or REDEEM has no event time |
| 413 `TOO_LARGE` | More than 5 MB |
| 422 `BAD_FILE`, `BAD_DATE`, `BAD_STATE`, `UNKNOWN_EVENT_VERSION` | Refused as a whole |
| 503 `DIRECTORY_UNAVAILABLE`, `DATABASE_UNAVAILABLE` | Nothing posted |

After any refusal nothing has changed in the database.

**One transaction, one at a time.** A batch, an expiry run or an import is one database transaction, and they wait for each other. If the process dies in the middle, nothing of it remains, and the same request can be sent again.

### Settings

| Variable | Meaning |
|---|---|
| `DB_URL`, `DB_USER`, `DB_PASSWORD` | PostgreSQL 17. No defaults for the password |
| `LOYALTY_DIRECTORY` | Folder of the MOCK member directory |
| `LOYALTY_BROKER` | Folder of the MOCK event broker |
| `LOYALTY_DRILL` | Empty in normal use. See section 10 |

### Schema

Flyway, only forward, only adding. Every step must leave the earlier program working.

| Version | Adds |
|---|---|
| V1 | Batches, transactions with their eight fields, ledger entries, the stored output files |
| V2 | Outbox |
| V3 | Expiry runs and entries, the event time on each ledger entry, and one view for balances |
| V4 | On each ledger entry, the system it came from: `modern`, or `legacy` if it was taken over |

- The ledger only grows. The database refuses an update or a delete of a ledger entry.
- Unique keys, not only code, stop a second posting for one transaction, a second reversal of one target, and a second expiry of one member in one month.

## 9. Events, MOCK broker

One JSON object per line.

In: `{"event_type":"loyalty.transaction","schema_version":1,"event_id":"E-1","record":{"txn_id":"T-00001","type":"EARN", ...}}`. The record has the eight fields as text. A file of events is handled like a batch file with the same records in the same order, and gives the same five files. If one event has an unknown type or version, a missing field or a field that is not text, or contains a comma, quote or line break in a field, the whole file is refused.

Out, written in the same transaction as the posting:
`{"event_type":"loyalty.points-posted","schema_version":1,"event_id":"posted-T-00001","txn_id":"T-00001","member_id":"MC-000001","points":124}`
`{"event_type":"loyalty.points-expired","schema_version":1,"event_id":"expired-2027-01-MC-000001","month":"2027-01","member_id":"MC-000001","points":-124}`

Publishing appends to `loyalty.points-posted.v1.ndjson` or `loyalty.points-expired.v1.ndjson` in the broker folder, then marks the events as sent. After a crash in between, an event can arrive twice with the same `event_id`. **Delivery at least once, posting once.** Members taken over with a state file cause no events: their points were announced before.

## 10. Drills

`LOYALTY_DRILL` plants one mistake or one crash, so that the release gate and the recovery can be tested. `GET /v1/health` shows it, and the program logs a warning at the start.

| Value | What goes wrong |
|---|---|
| `half-up` | An exact half is rounded up |
| `replay-posted-twice` | An identical repeat of a record that is already posted is posted again with the same points. A repeat of a rejected record, or of a reversal that is still waiting, is ignored as usual. The unique key of the ledger would stop this mistake, so the drill has to write the second entry under another key |
| `early-reversal-dropped` | A reversal that comes before its target is rejected as `ORPHAN_REVERSAL` at once |
| `checks-reordered` | The member checks (6 and 7) are made after the type's own checks (8 to 10) |
| `overdraft-allowed` | A redemption does not need enough points |
| `crash-in-batch` | The process stops hard after half of the postings of a batch were sent to the database, before the commit |
| `crash-after-publish` | The process stops hard after events were handed to the broker, before they are marked as sent |

Any other value stops the program at the start.
