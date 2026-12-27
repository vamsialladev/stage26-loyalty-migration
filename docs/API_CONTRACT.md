# API contract

Local only, and personas instead of sign-in: see [security](../SECURITY.md). `GET /api/v1/health` answers with `status`, `version` and `release_events`.

## Stage 26, the loyalty migration

Routes are in [`meridian/web/stage26.py`](../meridian/web/stage26.py), and the rules for releases in [`s26_release.py`](../meridian/stages/s26_release.py).
[`test_s26_app.py`](../tests/integration/test_s26_app.py) checks them over HTTP. The two loyalty services have a contract of their own:
[files, addresses and error codes](stages/26/SERVICE_CONTRACT.md).

| | |
|---|---|
| Owner | Head of Platform (simulated) |
| Base path | `/api/v1/stage26` |
| Who may read | Head of Platform, CTO, engineering operations lead, loyalty business owner, and the group office |

| Route | Who | Body or answer |
|---|---|---|
| `GET /releases`, `GET /releases/{id}` | readers | each version that the gate looked at, with its state, history and `gate_hash`. One release also has both services' answers for each record that differs |
| `GET /wave-plan`, `GET /retirement`, `GET /contract-run` | readers | the reports of the same name |
| `POST /releases/{id}/recommend` | Head of Platform | `action_key`, `reason` |
| `POST /releases/{id}/approve`, `POST /releases/{id}/decline` | CTO, and never the person who recommended | `action_key`, `reason`, `gate_hash` |
| `POST /releases/{id}/appeal` | loyalty business owner | `action_key`, `reason`. The release then needs a new recommendation |

A repeat with the same key answers 200 with `replayed: true`. A stopped version answers 409 to a recommendation or an approval, whoever asks.

### Files for Stage 30

In `exports/stage-26/`, schema version 1.0, with a checksum for each file in `manifest.json`. The manifest also names the contract run and every stand-in.

| File | Schema | What it holds |
|---|---|---|
| `parity_results.json` | `stage-26-parity-results` | each version and batch: verdict, counts, and the records that differ |
| `remaining_risks.json` | `stage-26-remaining-risks` | what is still open, with an owner and a next step |
| `wave_plan.json` | `stage-26-wave-plan` | the quarter of each step under each capacity plan |
| `decisions.json`, `evidence.json` | `stage-26-decisions`, `stage-26-evidence` | the decisions with their reasons and who disagreed, and the evidence with its limits |

Stage 30 does not exist yet. [`test_stage_26_export.py`](../tests/contracts/test_stage_26_export.py) holds a small stand-in reader.
