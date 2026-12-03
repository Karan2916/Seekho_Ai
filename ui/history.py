"""Private practice history for the authenticated student."""

from datetime import datetime
from html import escape

import streamlit as st

from services.student_store import StudentStore
from ui.components import render_replay
from ui.navigation import set_page


def _continue_topic(topic: str) -> None:
    st.session_state["problem_input_method"] = "Type question and steps"
    st.session_state["question_input"] = f"Practice topic: {topic}"
    st.session_state["steps_input"] = ""
    set_page("Solve a Problem")


def _review_session(practice_id: str) -> None:
    st.session_state["active_practice_id"] = practice_id
    st.session_state["page"] = "Analysis"


def _when(value: str) -> str:
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%b %d, %Y · %I:%M %p")
    except (TypeError, ValueError):
        return value


def render_history(store: StudentStore, user_id: int, records: list[dict]) -> None:
    st.markdown('<div class="eyebrow">Your work · Private to your account</div>', unsafe_allow_html=True)
    st.title("Practice History")
    st.markdown('<p class="muted">Review past attempts, coaching, and progress.</p>', unsafe_allow_html=True)
    if not records:
        st.info("Your practice sessions will appear here after you solve a problem.")
        return
    topics = sorted({record["topic"] or "Math practice" for record in records})
    search_column, topic_column = st.columns([1.3, 0.7])
    with search_column:
        search = st.text_input(
            "Search questions or topics",
            placeholder="Search your practice history",
            key="history_search",
        ).strip().casefold()
    with topic_column:
        selected_topic = st.selectbox("Topic", ["All topics", *topics], key="history_topic")
    visible_records = [
        record
        for record in records
        if (selected_topic == "All topics" or (record["topic"] or "Math practice") == selected_topic)
        and (
            not search
            or search in record["question"].casefold()
            or search in (record["topic"] or "Math practice").casefold()
        )
    ]
    st.caption(f"Showing {len(visible_records)} of {len(records)} practice sessions")
    if not visible_records:
        st.info("No practice sessions match those filters.")
        return
    for record in visible_records:
        topic = record["topic"] or "Math practice"
        with st.expander(f"{escape(topic)} · {_when(record['created_at'])}"):
            st.markdown(f"**Question**  \n{escape(record['question'])}")
            if record["image_bytes"]:
                st.image(record["image_bytes"], caption="Your uploaded handwritten attempt", width=500)
            st.markdown("**Reconstructed work**")
            for index, step in enumerate(record["steps"], start=1):
                st.write(f"{index}. {step}")
            validation = record["analysis"].get("validation", {})
            if validation.get("first_error_step"):
                st.warning(
                    f"First mistake · Step {validation['first_error_step']}: "
                    f"{validation.get('explanation', '')}"
                )
            else:
                st.success(validation.get("explanation", "No first incorrect step was confirmed."))
            events = store.get_tutor_events(user_id, record["id"])
            if events:
                st.markdown("**Hints and responses**")
                render_replay([(role.title(), content) for role, content in events])
            st.caption(
                f"{record['hints_used']} hint(s) · "
                f"{record['understanding'].replace('_', ' ').title()}"
            )
            st.button(
                "Continue this topic",
                key=f"continue_{record['id']}",
                on_click=_continue_topic,
                args=(topic,),
            )
            st.button(
                "Review this analysis",
                key=f"review_{record['id']}",
                on_click=_review_session,
                args=(record["id"],),
            )
