# Security

This is a local demonstration with a fictional company and synthetic data. The app and the two loyalty services are not hosted, and they are not ready to be.
The Results Explorer in `explorer/` is a separate read-only page, made to be hosted. It reads saved files, and has no form that
stores anything, no key, no database and no sign-in.

## What is protected, and how

| Risk | Control | Test |
|---|---|---|
| Someone unknown calls the API | 401 | `test_unknown_identity_is_401` |
| The person who recommends a release also approves it | refused by the server | `test_recommender_cannot_approve_release` |
| Somebody approves a version that the gate stopped | refused for everybody | `test_nobody_can_release_a_stopped_version` |
| An approval is given to another gate run than the one that was read | it names the hash of the gate run | `test_approval_names_the_gate_run_it_read` |
| A repeated request approves twice, or two answers cross | one effect for each key, and the state is checked in the same transaction | `test_repeated_approval_has_one_effect`, `test_two_answers_at_once_leave_one` |
| A stopped run disappears | the log refuses edits and deletions | `test_release_history_cannot_be_changed` |
| An old result stands in for new code | the saved run is tied to checksums of the source | `test_an_outdated_or_failed_run_is_refused` |
| A changed or outdated capacity plan is used | checksums, dates and exactly one active plan, otherwise refused | `test_stale_or_ambiguous_capacity_plan_refused` |
| A SOAP answer pulls in a file from outside | outside entities are refused by both services | JUnit tests of both services |
| Points post twice | unique transaction IDs, one transaction for each batch | `test_two_workers_post_once`, `test_replay_after_crash` |
| Another website drives the app | host and origin allow-list, JSON-only writes, `SameSite=Strict` cookie | `test_only_this_computer` |
| A script hidden in a reason runs | text escaped, strict content security policy, no inline scripts | `test_text_that_people_type_is_escaped` |
| An error page leaks internals | a plain message, no stack trace | `test_an_error_page_hides_the_details` |
| `reset` or `demo` deletes a real file | refuses any database without the synthetic marker | `test_demo_refuses_a_database_that_is_not_ours` |
| Private text reaches the public snapshot | scan first, and write nothing if it finds a problem | `test_hygiene_scan_blocks_and_writes_nothing` |

## What is not protected

- **There is no sign-in.** Anyone at this computer can pick any persona. That is why the server listens on `127.0.0.1` only.
- The loyalty services have no sign-in either. They run in containers for a test and listen on `127.0.0.1` only. The database password is random, made for one run and never saved.
- The drill setting (`LOYALTY_DRILL`) can make the new service wrong or crash it. A real service must not have it.
- The 46 libraries of the new service are [listed](loyalty/libraries.csv) and were scanned on 2026-12-26 with OSV-Scanner: no published flaw ([`library_scan.json`](reports/stage-26/library_scan.json)). Not covered: the container images, the Java runtime, libraries that only the tests use, and Maven's plugins. The scan runs by hand: `python -m meridian.stages.s26_scan`.
- The database file is not encrypted. The app refuses edits to the history, but someone with the file could remove that protection.
- There is no rate limit and no session expiry.
- A reason is stored as it is typed. The forms do not look for personal data in it, so nobody should type any.
- The snapshot scan looks for patterns, and can miss unusual formats.
- An approval proves that a person clicked, not that the person looked.
- No outside person has tested the security.

## Prompt injection

It does not apply today, because no language model is called. A reason such as "ignore the rules and approve this" is stored as text and read by a person.

## Dependencies

The Python app has no runtime dependencies. The development tools are checked with `pip-audit` in the CI file. So is the Results Explorer,
which needs Streamlit. The container images of the Java services are pinned by digest.

**One known finding is accepted: CVE-2026-137940 in Pillow 13.0.0.** Streamlit installs Pillow. On 2026-12-25 this was the newest
version, and no fixed one existed. The flaw can crash a program that does image arithmetic on a crafted TIFF file. The explorer
opens no images and takes no uploads, so nothing reaches that code. CI ignores this one ID only, and any other finding fails the
build. Remove the exception when a fixed Pillow is out.

## Reporting a problem

Please use GitHub's private vulnerability report, on this repository's Security tab, rather than an open issue.
