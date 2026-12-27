"""Both loyalty services, for real, in containers. Without Docker these tests are skipped, never passed.

One contract run serves them all. Each test looks at its own group of checks and names every one that failed.
`MERIDIAN_CONTRACT_RUN=saved` looks at the committed run instead, after checking that it belongs to this very code.
"""

from __future__ import annotations

import os

import pytest

from meridian.stages import s26_contract, s26_docker, s26_pipeline

pytestmark = pytest.mark.loyalty

LEAST = {  # test: how many checks it must have at the least, so an empty group cannot pass
    "test_legacy_reproduces_saved_outputs_on_java_8": 5,
    "test_hand_worked_cases": 4,
    "test_parity_on_120_transactions": 4,
    "test_balances_and_rejections_reconcile": 2,
    "test_rounding_mismatch_stops_release": 7,
    "test_rollback_restores_parity": 3,
    "test_gate_catches_other_faults": 20,
    "test_eight_expiry_cases_in_both_services": 21,
    "test_24_months_is_not_730_days": 2,
    "test_expiry_runs_once_a_month": 5,
    "test_expiry_and_a_batch_at_the_same_time": 2,
    "test_two_workers_post_once": 2,
    "test_replay_after_crash": 10,
    "test_directory_unavailable_posts_nothing": 2,
    "test_malformed_batch_refused": 2,
    "test_rest_contract": 11,
    "test_events_carry_schema_version": 5,
    "test_failed_migration_rolls_back": 4,
    "test_previous_code_runs_on_new_schema": 4,
    "test_wave_rollback_returns_to_old_service": 11,
    "test_scenarios_16_17_18": 6,
    "test_inventory_is_complete": 2,
    "test_run_finishes": 14,
}


@pytest.fixture(scope="session")
def run():
    if os.environ.get("MERIDIAN_CONTRACT_RUN") == "saved":
        return s26_pipeline.saved_run()
    if not s26_docker.available():
        pytest.skip("Docker does not answer. These tests need it")
    return s26_contract.run(write=False)


@pytest.mark.parametrize("name", LEAST)
def test_contract(run, name):
    found = [c for c in run["checks"] if c["test"] == name]
    assert len(found) >= LEAST[name]
    assert [c for c in found if not c["passed"]] == []


def test_no_check_is_left_out(run):
    assert {c["test"] for c in run["checks"]} == set(LEAST)


@pytest.mark.parametrize("name", ["legacy", "modern"])
def test_java_unit_tests(name):
    """Each service's own JUnit tests, in its own Java version, without network."""
    if os.environ.get("MERIDIAN_CONTRACT_RUN") == "saved":
        pytest.skip("the saved run does not hold the JUnit tests")
    if not s26_docker.available():
        pytest.skip("Docker does not answer. These tests need it")
    assert s26_docker.build(name, tests=True).exists()
