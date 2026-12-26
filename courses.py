"""My Courses & Interactive Course Catalog Module (Aspira-inspired UI)."""

from typing import Any, Dict, List

import streamlit as st

from database.db import (
    enroll_in_course,
    get_all_subjects,
    get_enrolled_subject_ids,
    get_learning_progress_for_user,
    get_topics_by_subject,
    unenroll_course,
)
from utils.helpers import difficulty_badge

BANNER_GRADIENTS = {
    "MATH": "linear-gradient(135deg, #0ea5e9 0%, #4f46e5 60%, #312e81 100%)",
    "PYTH": "linear-gradient(135deg, #f59e0b 0%, #7c3aed 65%, #3b0764 100%)",
    "DSA": "linear-gradient(135deg, #8b5cf6 0%, #ec4899 65%, #4c1d95 100%)",
    "AIML": "linear-gradient(135deg, #10b981 0%, #2563eb 65%, #1e1b4b 100%)",
}

SUBJECT_RATINGS = {
    "MATH": "4.8",
    "PYTH": "4.9",
    "DSA": "4.7",
    "AIML": "4.9",
}


def _compute_subject_progress(
    subject_id: int, progress_rows: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Aggregate BKT mastery, difficulty, and next recommended topic for a subject."""
    subj_topics = [p for p in progress_rows if p["subject_id"] == subject_id]
    if not subj_topics:
        return {
            "progress_pct": 0,
            "difficulty": "beginner",
            "next_topic_id": None,
            "topics_count": 0,
            "mastered_count": 0,
        }

    # Normalize progress around mastery threshold (0.85 -> 100% course mastery)
    avg_mastery = sum(float(t["mastery_probability"]) for t in subj_topics) / len(subj_topics)
    progress_pct = min(100, int(round((avg_mastery / 0.85) * 100)))
    mastered_count = sum(1 for t in subj_topics if t["is_mastered"])

    # Determine representative adaptive difficulty across the subject
    diff_rank = {"beginner": 0, "intermediate": 1, "advanced": 2}
    attempted = [t for t in subj_topics if t["attempts_count"] > 0]
    if attempted:
        top_diff = max(attempted, key=lambda t: diff_rank.get(t["current_difficulty"], 0))["current_difficulty"]
    else:
        top_diff = "beginner"

    # Next topic: lowest mastery unmastered topic in curriculum order
    unmastered = [t for t in subj_topics if not t["is_mastered"]]
    next_topic = (
        min(unmastered, key=lambda t: (t["order_index"], t["mastery_probability"]))
        if unmastered
        else subj_topics[0]
    )

    return {
        "progress_pct": progress_pct,
        "difficulty": top_diff,
        "next_topic_id": next_topic["topic_id"],
        "next_topic_name": next_topic["topic_name"],
        "topics_count": len(subj_topics),
        "mastered_count": mastered_count,
    }


def render_courses(user: Dict[str, Any]) -> None:
    """Render the visual My Courses & Explore Catalog page."""
    subjects = get_all_subjects()
    enrolled_ids = set(get_enrolled_subject_ids(user["id"]))
    progress_rows = get_learning_progress_for_user(user["id"])

    if "courses_explore_mode" not in st.session_state:
        st.session_state["courses_explore_mode"] = False

    # Header Row: Title | Search | + Explore New Courses
    h_col1, h_col2, h_col3 = st.columns([2.1, 1.5, 1.2], gap="medium")
    with h_col1:
        heading = "Explore All Courses" if st.session_state["courses_explore_mode"] else "My Courses"
        st.markdown(f"## {heading}")
    with h_col2:
        search_query = st.text_input(
            "Search courses",
            placeholder="Search courses or topics...",
            label_visibility="collapsed",
        ).strip().lower()
    with h_col3:
        btn_label = (
            "View Enrolled Only"
            if st.session_state["courses_explore_mode"]
            else "+ Explore New Courses"
        )
        if st.button(btn_label, type="primary", use_container_width=True):
            st.session_state["courses_explore_mode"] = not st.session_state["courses_explore_mode"]
            st.rerun()

    # Category Filter Pills
    categories = ["All"] + sorted({s.get("category", "Computer Science") for s in subjects})
    selected_cat = st.radio(
        "Category Filter",
        categories,
        horizontal=True,
        label_visibility="collapsed",
    )

    # Filter subjects
    filtered_subjects: List[Dict[str, Any]] = []
    for subj in subjects:
        is_enrolled = subj["id"] in enrolled_ids
        if not st.session_state["courses_explore_mode"] and not is_enrolled:
            continue
        if selected_cat != "All" and subj.get("category") != selected_cat:
            continue
        if search_query:
            haystack = f"{subj['name']} {subj['description']} {subj.get('tags', '')} {subj.get('category', '')}".lower()
            if search_query not in haystack:
                continue
        filtered_subjects.append(subj)

    if not filtered_subjects:
        st.info("No courses match your filter. Click '+ Explore New Courses' to browse all available subjects.")
        return

    # 3-Column Card Grid
    cols = st.columns(3, gap="large")
    for idx, subj in enumerate(filtered_subjects):
        col = cols[idx % 3]
        stats = _compute_subject_progress(subj["id"], progress_rows)
        is_enrolled = subj["id"] in enrolled_ids
        code = subj["code"]
        banner_bg = BANNER_GRADIENTS.get(code, BANNER_GRADIENTS["DSA"])
        rating = SUBJECT_RATINGS.get(code, "4.8")
        diff_key = stats["difficulty"]
        tags = [t.strip() for t in (subj.get("tags") or "").split(",") if t.strip()]
        tags_html = "".join(f"<span class='course-tag'>{t}</span>" for t in tags)

        with col:
            st.markdown(
                f"""
                <div class="course-card">
                    <div class="course-banner" style="background: {banner_bg};">
                        <div class="course-banner-top">
                            <span class="course-code-watermark">{code}</span>
                            <span style="font-size:0.75rem; opacity:0.9;">{stats['mastered_count']}/{stats['topics_count']} Topics Mastered</span>
                        </div>
                        <div class="course-banner-bottom">
                            <span class="course-cat-pill">{subj.get('category', 'STEM')}</span>
                            <span class="course-rating-pill">★ {rating}</span>
                        </div>
                    </div>
                    <div class="course-body">
                        <div class="course-meta-row">
                            <span class="diff-pill diff-{diff_key}">{difficulty_badge(diff_key)}</span>
                            <span class="course-hours">{subj.get('estimated_hours', 15)} hours</span>
                        </div>
                        <div class="course-title">{subj['name']}</div>
                        <div class="course-desc">{subj['description']}</div>
                        <div class="course-progress-row">
                            <span>Progress</span>
                            <span>{stats['progress_pct']}%</span>
                        </div>
                        <div class="goal-bar-track">
                            <div class="goal-bar-fill" style="width: {stats['progress_pct']}%;"></div>
                        </div>
                        <div class="course-tags">{tags_html}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if is_enrolled:
                b1, b2 = st.columns([2.2, 1])
                if b1.button(
                    "Continue Learning",
                    key=f"course_cont_{subj['id']}",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state["quiz_preset_topic_id"] = stats["next_topic_id"]
                    st.session_state["quiz_preset_difficulty"] = stats["difficulty"]
                    st.session_state["selected_nav"] = "Adaptive Quiz"
                    st.rerun()
                if b2.button(
                    "Notes",
                    key=f"course_notes_{subj['id']}",
                    use_container_width=True,
                ):
                    st.session_state["resource_preset_topic_id"] = stats["next_topic_id"]
                    st.session_state["selected_nav"] = "Learning Resources"
                    st.rerun()
            else:
                if st.button(
                    "Enroll Now",
                    key=f"course_enroll_{subj['id']}",
                    type="primary",
                    use_container_width=True,
                ):
                    enroll_in_course(user["id"], subj["id"])
                    st.success(f"Enrolled in {subj['name']}!")
                    st.rerun()

            with st.expander("Course Curriculum & Topics"):
                topics = get_topics_by_subject(subj["id"])
                prog_by_id = {p["topic_id"]: p for p in progress_rows}
                for t in topics:
                    tp = prog_by_id.get(t["id"], {})
                    m_pct = tp.get("mastery_probability", 0.25) * 100
                    st.markdown(
                        f"- **{t['name']}** — `{m_pct:.0f}%` mastery "
                        f"({difficulty_badge(tp.get('current_difficulty', 'beginner'))})"
                    )
                if is_enrolled and len(enrolled_ids) > 1:
                    if st.button("Unenroll", key=f"unenroll_{subj['id']}"):
                        unenroll_course(user["id"], subj["id"])
                        st.rerun()
