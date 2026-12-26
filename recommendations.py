"""Intelligent Recommendation Engine & Personalized Revision Planner."""

from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st

import config
from database.db import (
    get_learning_progress_for_user,
    get_recommendations_for_user,
    get_resources_by_topic,
    get_student_profile,
    mark_recommendation_completed,
    replace_user_recommendations,
)
from ml_models.adaptive_engine import step_difficulty
from ml_models.performance_prediction import get_predictor
from utils.helpers import difficulty_badge, mastery_status_label


def build_recommendations_for_user(
    user_id: int, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    """Analyze student history, BKT mastery, ML predictions, and prerequisites."""
    progress_list = get_learning_progress_for_user(user_id, db_path=db_path)
    progress_by_topic = {p["topic_id"]: p for p in progress_list}
    predictor = get_predictor()
    topic_preds = {
        t["topic_id"]: t
        for t in predictor.predict_topic_mastery_probabilities(user_id, db_path=db_path)
    }

    recs: List[Dict[str, Any]] = []
    seen_keys = set()

    def add_rec(rec: Dict[str, Any]) -> None:
        key = (rec["topic_id"], rec["recommendation_type"])
        if key not in seen_keys:
            seen_keys.add(key)
            recs.append(rec)

    # 1. Inspect attempted weak topics & prerequisite dependencies
    attempted = [p for p in progress_list if p["attempts_count"] > 0]
    for item in attempted:
        topic_id = item["topic_id"]
        topic_name = item["topic_name"]
        mastery = float(item["mastery_probability"])
        avg_score = float(item["avg_score"])
        lr_prob = topic_preds.get(topic_id, {}).get("lr_mastery_prob")
        is_weak = (
            mastery < config.WEAK_TOPIC_MASTERY_THRESHOLD
            or avg_score < 60.0
            or (lr_prob is not None and lr_prob < 0.50)
        )

        if is_weak:
            prereq_id = item.get("prerequisite_topic_id")
            if prereq_id and prereq_id in progress_by_topic:
                prereq = progress_by_topic[prereq_id]
                prereq_mastery = float(prereq["mastery_probability"])
                if (
                    prereq["attempts_count"] == 0
                    or prereq_mastery < config.PREREQUISITE_MASTERY_THRESHOLD
                ):
                    add_rec(
                        {
                            "topic_id": prereq_id,
                            "recommendation_type": "prerequisite",
                            "priority": 1,
                            "recommended_difficulty": "beginner",
                            "title": f"Strengthen Prerequisite: {prereq['topic_name']} before {topic_name}",
                            "reason": (
                                f"Performance in {topic_name} is currently {avg_score:.0f}% "
                                f"(BKT mastery {mastery:.0%}), and prerequisite '{prereq['topic_name']}' "
                                f"has {prereq_mastery:.0%} mastery."
                            ),
                            "action_plan": (
                                f"1) Review foundational notes in {prereq['topic_name']}. "
                                f"2) Complete a Beginner quiz in {prereq['topic_name']} to reach >=70% mastery. "
                                f"3) Return to {topic_name} at Beginner level."
                            ),
                        }
                    )

            # Always provide a targeted remedial plan for the weak topic itself
            target_diff = "beginner" if mastery < 0.45 or avg_score < 50.0 else item["current_difficulty"]
            add_rec(
                {
                    "topic_id": topic_id,
                    "recommendation_type": "study_material",
                    "priority": 1 if not prereq_id else 2,
                    "recommended_difficulty": target_diff,
                    "title": f"Foundational Review & Practice: {topic_name}",
                    "reason": (
                        f"Knowledge gap detected in {topic_name}: avg score {avg_score:.1f}%, "
                        f"BKT mastery {mastery:.0%}"
                        + (f", LR mastery prob {lr_prob:.0%}." if lr_prob is not None else ".")
                    ),
                    "action_plan": (
                        f"1) Study the {difficulty_badge(target_diff)} notes & worked examples for {topic_name}. "
                        f"2) Attempt a {difficulty_badge(target_diff)} adaptive quiz (aim for >=80% to unlock the next tier)."
                    ),
                }
            )
        elif mastery >= config.MASTERY_THRESHOLD and item["current_difficulty"] != "advanced":
            next_diff = step_difficulty(item["current_difficulty"], +1)
            add_rec(
                {
                    "topic_id": topic_id,
                    "recommendation_type": "advance_challenge",
                    "priority": 3,
                    "recommended_difficulty": next_diff,
                    "title": f"Level Up {topic_name} to {difficulty_badge(next_diff)}",
                    "reason": (
                        f"Strong mastery ({mastery:.0%}) and {avg_score:.1f}% average in {topic_name}."
                    ),
                    "action_plan": f"Challenge yourself with a {difficulty_badge(next_diff)} quiz in {topic_name}.",
                }
            )
        elif 0.55 <= mastery < config.MASTERY_THRESHOLD:
            add_rec(
                {
                    "topic_id": topic_id,
                    "recommendation_type": "remedial_quiz",
                    "priority": 3,
                    "recommended_difficulty": item["current_difficulty"],
                    "title": f"Consolidate Mastery in {topic_name}",
                    "reason": (
                        f"You are developing proficiency ({mastery:.0%} BKT mastery) in {topic_name}; "
                        f"one strong quiz can push you past the {config.MASTERY_THRESHOLD:.0%} mastery threshold."
                    ),
                    "action_plan": f"Take one {difficulty_badge(item['current_difficulty'])} practice quiz in {topic_name}.",
                }
            )

    # 2. Recommend foundational starter / next unattempted topics
    unattempted = [p for p in progress_list if p["attempts_count"] == 0]
    for item in unattempted:
        prereq_id = item.get("prerequisite_topic_id")
        prereq_ready = True
        if prereq_id and prereq_id in progress_by_topic:
            prereq_ready = (
                float(progress_by_topic[prereq_id]["mastery_probability"])
                >= config.PREREQUISITE_MASTERY_THRESHOLD
            )
        if prereq_id is None or prereq_ready:
            add_rec(
                {
                    "topic_id": item["topic_id"],
                    "recommendation_type": "remedial_quiz" if attempted else "revision_plan",
                    "priority": 4 if attempted else 2,
                    "recommended_difficulty": "beginner",
                    "title": f"Explore Next Topic: {item['topic_name']} ({item['subject_name']})",
                    "reason": (
                        "Prerequisites satisfied — ready to start diagnostic baseline quiz."
                        if prereq_id
                        else "Foundational curriculum topic not yet attempted."
                    ),
                    "action_plan": f"Start with a Beginner diagnostic quiz in {item['topic_name']}.",
                }
            )
        if len(recs) >= 8:
            break

    recs.sort(key=lambda r: (r["priority"], r["topic_id"]))
    return recs[:8]


def generate_and_save_recommendations(
    user_id: int, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    """Recompute and persist personalized recommendations in SQLite."""
    recs = build_recommendations_for_user(user_id, db_path=db_path)
    replace_user_recommendations(user_id, recs, db_path=db_path)
    return get_recommendations_for_user(user_id, include_completed=False, db_path=db_path)


def build_personalized_revision_plan(
    user_id: int, db_path: Optional[Path] = None
) -> List[Dict[str, str]]:
    """Create a structured 5-step / weekly revision schedule based on actual gaps & study hours."""
    profile = get_student_profile(user_id, db_path=db_path) or {}
    weekly_hours = float(profile.get("study_hours_per_week", 6.0))
    session_min = max(20, int(round((weekly_hours * 60) / 5)))

    progress = get_learning_progress_for_user(user_id, db_path=db_path)
    # Sort lowest mastery & attempted gaps first
    prioritized = sorted(
        progress,
        key=lambda p: (
            0 if p["attempts_count"] > 0 and p["mastery_probability"] < 0.65 else 1,
            p["mastery_probability"],
            p["order_index"],
        ),
    )[:5]

    days = ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5"]
    plan: List[Dict[str, str]] = []
    for day, topic in zip(days, prioritized):
        mastery = float(topic["mastery_probability"])
        status = mastery_status_label(mastery)
        diff = topic["current_difficulty"]
        resources = get_resources_by_topic(topic["topic_id"], db_path=db_path)
        res_title = resources[0]["title"] if resources else f"{topic['topic_name']} Study Notes"
        plan.append(
            {
                "day": day,
                "topic": f"{topic['topic_name']} ({topic['subject_name']})",
                "status": f"{status} ({mastery:.0%})",
                "duration": f"{session_min} mins",
                "focus": f"Study '{res_title}' + complete {difficulty_badge(diff)} quiz",
            }
        )
    return plan


def render_recommendations(user: Dict[str, Any]) -> None:
    """Render the Intelligent Recommendations & Revision Plan page."""
    st.markdown("## Personalized Recommendations & Revision Plan")
    st.caption(
        "Recommendations adapt dynamically from your quiz history, BKT mastery estimates, "
        "Logistic Regression proficiency predictions, and curriculum prerequisite dependencies."
    )

    col_top1, col_top2 = st.columns([3, 1])
    with col_top2:
        if st.button("Refresh Recommendations", use_container_width=True, type="primary"):
            generate_and_save_recommendations(user["id"])
            st.success("Recommendations updated from your latest learning progress.")
            st.rerun()

    recs = get_recommendations_for_user(user["id"], include_completed=True)
    if not recs:
        recs = generate_and_save_recommendations(user["id"])

    active_recs = [r for r in recs if not r["is_completed"]]
    completed_recs = [r for r in recs if r["is_completed"]]

    with col_top1:
        st.info(
            f"**{len(active_recs)} active recommendations** tailored to your current knowledge state "
            f"({len(completed_recs)} completed)."
        )

    tab_active, tab_plan, tab_done = st.tabs(
        ["Active Recommendations", "Personalized Study Plan", "Completed"]
    )

    with tab_active:
        if not active_recs:
            st.success("All active recommendations completed! Click 'Refresh Recommendations' to generate new targets.")
        for rec in active_recs:
            badge_color = {
                "prerequisite": "Critical Prerequisite",
                "study_material": "Knowledge Gap",
                "remedial_quiz": "Practice Target",
                "advance_challenge": "Level Up",
                "revision_plan": "Starter Path",
            }.get(rec["recommendation_type"], "Recommendation")

            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f"### {rec['title']}")
                    st.markdown(
                        f"**Category:** `{badge_color}` | **Subject:** `{rec['subject_name']}` | "
                        f"**Recommended Difficulty:** `{difficulty_badge(rec['recommended_difficulty'])}` | "
                        f"**Priority:** `P{rec['priority']}`"
                    )
                    st.write(f"**Why:** {rec['reason']}")
                    st.write(f"**Action Plan:** {rec['action_plan']}")
                with c2:
                    if st.button(
                        "Start Quiz",
                        key=f"rec_quiz_{rec['id']}",
                        use_container_width=True,
                        type="primary",
                    ):
                        st.session_state["quiz_preset_topic_id"] = rec["topic_id"]
                        st.session_state["quiz_preset_difficulty"] = rec["recommended_difficulty"]
                        st.session_state["selected_nav"] = "Adaptive Quiz"
                        st.rerun()

                    if st.button(
                        "Study Notes",
                        key=f"rec_res_{rec['id']}",
                        use_container_width=True,
                    ):
                        st.session_state["resource_preset_topic_id"] = rec["topic_id"]
                        st.session_state["selected_nav"] = "Learning Resources"
                        st.rerun()

                    if st.button(
                        "Mark Done",
                        key=f"rec_done_{rec['id']}",
                        use_container_width=True,
                    ):
                        mark_recommendation_completed(rec["id"], user["id"], True)
                        st.rerun()

    with tab_plan:
        st.markdown("### 5-Day Adaptive Revision Schedule")
        plan = build_personalized_revision_plan(user["id"])
        for step in plan:
            with st.container(border=True):
                p1, p2, p3 = st.columns([1, 2, 3])
                p1.markdown(f"**{step['day']}**\n\n{step['duration']}")
                p2.markdown(f"**{step['topic']}**\n\nStatus: {step['status']}")
                p3.markdown(f"**Plan:** {step['focus']}")

    with tab_done:
        if not completed_recs:
            st.caption("No completed recommendations yet.")
        else:
            for rec in completed_recs:
                with st.container(border=True):
                    c1, c2 = st.columns([4, 1])
                    c1.markdown(f"~~{rec['title']}~~ — *{rec['subject_name']}*")
                    if c2.button("Reopen", key=f"rec_reopen_{rec['id']}", use_container_width=True):
                        mark_recommendation_completed(rec["id"], user["id"], False)
                        st.rerun()
