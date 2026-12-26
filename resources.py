"""Curated Learning Resources & Study Notes Module."""

from typing import Any, Dict

import streamlit as st

from database.db import get_all_resources, get_all_subjects, get_topics_by_subject
from utils.helpers import difficulty_badge


def render_resources(user: Dict[str, Any]) -> None:
    """Render structured study notes, practice guides, and verified external links."""
    st.markdown("## Learning Resource Library")
    st.caption(
        "Topic explanations, concise study notes, practice exercises, and verified external educational resources."
    )

    subjects = get_all_subjects()
    preset_topic_id = st.session_state.pop("resource_preset_topic_id", None)

    subj_options = [{"id": None, "name": "All Subjects"}] + subjects
    default_subj_idx = 0
    if preset_topic_id:
        for idx, s in enumerate(subj_options):
            if s["id"] is not None:
                t_ids = [t["id"] for t in get_topics_by_subject(s["id"])]
                if preset_topic_id in t_ids:
                    default_subj_idx = idx
                    break

    f1, f2, f3, f4 = st.columns(4)
    with f1:
        selected_subj = st.selectbox(
            "Subject",
            subj_options,
            index=default_subj_idx,
            format_func=lambda s: s["name"],
        )

    topic_options = [{"id": None, "name": "All Topics"}]
    if selected_subj["id"] is not None:
        topic_options += get_topics_by_subject(selected_subj["id"])
    default_topic_idx = 0
    if preset_topic_id:
        for idx, t in enumerate(topic_options):
            if t["id"] == preset_topic_id:
                default_topic_idx = idx
                break

    with f2:
        selected_topic = st.selectbox(
            "Topic",
            topic_options,
            index=default_topic_idx,
            format_func=lambda t: t["name"],
        )
    with f3:
        selected_diff = st.selectbox(
            "Difficulty",
            ["all", "beginner", "intermediate", "advanced"],
            format_func=lambda d: "All Levels" if d == "all" else difficulty_badge(d),
        )
    with f4:
        selected_type = st.selectbox(
            "Resource Type",
            ["all", "notes", "video", "article", "practice"],
            format_func=lambda r: "All Types" if r == "all" else r.title(),
        )

    resources = get_all_resources(
        subject_id=selected_subj["id"],
        topic_id=selected_topic["id"],
        difficulty=selected_diff,
        resource_type=selected_type,
    )

    if not resources:
        st.warning("No learning resources match the selected filters.")
        return

    st.write(f"Showing **{len(resources)}** verified learning resources:")
    for res in resources:
        with st.container(border=True):
            c_main, c_act = st.columns([3.5, 1])
            with c_main:
                st.markdown(f"### {res['title']}")
                st.caption(
                    f"**Subject:** {res['subject_name']} | **Topic:** {res['topic_name']} | "
                    f"**Type:** `{res['resource_type'].title()}` | "
                    f"**Level:** `{difficulty_badge(res['difficulty'])}` | "
                    f"**Est. Time:** `{res['estimated_minutes']} min` | **Source:** {res['source_name']}"
                )
                st.write(res["summary"])
            with c_act:
                if st.button(
                    "Practice Quiz",
                    key=f"res_quiz_{res['id']}",
                    use_container_width=True,
                    type="primary",
                ):
                    st.session_state["quiz_preset_topic_id"] = res["topic_id"]
                    st.session_state["quiz_preset_difficulty"] = res["difficulty"]
                    st.session_state["selected_nav"] = "Adaptive Quiz"
                    st.rerun()
                if res.get("url"):
                    st.link_button(
                        f"Open {res['source_name']}",
                        res["url"],
                        use_container_width=True,
                    )

            with st.expander("Read Study Notes & Key Concepts"):
                st.markdown(res["content_markdown"])
