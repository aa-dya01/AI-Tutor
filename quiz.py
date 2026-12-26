"""Interactive Adaptive Quiz Module for AI Tutor."""

import time
from typing import Any, Dict, List

import plotly.graph_objects as go
import streamlit as st

import config
from database.db import (
    get_all_subjects,
    get_questions_by_topic,
    get_topic_progress,
    get_topics_by_subject,
)
from ml_models.adaptive_engine import (
    process_quiz_submission,
    select_next_adaptive_question,
    step_difficulty,
)
from ml_models.knowledge_tracing import BayesianKnowledgeTracer, BKTParams
from utils.helpers import difficulty_badge, mastery_status_label


def _start_quiz_session(
    user_id: int,
    topic: Dict[str, Any],
    mode: str,
    start_difficulty: str,
    num_questions: int,
) -> None:
    """Initialize active quiz state in st.session_state."""
    progress = get_topic_progress(user_id, topic["id"])
    prior_mastery = float(progress["mastery_probability"]) if progress else float(topic["bkt_p_init"])

    first_q, actual_diff = select_next_adaptive_question(
        topic_id=topic["id"],
        current_difficulty=start_difficulty,
        asked_question_ids=[],
        recent_correct_streak=0,
        recent_wrong_streak=0,
    )
    if not first_q:
        st.error("No questions found for this topic.")
        return

    st.session_state["active_quiz"] = {
        "user_id": user_id,
        "topic_id": topic["id"],
        "topic": topic,
        "mode": mode,  # "adaptive" or specific difficulty
        "current_difficulty": actual_diff,
        "num_questions": num_questions,
        "current_question": first_q,
        "asked_ids": [first_q["id"]],
        "answers": [],
        "correct_streak": 0,
        "wrong_streak": 0,
        "live_mastery": prior_mastery,
        "quiz_start_time": time.time(),
        "question_start_time": time.time(),
    }
    st.session_state.pop("last_quiz_result", None)


