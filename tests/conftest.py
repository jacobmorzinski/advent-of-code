import shutil
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures" / "solutions"


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def need_task():
    if shutil.which("task") is None:
        pytest.skip("Task is not on PATH")
