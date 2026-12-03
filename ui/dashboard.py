"""Personalized student dashboard backed by persisted account data."""

from datetime import datetime
from html import escape

import streamlit as st

from ui.components import metric_card
from ui.navigation import set_page


def _understanding_summary(profile: dict) -> tuple[int, int]:
    progress = profile["understanding_progress"]
    assessed = sum(count for status, count in progress.items() if status != "NOT_ASSESSED")
    understood = progress.get("UNDERSTANDS", 0)
    return understood, assessed


def render_dashboard(
    student: dict, profile: dict, recent_sessions: list[dict]
) -> None:
    name = escape(student["full_name"] or student["username"])
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    st.markdown(
        '<div class="eyebrow">YOUR PERSONAL MATHS COACH</div>'
        f'<h1 class="dashboard-title">{greeting}, {name}</h1>'
        f'<p class="muted dashboard-intro">Ready to keep building your confidence in {escape(profile["grade"])} maths?</p>',
        unsafe_allow_html=True,
    )

    start, continue_card = st.columns([1.1, 1], gap="large")
    with start:
        st.markdown(
            '<div class="action-card action-card-primary">'
            '<div class="action-icon"><span class="material-symbols-outlined">edit_note</span></div>'
            '<div class="card-title">Solve a problem</div>'
            '<div class="card-copy">Upload your handwritten work or type in a question. '
            'We’ll work through it one step at a time.</div></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Upload Maths Problem",
            key="dashboard_solve",
            type="primary",
            icon=":material/add:",
            use_container_width=True,
            on_click=set_page,
            args=("Solve a Problem",),
        )
    with continue_card:
        latest_unresolved = next(
            (
                row
                for row in recent_sessions
                if row["first_error_step"]
                and row["understanding"] != "UNDERSTANDS"
            ),
            None,
        )
        if latest_unresolved:
            question = escape(latest_unresolved["question"])
            st.markdown(
                '<div class="action-card">'
                '<div class="action-icon action-icon-violet"><span class="material-symbols-outlined">forum</span></div>'
                '<div class="card-title">Continue learning</div>'
                f'<div class="card-copy">Pick up where you left off: {question}</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(
                "Continue your last session",
                key="continue_learning",
                icon=":material/arrow_forward:",
                use_container_width=True,
            ):
                st.session_state["active_practice_id"] = latest_unresolved["id"]
                st.session_state["page"] = "Analysis"
                st.rerun()
        else:
            st.markdown(
                '<div class="action-card">'
                '<div class="action-icon action-icon-violet"><span class="material-symbols-outlined">auto_stories</span></div>'
                '<div class="card-title">Continue learning</div>'
                '<div class="card-copy">Your recent practice and next steps will show up here.</div></div>',
                unsafe_allow_html=True,
            )
            st.button(
                "Start a practice session",
                key="continue_empty",
                icon=":material/arrow_forward:",
                use_container_width=True,
                on_click=set_page,
                args=("Solve a Problem",),
            )

    st.markdown('<div class="section-heading dashboard-section">Your progress</div>', unsafe_allow_html=True)
    metrics = st.columns(4, gap="medium")
    metric_data = (
        ("Questions attempted", profile["questions_attempted"], "Practice sessions saved", "calculate"),
        ("Mistakes identified", profile["mistakes_identified"], "First-step checks", "fact_check"),
        ("Corrected independently", profile["independent_corrections"], "On a fresh example", "task_alt"),
        ("Hints explored", profile["hint_usage"], "Across your practice", "lightbulb"),
    )
    for column, (label, value, note, icon) in zip(metrics, metric_data):
        with column:
            metric_card(label, str(value), note, icon)

    progress_column, topics_column = st.columns([1.15, 0.85], gap="large")
    with progress_column:
        st.markdown(
            '<div class="section-heading dashboard-section">Learning progress</div>',
            unsafe_allow_html=True,
        )
        understood, assessed = _understanding_summary(profile)
        if assessed:
            percentage = round(understood / assessed * 100)
            st.markdown(
                '<div class="progress-card"><div class="progress-card-heading">'
                '<span class="material-symbols-outlined">trending_up</span>'
                '<strong>Independent understanding</strong></div>'
                f'<div class="progress-stat">{understood}<span> / {assessed} sessions</span></div>'
                '<div class="progress-track"><div class="progress-fill" '
                f'style="width:{percentage}%"></div></div>'
                f'<div class="progress-caption">{percentage}% independently understood</div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="progress-card"><div class="progress-card-heading">'
                '<span class="material-symbols-outlined">trending_up</span>'
                '<strong>Independent understanding</strong></div>'
                '<div class="card-copy">Progress appears after you work through your first coached problem.</div></div>',
                unsafe_allow_html=True,
            )

    with topics_column:
        st.markdown(
            '<div class="section-heading dashboard-section">Topics to improve</div>',
            unsafe_allow_html=True,
        )
        topic_progress = profile.get("topic_progress", {})
        needs_practice = sorted(
            (
                (topic, data)
                for topic, data in topic_progress.items()
                if data["checked_steps"] and data["step_accuracy"] < 100
            ),
            key=lambda item: (item[1]["step_accuracy"], -item[1]["sessions"], item[0]),
        )
        if needs_practice:
            for topic, data in needs_practice[:3]:
                st.markdown(
                    f'<div class="topic-item"><span>{escape(topic)}</span>'
                    f'<strong>{data["step_accuracy"]}% checked correctly</strong></div>',
                    unsafe_allow_html=True,
                )
        elif profile["misconceptions"]:
            for topic, count in sorted(
                profile["misconceptions"].items(),
                key=lambda item: (-item[1], item[0]),
            )[:3]:
                st.markdown(
                    f'<div class="topic-item"><span>{escape(topic)}</span>'
                    f'<strong>{count} review{"s" if count != 1 else ""}</strong></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div class="empty-note">No recurring challenges yet. Keep practising and '
                'your topic insights will grow from your work.</div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-heading dashboard-section">Recent practice sessions</div>', unsafe_allow_html=True)
    if not recent_sessions:
        st.markdown(
            '<div class="empty-note">Your recent sessions will appear here after you solve a problem.</div>',
            unsafe_allow_html=True,
        )
    else:
        for record in recent_sessions[:3]:
            label = escape(record["topic"] or "Math practice")
            question = escape(record["question"])
            status = escape(record["understanding"].replace("_", " ").title())
            st.markdown(
                f'<div class="history-row"><div class="history-primary"><strong>{label}</strong>'
                f'<span>{question}</span></div><span class="badge">{status}</span></div>',
                unsafe_allow_html=True,
            )
    st.button(
        "View Practice History",
        key="dashboard_history",
        icon=":material/arrow_forward:",
        on_click=set_page,
        args=("Practice History",),
    )

    st.markdown('<div class="section-heading dashboard-section">Your learning profile</div>', unsafe_allow_html=True)
    first_hint = profile["learning_preferences"]["understands_after_first_hint"]
    if first_hint["sessions"] >= 2:
        success_rate = round(first_hint["successes"] / first_hint["sessions"] * 100)
        profile_text = (
            f"You independently understood after the first hint in {success_rate}% of "
            f"{first_hint['sessions']} observed coached sessions."
        )
        profile_icon = "lightbulb"
    else:
        profile_text = "MathMind is gathering evidence from your practice to learn what explanations work best for you."
        profile_icon = "psychology"
    st.markdown(
        '<div class="profile-summary"><span class="profile-summary-icon material-symbols-outlined">'
        f'{profile_icon}</span><div><strong>Personalized as you practise</strong>'
        f'<p>{escape(profile_text)}</p></div></div>',
        unsafe_allow_html=True,
    )
    st.button(
        "Explore your learning profile",
        key="dashboard_profile",
        icon=":material/arrow_forward:",
        on_click=set_page,
        args=("My Learning",),
    )
