from __future__ import annotations

import pytest

from meridian import paths
from meridian.core import scenario
from meridian.stages import shared


@pytest.fixture(scope="session")
def base():
    return scenario.load_baseline(paths.CONFIG / "baseline.json")


@pytest.fixture
def db(tmp_path):
    d = shared.open_store(tmp_path / "t.db")
    yield d
    d.close()


@pytest.fixture(scope="session")
def demo26_run(tmp_path_factory):
    """One full demo in a temporary folder: (summary, output folder, database path). It reads the saved contract run, so
    it needs no Docker."""
    from meridian.stages import s26_pipeline
    root = tmp_path_factory.mktemp("demo26")
    mp = pytest.MonkeyPatch()
    mp.setenv("MERIDIAN_OUT", str(root))
    try:
        out = s26_pipeline.demo(root / "demo.db")
    finally:
        mp.undo()
    return out, root, root / "demo.db"
