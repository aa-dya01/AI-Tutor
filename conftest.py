"""Pytest fixtures for isolated SQLite database testing."""

from pathlib import Path

import pytest

from database.db import init_db


@pytest.fixture
def temp_db(tmp_path: Path) -> Path:
    """Create a fresh, seeded SQLite database inside pytest's tmp_path."""
    db_file = tmp_path / "test_ai_tutor.db"
    init_db(db_path=db_file, seed=True)
    return db_file
