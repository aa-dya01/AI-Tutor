"""Headless Streamlit AppTest verification for AI Tutor UI & complete student workflow."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import config
from database.db import get_quiz_attempts_for_user, get_user_by_username, init_db


def test_streamlit_app_full_workflow(tmp_path: Path, monkeypatch) -> None:
    """Verify app.py boots from fresh DB, registers, logs in, takes a quiz, and navigates all pages."""
    test_db = tmp_path / "ui_workflow.db"
    monkeypatch.setattr(config, "DB_PATH", test_db)
    init_db(db_path=test_db, seed=True)

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=25)
    at.run()
    assert not at.exception, f"App raised exception on initial load: {at.exception}"

    # Register a new student via the Registration form
    at.text_input[2].set_value("UI Audit Student")
    at.text_input[3].set_value("ui_audit_user")
    at.text_input[4].set_value("ui_audit@example.edu")
    at.text_input[5].set_value("AuditPass123")
    at.text_input[6].set_value("AuditPass123")
    at.button[1].click()
    at.run()
    assert not at.exception

    # Sign in via Login form
    at.text_input[0].set_value("ui_audit_user")
    at.text_input[1].set_value("AuditPass123")
    at.button[0].click()
    at.run()
    assert not at.exception, f"Exception after login: {at.exception}"

    # Navigate to Adaptive Quiz and complete a 3-question quiz end-to-end
    at.sidebar.radio[0].set_value("Adaptive Quiz")
    at.run()
    assert not at.exception

    # Set slider (index 0) to 3 questions and click "Start Adaptive Quiz"
    at.slider[0].set_value(3)
    start_btn = next(b for b in at.button if b.label == "Start Adaptive Quiz")
    start_btn.click()
    at.run()
    assert not at.exception, f"Exception starting quiz: {at.exception}"

    # Answer 3 questions sequentially
    for _ in range(3):
        next_btn = next(
            b for b in at.button if b.label in ("Next Question", "Submit Quiz")
        )
        next_btn.click()
        at.run()
        assert not at.exception, f"Exception during quiz step: {at.exception}"

    # Verify attempt was persisted in SQLite
    user = get_user_by_username("ui_audit_user", db_path=test_db)
    assert user is not None
    attempts = get_quiz_attempts_for_user(user["id"], db_path=test_db)
    assert len(attempts) == 1

    # Capture persistent session token from query_params and simulate app restart
    session_token = at.query_params["session"][0] if isinstance(at.query_params["session"], list) else at.query_params["session"]
    assert session_token

    # Navigate across every remaining page cleanly
    for page_name in [
        "Dashboard",
        "My Courses",
        "Learning Paths",
        "Goals & Streaks",
        "AI Tutor Assistant",
        "Learning Resources",
        "Analytics & ML Insights",
        "Student Profile",
    ]:
        at.sidebar.radio[0].set_value(page_name)
        at.run()
        assert not at.exception, f"Exception on page '{page_name}': {at.exception}"

    # Simulate fresh AppTest (restarted Streamlit session) with persisted session query param
    at_restarted = AppTest.from_file(app_path, default_timeout=25)
    at_restarted.query_params["session"] = session_token
    at_restarted.run()
    assert not at_restarted.exception
    # Sidebar radio should exist because user was restored without login screen
    assert len(at_restarted.sidebar.radio) == 1
