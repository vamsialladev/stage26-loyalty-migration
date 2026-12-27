# Business case: what must be true for the move to pay

Fictional company. Every figure here is synthetic · projected and comes from [`business_case.json`](../../../reports/stage-26/business_case.json). The weeks and the yearly cost are those of [Stage 25's capacity plan](../../../exports/stage-25/capacity_plan.json), which rests on assumptions.

**The short answer.** The move takes 90 engineer-weeks. That is $328,846 of engineer time. To pay back in 3 years it must save $109,615 a year. **Nobody knows yet whether it does**, because the running cost of the old service is not known. So the plan asks for the tests and wave 1 only.

## What it costs

| Effort | Engineer time | Save each year to pay back in 2 years | In 3 years | In 5 years |
|---|---|---|---|---|
| 20% less, 72 weeks | $263,077 | $131,538 | $87,692 | $52,615 |
| **As planned, 90 weeks** | **$328,846** | **$164,423** | **$109,615** | **$65,769** |
| 20% more, 108 weeks | $394,615 | $197,308 | $131,538 | $78,923 |

Formula: weeks × $190,000 a year ÷ 52. The 20% range is an assumption.

- This is time, not extra cash: the engineers are already in the budget of Stage 25's capacity plan. Nobody has approved that plan yet, and part of the team in it is not hired yet. Do not add this figure to the totals of Stage 25.
- **Not included:** hosting, running both services at once, retirement, training of support staff.
- **No saving counts before an invoice shows it.**

## What it buys

| Benefit | Known? |
|---|---|
| Lower running cost | No. One year of invoices would answer it |
| A supported Java version | Not a benefit of the move. The old service gave the same answers to the 120 records on Java 21 (synthetic · measured). What a real move to Java 21 would cost is not measured yet |
| Safe with two senders | Yes, in the tests (synthetic · measured) |
| Batch, order and reject reason kept for each record | By design. It has no test of its own |
| Faster changes | No. No claim is made |

## If hiring stops

| Capacity plan | Parity tests | Wave 1 | Wave 2 | Result |
|---|---|---|---|---|
| The adopted plan | Q2 | Q2 | Q3 | All members move this year |
| Hiring freeze | Q2 | Q3 | After this year | Stop after wave 1. Both services run |
| Freeze, one person retrained | Q2 | Q3 | Q4 | All members move this year |
| Two people leave, replaced | Q2 | Q3 | Q4 | All members move this year |
| Two people leave during a freeze | Q2, with 2 backend weeks of help | After this year | After this year | Tests only. The old service stays |

"Adopted" is Stage 25's word for the plan it works with. The simulated CFO has not approved it.

**A freeze changes how many members move. It never changes the tests**: the same seven files in every plan, shown by checksum ([`wave_plan.json`](../../../reports/stage-26/wave_plan.json), `test_freeze_moves_waves_not_tests`).

## Options

The [decision record](ADR.md) compares keeping the old service, one cutover, two waves, and buying a product.

## Stop if

- one record has two answers, or one balance is wrong
- the way back was not tried
- a year of invoices shows less than the saving needed

**Next review:** 2027-04-07 (simulated).
