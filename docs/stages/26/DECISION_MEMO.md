# Decision memo: when may the new loyalty service take over?

**To:** Chief Technology Officer. **From:** Head of Platform. **Status:** not decided yet. Every company, person and figure here is made up.

## What I recommend

1. Move members in **two waves**, by member. Never everybody in one night.
2. Approve **wave 1 only**. It buys proof.
3. Approve wave 2 when a year of invoices shows what the old service costs. The move must save **$109,615 a year** to pay back in 3 years.

## Why

- **The new service gives the same answers.** 120 of 120 records match, one by one (synthetic · measured, [report](../../../exports/stage-26/parity_results.json)).
- **A service that agrees with itself proves little.** A planted rounding mistake gave 14 records another answer, and each service still agreed with its own totals. Only the comparison found it, and it named all 14.
- **There is a small way back.** A group of members was moved, the new service crashed, and the group went back with every balance right.
- **The Java version is not the reason.** The old service also runs on Java 21, with the same answers to the 120 records. What it lacks is safety with two senders, and a record of the batch, order and reject reason of each posting.
- **The saving is not known.** The move takes 90 engineer-weeks, worth $328,846 (synthetic · projected, [report](../../../reports/stage-26/business_case.json)).

## What it takes

| | |
|---|---|
| **Resources** | 90 engineer-weeks. They are in the budget of the capacity plan, which nobody has approved yet, and part of that team is not hired yet. Hosting and the cost of running both services are not known |
| **Dependencies** | The capacity plan of Stage 25. One year of invoices for the old service. The team that owns the member directory |
| **If hiring stops** | Wave 1 moves to the third quarter and wave 2 to next year. The tests keep their quarter. In the worst plan that needs 2 weeks of outside backend help |
| **Dissent** | The loyalty business owner wants one cutover, so that support staff learn one system. Accepted wave 1 and may appeal wave 2 |
| **What stops it** | One record with two answers, or one wrong balance. The old service then takes that group back |
| **Next review** | 2027-04-07 |

## Decision log

| Record | Question | Recommended | Status |
|---|---|---|---|
| DEC-260001 | How should members move? | Two waves. Approve the first | not decided yet |
| DEC-260002 | How many differences may a release have? | None | not decided yet |
| DEC-260003 | When may the old service be switched off? | When all six conditions are met. Not this year | not decided yet |
| DEC-260004 | May AI write this code? | Yes, with the same gate as for people. No claim about speed | not decided yet |

**Runs it:** Engineering operations lead. **Appeals:** Loyalty business owner. **More:** [business case](BUSINESS_CASE.md), [options](ADR.md), [full records](../../../exports/stage-26/decisions.json), [evidence](../../../exports/stage-26/evidence.json).
