# Review package

What to inspect, area by area. The company is fictional, all data is synthetic and all roles are simulated.

**Independent review: pending.** No independent person has reviewed this stage. The owner approved the plan and the loyalty rules before the build. The 14 [decisions](../../DECISIONS.md#stage-26-the-loyalty-migration) were approved by Vamsi on 2026-12-26.

| Area | What to read | What backs it up | Not proven |
|---|---|---|---|
| Business | [Decision memo](DECISION_MEMO.md), [business case](BUSINESS_CASE.md), [options](ADR.md) | `test_business_case_claims_no_saving`, `test_freeze_moves_waves_not_tests` | any saving. Effort and yearly cost are assumptions |
| Implementation | [Architecture](ARCHITECTURE.md), [service contract](SERVICE_CONTRACT.md), [contract suite](CONTRACT_SUITE.md), [`loyalty/`](../../../loyalty) | `test_parity_on_120_transactions`, `test_two_workers_post_once`, `test_replay_after_crash`, `test_failed_migration_rolls_back`, `test_wave_rollback_returns_to_old_service` | speed, size, more than one computer |
| AI and data | [Rules](BUSINESS_SPEC.md), [coding standards](AI_CODING_STANDARDS.md), [developer study](DEVELOPER_STUDY.md) | `test_hand_worked_cases`, `test_gate_catches_other_faults`, `test_productivity_claim_unverified_without_comparison` | that AI made anything faster. That both services do not share a mistake |
| Operations | [Operations](OPERATIONS.md), [retirement plan](RETIREMENT_PLAN.md), [first day](ONBOARDING.md) | `test_directory_unavailable_posts_nothing`, `test_one_open_condition_is_enough_to_keep_the_old_service`, scenarios 16 to 18 | hosting, alerts, a real member directory or broker |
| Leadership | [Decision memo](DECISION_MEMO.md), [`decisions.json`](../../../exports/stage-26/decisions.json) | `test_recommender_cannot_approve_release` | approval inside a real company. The people and the disagreements are simulated |
| Public portfolio | [README](../../../README.md), [walkthrough](WALKTHROUGH.md), [presentation script](PRESENTATION_SCRIPT.md) | the snapshot scan and the link check in CI | a recording. The script is not one |
| Release hygiene | [Security](../../../SECURITY.md), [inventory](OPEN_SOURCE_INVENTORY.md), [changelog](../../../CHANGELOG.md) | `test_inventory_is_complete`, `test_every_library_was_scanned`, the secret scan in CI | flaws published after 2026-12-26, and flaws in the images and the Java runtime |

One AI model wrote the rules, the hand-worked records, both services, the gate and the tests, in separate sessions. Passing them is not independent proof.

## For a human reviewer

1. Work out ten records of [`hand_worked.csv`](../../../loyalty/contract/hand_worked.csv) yourself from the [rules](BUSINESS_SPEC.md). Compare with [`hand_worked_expected.csv`](../../../loyalty/contract/hand_worked_expected.csv).
2. Change one rule in the new service and run `python -m meridian contract`. Does it name your records?
3. Follow the [walkthrough](WALKTHROUGH.md) and try to approve your own release.
4. Pick three figures in the [decision memo](DECISION_MEMO.md) and find them in `reports/stage-26/`.
5. Read both services next to each other. Do they share an assumption that the rules do not state?

## Known limits

- The capacity plan is Stage 25's real export and the loyalty case is Stage 28's. Both are synthetic, and the plan rests on assumptions.
- Crash and reconnect tests depend on timing. On a heavily loaded computer, one of them can fail: the one that brings the database back did so once. It passed on GitHub and when the tests ran alone.
- The saved run belongs to one computer. CI builds and runs both services again on another one.
- Personas are not sign-in, and the loyalty services have none.

## Other stages

This stage changes no file of Stage 25. Whoever reads its export must rerun [the export tests](../../../tests/contracts/test_stage_26_export.py) if they change a shared record.
