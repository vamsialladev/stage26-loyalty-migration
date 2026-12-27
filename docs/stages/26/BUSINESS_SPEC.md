# Meridian Circle: loyalty rules

**Version 1.0, final. Approved by the owner on 2026-12-25 ("rules OK").** A later change needs a new version number and the owner's word.

Meridian Circle is the made-up points program of **Meridian General**, a fictional chain of general stores in the fictional Meridian Global Group. Shoppers earn points at the till and use them for money off. The data owner is Commerce & Operations (`t-como`).

Every rate, limit and member is made up. Labels: origin **synthetic**, status **unverified**, note **assumption**.

## 1. Members and levels

| Level | Points per $1 | Rate used in the formula |
|---|---|---|
| Level 1 | 1 | 10,000 |
| Level 2 | 1.5 | 15,000 |
| Level 3 | 2 | 20,000 |

- **100 points = $1 off**, so one point is worth one cent.
- Member numbers look like `MC-000001`.
- The member directory says which level a member has. This service reads the level and never decides it.
- The level at the moment of posting counts. It is saved with the posting, so a later change alters nothing in the past.

## 2. Batch file

One UTF-8 CSV file with this header:

`txn_id,type,member_id,amount,currency,points,event_time,reverses_txn_id`

| Type | Must have | Left empty |
|---|---|---|
| EARN | amount, currency | points, reverses_txn_id |
| REDEEM | points | amount, currency, reverses_txn_id |
| REVERSE | reverses_txn_id | amount, currency, points |

- A file with another header is refused as a whole.
- Fields contain no commas or quotes. A line with the wrong number of fields is `MALFORMED`.
- Times look like `2027-01-04T09:00:00Z` and must be real dates. 30 February is refused.
- Records are handled in file order. The event time is stored and does not reorder them.

## 3. Earning

`points = amount in cents × rate ÷ 1,000,000`, rounded once.

- The amount is what the shopper paid for goods, without sales tax.
- Only US dollars earn. Another currency is rejected and never converted.
- Amounts have at most two decimals and are above zero.

## 4. Rounding

**Half-even:** round to the nearest whole point. An exact half goes to the even number.

| Purchase, level | Exact | Points |
|---|---|---|
| $100.50, Level 1 | 100.5 | 100 |
| $101.50, Level 1 | 101.5 | 102 |
| $103.00, Level 2 | 154.5 | 154 |
| $101.00, Level 2 | 151.5 | 152 |
| $100.25, Level 3 | 200.5 | 200 |

Rounding happens in earning and nowhere else. The calculation uses whole numbers or exact decimals, never floating point.

## 5. Redemption

- A redemption uses whole points, above zero. 250 points take $2.50 off, so nothing needs rounding.
- It needs a balance at least as large, at its place in the file. Otherwise it is rejected in full. There is no partial redemption.
- This service records the points. The till applies the money off.

## 6. Reversals

- A reversal cancels one earlier earning or redemption, for the same member.
- It posts the exact opposite of the points posted then. It does not calculate them again.
- One transaction can be reversed once. A reversal cannot be reversed.
- **Early reversal.** If the target has not been seen yet, the reversal waits. It is tried once more after the last record, in file order.
- A returned purchase is the usual reason.
- Reversing an earning may make the balance negative. Redemptions are refused until new points cover it.

## 7. Duplicates

- The first readable record with an ID owns that ID, even if it is rejected.
- Same ID and the same content: ignored as a replay. Nothing is posted.
- Same ID and any other content: rejected as a conflict. The first record stands.
- To correct a rejected record, send a new ID.

## 8. Expiry

- All points of a member expire after **24 months without activity**. Activity is a posted earning or redemption. A reversal is not activity.
- Expiry is a separate monthly run with a given date. It is not a record type in the batch file.
- The run posts one entry that brings a positive balance to zero. A zero or negative balance is left alone.
- The member is due when the run date is on or after the last activity date plus 24 months. If that day does not exist, the last day of the month counts.
- Running the same month twice posts nothing the second time.
- An expired entry cannot be reversed through the batch file.

The 120-record batch contains no expiry. Eight separate cases are in `loyalty/contract/expiry_cases.csv`.

## 9. Order of checks

The first failure decides the reason.

| Step | Check | Reason code |
|---|---|---|
| 1 | Eight fields, ID present | `MALFORMED` |
| 2 | ID seen before, same content | Replay, ignored |
| 3 | ID seen before, other content | `ID_CONFLICT` |
| 4 | Type | `UNKNOWN_TYPE` |
| 5 | Event time | `BAD_TIME` |
| 6 | Member given | `MISSING_MEMBER` |
| 7 | Member in the directory | `UNKNOWN_MEMBER` |
| 8 | EARN: currency | `UNSUPPORTED_CURRENCY` |
| 9 | EARN: amount is a number with at most two decimals | `BAD_AMOUNT` |
| 9 | REDEEM: points is a number, and whole | `BAD_AMOUNT`, `FRACTIONAL_POINTS` |
| 10 | EARN, REDEEM: above zero | `NOT_POSITIVE` |
| 11 | REDEEM: enough points | `INSUFFICIENT_BALANCE` |
| 12 | REVERSE: target seen | Wait, then `ORPHAN_REVERSAL` |
| 13 | REVERSE: target was posted | `TARGET_NOT_POSTED` |
| 14 | REVERSE: target is not a reversal | `REVERSAL_OF_REVERSAL` |
| 15 | REVERSE: not reversed yet | `ALREADY_REVERSED` |
| 16 | REVERSE: same member | `MEMBER_MISMATCH` |

If the member directory does not answer, the whole batch is refused and nothing is posted.

## 10. Output and reconciliation

- Records in = posted + ignored + rejected.
- The sum of all postings = the sum of all balances.
- Every record appears once in the results, with its reason if it was rejected.

## 11. Why this is generic

These are textbook patterns for a shop's points card. They are general knowledge. No program's terms were looked up or copied.

| Rule here | Common pattern | What was chosen freely |
|---|---|---|
| Points for each dollar spent | The basic idea of a points card | 1 point per $1, the simplest number |
| Points for money off | Common in shops | 100 points = $1, a round number |
| Higher levels earn more | Common | Three numbered levels, at 1, 1.5 and 2 |
| Tax does not earn | Common | None |
| Redeem only what you have | Nearly universal | No partial redemption, to keep the rule short |
| Reversal cancels the original | Normal bookkeeping for a returned purchase | None |
| Negative balance after a reversal | One of several common choices | The simplest one to state |
| Expiry after inactivity | Common, with different periods | 24 months, a round number |
| Half-even rounding | A textbook method, built into Java | It differs from half-up only on some ties, which the test needs |
| Replay or conflict by ID | Standard in payment and messaging systems | None |
| Holding an early reversal | A known way to handle late events | One retry, at the end of the file |

**Left out on purpose:** how a level is reached, named or metal levels, bonus campaigns, transfers, outside companies, branded payment cards and member perks.

## 12. Owner's review

Answered by the owner on 2026-12-25.

| # | Question | Owner's answer |
|---|---|---|
| 1 | Are the rates acceptable as made-up inputs? 1, 1.5 and 2 points per $1, and 100 points = $1 off | **Yes**, as made-up inputs marked "unverified" with the note "assumption" |
| 2 | Is expiry after 24 months without activity acceptable? | **Yes** |
| 3 | May a balance go negative after a reversal? | **Yes** |

The owner also decided that Commerce & Operations stays the data owner.
