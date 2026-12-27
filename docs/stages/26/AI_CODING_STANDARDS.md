# AI coding standards

For the engineers of a fictional company. They are short on purpose: a rule that nobody remembers protects nobody.

1. **A person owns every change.** "The assistant wrote it" is not an answer in a review.
2. **Rules and tests come first.** Generated code is written against them, never the other way round.
3. **Saved answers are never edited to pass a test.** If a saved answer is wrong, the rules get a new version and a decision.
4. **Two services that check each other are written apart.** Neither writer sees the other's code, or its answer for any record.
5. **No secrets and no personal data in a prompt.**
6. **A new library needs approval:** purpose, license, support dates, known flaws.
7. **The same gate for everybody.** Generated changes get no shortcut.
8. **Small changes.** One purpose each, short enough to read in full.
9. **Say where AI was used** in the pull request.
10. **Some things stay with people:** approving a release, changing the gate, touching live data.
11. **No claim about speed without a fair comparison.** See the [method](DEVELOPER_STUDY.md).

## Which of these the code enforces

| Rule | Enforced by |
|---|---|
| 3 | Checksums over the saved answers, `test_a_changed_saved_output_is_noticed` |
| 7 | Scenario 16: a [planted wrong change that an AI model wrote](../../../loyalty/contract/patches/generated-change.patch) is stopped |
| 10 | `test_recommender_cannot_approve_release`, `test_nobody_can_release_a_stopped_version` |
| 11 | `test_productivity_claim_unverified_without_comparison` |

The others depend on reviewers. No tool here checks them.

## How they were followed in this stage

An AI model wrote the rules, the hand-worked cases, both services, the gate and these pages. The owner of the project approved the rules before any code. Rule 4 was followed with separate sessions: one for each service, one for the hand-worked cases. The contract page showed both writers the expected totals of the 120 records. **The same model behind all of them could still make the same mistake twice.** No independent person has reviewed the code yet.
