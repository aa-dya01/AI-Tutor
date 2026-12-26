"""Tests for role-aware staff workspace data and account roles."""

from pathlib import Path

from database.db import create_user, db_session, get_user_by_username
from modules.role_portal import _overview_data, _require_role, get_role_navigation
from utils.helpers import hash_password


def test_user_roles_are_persisted(temp_db: Path) -> None:
    create_user("teacher_one", "teacher@example.edu", hash_password("Teacher123"), "Teacher One",
                role="instructor", db_path=temp_db)
    teacher = get_user_by_username("teacher_one", db_path=temp_db)
    assert teacher is not None
    assert teacher["role"] == "instructor"


def test_overview_data_returns_safe_academic_summary(monkeypatch, temp_db: Path) -> None:
    import modules.role_portal as portal
    monkeypatch.setattr(portal, "db_session", lambda: db_session(temp_db))
    data = _overview_data()
    assert "students" in data and "attempts" in data
    assert isinstance(data["learners"], list)
    assert all("password_hash" not in row for row in data["users"])


def test_role_gate_accepts_staff_and_rejects_student() -> None:
    assert _require_role({"role": "instructor"}, ("instructor", "admin")) is True
    assert _require_role({"role": "admin"}, ("instructor", "admin")) is True
    assert _require_role({"role": "student"}, ("instructor", "admin")) is False


def test_navigation_is_role_specific() -> None:
    student = get_role_navigation("student")
    instructor = get_role_navigation("instructor")
    admin = get_role_navigation("admin")
    assert "Adaptive Quiz" in student and "Admin Console" not in student
    assert instructor == ["Dashboard", "Academic Workspace"]
    assert admin == ["Dashboard", "Admin Console"]
    assert get_role_navigation("unknown") == []