def render_quiz_module(user: Dict[str, Any]) -> None:
    """Render the Adaptive Quiz setup, interactive quiz runner, and detailed review."""
    st.markdown("## Adaptive Quiz Studio")

    # ------------------------------------------------------------------
    # 1. Post-Quiz Result Screen
    # ------------------------------------------------------------------
    if "last_quiz_result" in st.session_state and "active_quiz" not in st.session_state:
        res = st.session_state["last_quiz_result"]
        st.success(
            f"Quiz Completed: **{res['topic_name']}** — Score: **{res['score_pct']:.1f}%** "
            f"({res['correct_answers']}/{res['total_questions']} correct)"
        )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Score", f"{res['score_pct']:.1f}%")
        delta_bkt = (res["bkt_mastery_after"] - res["bkt_mastery_before"]) * 100
        m2.metric(
            "BKT Mastery",
            f"{res['bkt_mastery_after']:.1%}",
            delta=f"{delta_bkt:+.1f}%",
        )
        m3.metric(
            "Next Quiz Difficulty",
            difficulty_badge(res["next_difficulty"]),
            delta=(
                f"From {difficulty_badge(res['previous_difficulty'])}"
                if res["next_difficulty"] != res["previous_difficulty"]
                else "Maintained"
            ),
        )
        m4.metric(
            "Topic Status",
            mastery_status_label(res["bkt_mastery_after"]),
        )

        st.info(f"**Adaptive Difficulty Engine:** {res['adaptation_reason']}")

        # BKT Mastery progression chart across questions in this quiz
        steps = ["Start"] + [f"Q{i+1}" for i in range(len(res["detailed_review"]))]
        mastery_vals = [res["bkt_mastery_before"] * 100] + [
            r["bkt_mastery_after"] * 100 for r in res["detailed_review"]
        ]
        fig_bkt = go.Figure()
        fig_bkt.add_trace(
            go.Scatter(
                x=steps,
                y=mastery_vals,
                mode="lines+markers",
                name="BKT Mastery (%)",
                line=dict(width=3),
            )
        )
        fig_bkt.add_hline(y=85, line_dash="dash", line_color="#10b981", annotation_text="Mastery (85%)")
        fig_bkt.update_layout(
            template="plotly_dark" if st.session_state.get("theme", "dark") == "dark" else "plotly_white",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            title="Real-Time Bayesian Knowledge Tracing Update Across Quiz Questions",
            height=260,
            yaxis_range=[0, 102],
            yaxis_title="Mastery Probability (%)",
            margin=dict(l=10, r=10, t=40, b=10),
        )
        st.plotly_chart(fig_bkt, use_container_width=True)

        st.markdown("### Answer Review & Explanations")
        for idx, item in enumerate(res["detailed_review"], start=1):
            status_tag = "Correct" if item["is_correct"] else "Incorrect"
            with st.container(border=True):
                st.markdown(
                    f"**Q{idx} ({difficulty_badge(item['difficulty'])}) — {status_tag}**  \n"
                    f"{item['question_text']}"
                )
                sel = item["selected_option"]
                corr = item["correct_option"]
                st.write(
                    f"- **Your Answer:** `{sel}) {item['options'][sel]}`  \n"
                    f"- **Correct Answer:** `{corr}) {item['options'][corr]}`  \n"
                    f"- **BKT Update:** `{item['bkt_mastery_before']:.1%} -> {item['bkt_mastery_after']:.1%}`"
                )
                st.caption(f"**Explanation:** {item['explanation']}")

        c_again, c_dash, c_recs = st.columns(3)
        if c_again.button("Take Another Quiz", type="primary", use_container_width=True):
            st.session_state.pop("last_quiz_result", None)
            st.rerun()
        if c_dash.button("Back to Dashboard", use_container_width=True):
            st.session_state.pop("last_quiz_result", None)
            st.session_state["selected_nav"] = "Dashboard"
            st.rerun()
        if c_recs.button("View Learning Paths & Recommendations", use_container_width=True):
            st.session_state.pop("last_quiz_result", None)
            st.session_state["selected_nav"] = "Learning Paths"
            st.rerun()
        return

    # ------------------------------------------------------------------
    # 2. Active Quiz Runner
    # ------------------------------------------------------------------
    if "active_quiz" in st.session_state:
        quiz = st.session_state["active_quiz"]
        q = quiz["current_question"]
        q_idx = len(quiz["answers"]) + 1
        total_q = quiz["num_questions"]

        st.progress((q_idx - 1) / total_q, text=f"Question {q_idx} of {total_q}")

        h1, h2, h3 = st.columns(3)
        h1.markdown(f"**Topic:** {quiz['topic']['name']}")
        h2.markdown(f"**Current Question Difficulty:** `{difficulty_badge(q['difficulty'])}`")
        h3.markdown(f"**Live BKT Mastery:** `{quiz['live_mastery']:.1%}`")

        with st.container(border=True):
            st.markdown(f"### Q{q_idx}. {q['question_text']}")
            options = {
                "A": q["option_a"],
                "B": q["option_b"],
                "C": q["option_c"],
                "D": q["option_d"],
            }
            selected = st.radio(
                "Select your answer:",
                options=list(options.keys()),
                format_func=lambda k: f"{k}) {options[k]}",
                key=f"quiz_radio_{q_idx}_{q['id']}",
            )

        b_submit, b_cancel = st.columns([2, 1])
        submit_label = "Submit Quiz" if q_idx == total_q else "Next Question"

        if b_submit.button(submit_label, type="primary", use_container_width=True):
            resp_time = max(1.0, time.time() - quiz["question_start_time"])
            is_correct = selected == q["correct_option"]

            # Live BKT update for mid-quiz adaptive tracking
            topic = quiz["topic"]
            bkt = BayesianKnowledgeTracer(
                BKTParams(
                    p_init=float(topic["bkt_p_init"]),
                    p_transit=float(topic["bkt_p_transit"]),
                    p_guess=float(topic["bkt_p_guess"]),
                    p_slip=float(topic["bkt_p_slip"]),
                )
            )
            quiz["live_mastery"] = bkt.update(quiz["live_mastery"], is_correct=is_correct)
            quiz["answers"].append(
                {
                    "question": q,
                    "selected_option": selected,
                    "response_time_sec": resp_time,
                }
            )

            if is_correct:
                quiz["correct_streak"] += 1
                quiz["wrong_streak"] = 0
            else:
                quiz["wrong_streak"] += 1
                quiz["correct_streak"] = 0

            if len(quiz["answers"]) >= total_q:
                total_time = max(1.0, time.time() - quiz["quiz_start_time"])
                result = process_quiz_submission(
                    user_id=user["id"],
                    topic_id=quiz["topic_id"],
                    quiz_mode=quiz["mode"],
                    answers=quiz["answers"],
                    total_time_sec=total_time,
                )
                st.session_state.pop("active_quiz", None)
                st.session_state["last_quiz_result"] = result
                st.rerun()
            else:
                # Select next question (adapting difficulty if in adaptive mode)
                if quiz["mode"] == "adaptive":
                    next_q, next_diff = select_next_adaptive_question(
                        topic_id=quiz["topic_id"],
                        current_difficulty=quiz["current_difficulty"],
                        asked_question_ids=quiz["asked_ids"],
                        recent_correct_streak=quiz["correct_streak"],
                        recent_wrong_streak=quiz["wrong_streak"],
                    )
                    # Reset streak counters after a difficulty shift
                    if next_diff != quiz["current_difficulty"]:
                        quiz["correct_streak"] = 0
                        quiz["wrong_streak"] = 0
                    quiz["current_difficulty"] = next_diff
                else:
                    next_q, _ = select_next_adaptive_question(
                        topic_id=quiz["topic_id"],
                        current_difficulty=quiz["mode"],
                        asked_question_ids=quiz["asked_ids"],
                        recent_correct_streak=0,
                        recent_wrong_streak=0,
                    )

                if not next_q:
                    # End gracefully if topic question pool exhausted
                    total_time = max(1.0, time.time() - quiz["quiz_start_time"])
                    result = process_quiz_submission(
                        user_id=user["id"],
                        topic_id=quiz["topic_id"],
                        quiz_mode=quiz["mode"],
                        answers=quiz["answers"],
                        total_time_sec=total_time,
                    )
                    st.session_state.pop("active_quiz", None)
                    st.session_state["last_quiz_result"] = result
                    st.rerun()
                else:
                    quiz["current_question"] = next_q
                    quiz["asked_ids"].append(next_q["id"])
                    quiz["question_start_time"] = time.time()
                    st.rerun()

        if b_cancel.button("Cancel Quiz", use_container_width=True):
            st.session_state.pop("active_quiz", None)
            st.rerun()
        return

    # ------------------------------------------------------------------
    # 3. Quiz Configuration Screen
    # ------------------------------------------------------------------
    subjects = get_all_subjects()
    preset_topic_id = st.session_state.pop("quiz_preset_topic_id", None)
    preset_diff = st.session_state.pop("quiz_preset_difficulty", None)

    default_subj_idx = 0
    if preset_topic_id:
        for s_idx, subj in enumerate(subjects):
            for t in get_topics_by_subject(subj["id"]):
                if t["id"] == preset_topic_id:
                    default_subj_idx = s_idx
                    break

    col_cfg, col_info = st.columns([1.2, 1.0], gap="large")

    with col_cfg:
        selected_subject = st.selectbox(
            "Select Subject",
            subjects,
            index=default_subj_idx,
            format_func=lambda s: f"{s['name']} ({s['code']})",
        )
        topics = get_topics_by_subject(selected_subject["id"])
        default_topic_idx = 0
        if preset_topic_id:
            for idx, t in enumerate(topics):
                if t["id"] == preset_topic_id:
                    default_topic_idx = idx
                    break

        selected_topic = st.selectbox(
            "Select Topic",
            topics,
            index=default_topic_idx,
            format_func=lambda t: t["name"],
        )

        progress = get_topic_progress(user["id"], selected_topic["id"])
        rec_diff = preset_diff or (progress["current_difficulty"] if progress else "beginner")

        mode_options = ["adaptive", "beginner", "intermediate", "advanced"]
        mode_labels = {
            "adaptive": f"Adaptive Mode (Starts at {difficulty_badge(rec_diff)} & adjusts live)",
            "beginner": "Beginner Only",
            "intermediate": "Intermediate Only",
            "advanced": "Advanced Only",
        }
        selected_mode = st.selectbox(
            "Quiz Difficulty Mode",
            mode_options,
            index=0,
            format_func=lambda m: mode_labels[m],
        )

        available_q = get_questions_by_topic(selected_topic["id"])
        max_q = min(9, len(available_q))
        num_q = st.slider(
            "Number of Questions",
            min_value=3,
            max_value=max(3, max_q),
            value=min(config.DEFAULT_QUIZ_LENGTH, max(3, max_q)),
        )

        if st.button("Start Adaptive Quiz", type="primary", use_container_width=True):
            start_diff = rec_diff if selected_mode == "adaptive" else selected_mode
            _start_quiz_session(
                user_id=user["id"],
                topic=selected_topic,
                mode=selected_mode,
                start_difficulty=start_diff,
                num_questions=num_q,
            )
            st.rerun()

    with col_info:
        with st.container(border=True):
            st.markdown(f"### {selected_topic['name']}")
            st.write(selected_topic["description"])
            if selected_topic.get("prerequisite_name"):
                prereq_prog = get_topic_progress(user["id"], selected_topic["prerequisite_topic_id"])
                prereq_m = prereq_prog["mastery_probability"] if prereq_prog else 0.0
                st.markdown(
                    f"**Prerequisite:** `{selected_topic['prerequisite_name']}` "
                    f"(Mastery: `{prereq_m:.0%}`)"
                )
            if progress:
                st.markdown(
                    f"- **Your BKT Mastery:** `{progress['mastery_probability']:.1%}` "
                    f"({mastery_status_label(progress['mastery_probability'])})\n"
                    f"- **Recommended Adaptive Level:** `{difficulty_badge(progress['current_difficulty'])}`\n"
                    f"- **Past Attempts:** `{progress['attempts_count']}` "
                    f"(Avg Score: `{progress['avg_score']:.1f}%`)"
                )
            st.caption(
                "How Adaptive Mode works: 2 consecutive correct answers step up question difficulty; "
                "struggling triggers foundational questions and updates BKT mastery in real time."
            )
