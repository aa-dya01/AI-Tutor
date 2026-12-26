"""Authentication, password hashing, session persistence, and profile tests."""

from pathlib import Path

from database.db import (
    delete_session,
    get_student_profile,
    get_user_by_session_token,
    update_student_profile,
)
from modules.authentication import authenticate_student, register_student
from utils.helpers import hash_password, verify_password


def test_password_hashing_roundtrip() -> None:
    hashed = hash_password("SecurePass123")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("SecurePass123", hashed) is True
    assert verify_password("WrongPass123", hashed) is False


def test_register_login_and_persistent_session(temp_db: Path) -> None:
    ok, msg, uid = register_student(
        username="anish_test",
        email="anish@example.edu",
        password="Password1",
        full_name="Anish Student",
        db_path=temp_db,
    )
    assert ok is True, msg
    assert uid is not None

    # Duplicate username rejected
    ok_dup, _msg_dup, _ = register_student(
        username="anish_test",
        email="other@example.edu",
        password="Password1",
        full_name="Duplicate",
        db_path=temp_db,
    )
    assert ok_dup is False

    # Login succeeds and issues persistent session token
    ok_login, _, user, token = authenticate_student("anish_test", "Password1", db_path=temp_db)
    assert ok_login is True
    assert user is not None and token is not None

    restored = get_user_by_session_token(token, db_path=temp_db)
    assert restored is not None
    assert restored["id"] == uid

    # Profile update persists across lookups
    update_student_profile(
        user_id=uid,
        grade_level="Undergraduate (3rd-4th Year)",
        learning_style="Visual",
        target_score=92.0,
        study_hours_per_week=10.5,
        preferred_difficulty="intermediate",
        theme_preference="dark",
        bio="AIML Honors",
        db_path=temp_db,
    )
    prof = get_student_profile(uid, db_path=temp_db)
    assert prof is not None
    assert prof["learning_style"] == "Visual"
    assert prof["target_score"] == 92.0
    assert prof["theme_preference"] == "dark"

    # Logout invalidates session
    delete_session(token, db_path=temp_db)
    assert get_user_by_session_token(token, db_path=temp_db) is None
