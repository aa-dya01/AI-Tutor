"""Local AI Tutor Study Assistant (SQLite + ML + Curriculum Knowledge Base)."""

from typing import Any, Dict, List

import streamlit as st

from database.db import (
    get_all_resources,
    get_all_topics,
    get_learning_progress_for_user,
    get_quiz_attempts_for_user,
    get_recommendations_for_user,
)
from ml_models.performance_prediction import get_predictor
from modules.recommendations import generate_and_save_recommendations
from utils.helpers import difficulty_badge, mastery_status_label


def generate_tutor_response(user: Dict[str, Any], prompt: str) -> str:
    """Generate an accurate, data-grounded response using SQLite state & ML predictions."""
    query = (prompt or "").strip().lower()
    progress = get_learning_progress_for_user(user["id"])
    attempts = get_quiz_attempts_for_user(user["id"])
    recs = get_recommendations_for_user(user["id"]) or generate_and_save_recommendations(user["id"])
    pred = get_predictor().predict_for_student(user["id"])
    topics = get_all_topics()
    resources = get_all_resources()

    # 1. Check if the user asked about a specific curriculum topic
    matched_topic = None
    for t in topics:
        t_words = [w for w in t["name"].lower().replace("&", " ").split() if len(w) > 3]
        if t["name"].lower() in query or any(w in query for w in t_words):
            matched_topic = t
            break

    if matched_topic:
        t_prog = next((p for p in progress if p["topic_id"] == matched_topic["id"]), None)
        t_res = [r for r in resources if r["topic_id"] == matched_topic["id"]]
        notes_md = t_res[0]["content_markdown"] if t_res else matched_topic["description"]
        mastery_str = (
            f"{t_prog['mastery_probability']:.1%} ({mastery_status_label(t_prog['mastery_probability'])})"
            if t_prog
            else "25.0%"
        )
        diff_str = difficulty_badge(t_prog["current_difficulty"]) if t_prog else "Beginner"
        prereq_line = (
            f"- **Prerequisite:** `{matched_topic['prerequisite_name']}`\n"
            if matched_topic.get("prerequisite_name")
            else ""
        )
        return (
            f"### Topic Guide: {matched_topic['name']} ({matched_topic['subject_name']})\n"
            f"- **Overview:** {matched_topic['description']}\n"
            f"- **Your BKT Mastery:** `{mastery_str}` | **Current Adaptive Level:** `{diff_str}`\n"
            f"{prereq_line}\n"
            f"#### Study Notes & Key Concepts\n{notes_md}\n\n"
            f"Tip: Head to **Adaptive Quiz** and select **{matched_topic['name']}** at `{diff_str}` difficulty to update your BKT mastery!"
        )

    # 2. Check if asking about predictions / scores / ML models
    if any(k in query for k in ("predict", "score", "forecast", "random forest", "logistic", "model")):
        if not pred["has_sufficient_data"]:
            return (
                "You haven't completed a quiz yet, so I don't have observed quiz scores to feed into the "
                "Random Forest and Logistic Regression models.\n\n"
                "Complete **1 Adaptive Quiz** (just 3–5 questions), and I will immediately generate your expected "
                "academic score with a 95% ensemble confidence interval and topic mastery probabilities!"
            )
        return (
            f"### Your ML Performance Forecast\n"
            f"- **Observed Quiz Average:** `{pred['observed_avg_score']:.1f}%` across `{pred['attempts_count']}` quiz(zes)\n"
            f"- **Random Forest Expected Score:** `{pred['predicted_score']:.1f}%` "
            f"(95% prediction interval: `{pred['ci_low']:.1f}% – {pred['ci_high']:.1f}%`, confidence `{pred['confidence_pct']:.0f}%`)\n"
            f"- **Logistic Regression Mastery Probability:** `{pred['lr_mastery_probability']:.1%}`\n"
            f"- **Mean BKT Mastery Across Attempted Topics:** `{pred['mean_bkt_mastery']:.1%}`\n\n"
            "Open **Analytics & ML Insights** to inspect feature importances and per-topic readiness."
        )

    # 3. Check if asking about weak topics / gaps / what to study next
    if any(k in query for k in ("next", "weak", "gap", "recommend", "study", "plan", "help", "improve")):
        attempted = [p for p in progress if p["attempts_count"] > 0]
        weakest_line = ""
        if attempted:
            weakest = min(attempted, key=lambda p: (p["mastery_probability"], p["avg_score"]))
            weakest_line = (
                f"Your lowest-mastery attempted topic right now is **{weakest['topic_name']}** "
                f"(`{weakest['mastery_probability']:.1%}` BKT mastery, `{weakest['avg_score']:.0f}%` avg score).\n\n"
            )
        top_recs = recs[:3]
        rec_lines = "\n".join(
            f"{i+1}. **{r['title']}** (*{difficulty_badge(r['recommended_difficulty'])}*) — {r['action_plan']}"
            for i, r in enumerate(top_recs)
        )
        return (
            f"### Personalized Study Guidance\n"
            f"{weakest_line}"
            f"**Top Recommended Next Steps:**\n{rec_lines}"
        )

    # 4. General helpful fallback summarizing student state & available commands
    topics_list = ", ".join(t["name"] for t in topics[:6])
    return (
        f"Hello **{user['full_name']}**! I am your offline **AI Tutor Study Assistant**, connected directly to your SQLite learning profile and BKT/ML models.\n\n"
        f"- **Quizzes Completed:** `{len(attempts)}`\n"
        f"- **Top Recommendation:** {recs[0]['title'] if recs else 'Start an Adaptive Quiz'}\n\n"
        f"Ask me things like:\n"
        f"- *\"What should I study next?\"*\n"
        f"- *\"Summarize my predicted score\"*\n"
        f"- *\"Explain Algebra\"* or *\"Help me with Dynamic Programming\"*\n\n"
        f"Covered topics include: {topics_list}, and more."
    )


def render_tutor_chat(user: Dict[str, Any]) -> None:
    """Render the interactive Local AI Tutor Assistant chat interface."""
    st.markdown("## AI Tutor Study Assistant")
    st.caption(
        "100% local, zero-API-key intelligent assistant grounded in your live SQLite progress, "
        "Bayesian Knowledge Tracing, ML predictions, and verified study notes."
    )

    if "tutor_messages" not in st.session_state:
        st.session_state["tutor_messages"] = [
            {
                "role": "assistant",
                "content": (
                    f"Hi **{user['full_name']}**! Ask me what to study next, ask for explanations on any topic "
                    "(e.g. *Algebra*, *Recursion*, *Trees & Graphs*, *Supervised Learning*), or ask about your ML score predictions."
                ),
            }
        ]

    # Quick-prompt buttons
    q1, q2, q3, q4 = st.columns(4)
    quick_prompt = None
    if q1.button("What should I study next?", use_container_width=True):
        quick_prompt = "What should I study next?"
    if q2.button("Explain my ML forecast", use_container_width=True):
        quick_prompt = "Summarize my predicted score"
    if q3.button("Review Algebra notes", use_container_width=True):
        quick_prompt = "Explain Algebra"
    if q4.button("Review Dynamic Programming", use_container_width=True):
        quick_prompt = "Help me with Dynamic Programming"

    for msg in st.session_state["tutor_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask AI Tutor about a topic, your weak areas, or your predictions...")
    active_query = quick_prompt or user_input
    if active_query:
        st.session_state["tutor_messages"].append({"role": "user", "content": active_query})
        reply = generate_tutor_response(user, active_query)
        st.session_state["tutor_messages"].append({"role": "assistant", "content": reply})
        st.rerun()
