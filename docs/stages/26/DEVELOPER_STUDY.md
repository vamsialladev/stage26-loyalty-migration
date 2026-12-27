# Where does AI help developers? The method, and why there is no answer

**Status of the claim that AI made this work faster: unverified.** An AI model wrote this stage. No person did the same work without it, so there is nothing to compare. No time saving is claimed anywhere.

`test_productivity_claim_unverified_without_comparison` keeps it that way: without a complete comparison, the program refuses to give out a figure.

## The method, if somebody runs it

| Part | Rule |
|---|---|
| Developer | One person does both ways |
| Tasks | Three pairs on a copy of the new service: two validation rules, two report fields, two planted bugs |
| Equal pairs | Same files, same kind of change, same number of hidden tests. Checked before the start |
| Assignment | A seeded draw decides which task of each pair uses AI. The order alternates |
| Without AI | Editor, documentation and search. No AI completion and no chat |
| Time limit | 60 minutes a task (assumption). An unfinished task is reported and not dropped |
| Review | The same checklist for both, by a second person if there is one |

| Recorded for each task | How |
|---|---|
| Elapsed time | From the start to the first passing run |
| Review effort | On a clock of its own. **Never added to elapsed time** |
| Accepted changes | As is, after edits, or rejected |
| Rework | Lines changed after the first review |
| Defects | Hidden tests that failed |
| Cost and tools | What the tool shows, otherwise "not measured yet" |

Two clocks, because a change can be written quickly and be slow to review. One combined figure would hide that. `test_time_and_review_reported_separately` checks it.

## What it could show

What happened in these six tasks, for this one developer. No percentage for a team, and no claim that the result would hold elsewhere.

## What was measured instead

That the [gate](ARCHITECTURE.md#the-release-gate) finds wrong answers, whoever wrote the code. That says something about safety and nothing about speed.
