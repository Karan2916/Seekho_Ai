"""Student account details and learning evidence."""

from html import escape

import streamlit as st

from services.student_store import RegistrationError, StudentStore
from ui.components import metric_card


def render_profile(store: StudentStore, student: dict, profile: dict) -> None:
    st.markdown('<div class="eyebrow">Your account</div>', unsafe_allow_html=True)
    st.title("My Profile")
    st.markdown(
        '<p class="muted">Manage your account and review the learning preferences '
        'MathMind has observed from your practice.</p>',
        unsafe_allow_html=True,
    )
    initials = "".join(part[0] for part in student["full_name"].split()[:2]).upper() or "M"
    st.markdown(
        f'<div class="profile-identity"><div class="avatar">{escape(initials)}</div>'
        f'<div><h3>{escape(student["full_name"])}</h3>'
        f'<p>@{escape(student["username"])} · {escape(profile["grade"])}</p></div>'
        '<span class="status-pill"><span class="material-symbols-outlined">verified</span> Active student</span></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    account, learning = st.columns([1.2, 0.8], gap="large")
    with account:
        st.markdown('<div class="section-heading">Account information</div>', unsafe_allow_html=True)
        with st.form("student_profile_form"):
            full_name = st.text_input("Full name", value=student["full_name"])
            st.text_input("Username", value=student["username"], disabled=True)
            email = st.text_input("Email", value=student["email"])
            grades = [f"Class {number}" for number in range(9, 13)]
            grade = st.selectbox(
                "Class / Grade",
                grades,
                index=grades.index(profile["grade"]) if profile["grade"] in grades else 1,
            )
            submitted = st.form_submit_button(
                "Save Changes", type="primary", use_container_width=True
            )
        if submitted:
            try:
                updated = store.update_student(student["id"], full_name, email, grade)
            except RegistrationError as exc:
                st.error(str(exc))
            else:
                st.session_state["authenticated_user"] = updated
                st.success("Your account details have been saved.")
                st.rerun()
    with learning:
        st.markdown('<div class="section-heading">Learning preferences</div>', unsafe_allow_html=True)
        st.caption("Inferred gradually from your practice and feedback.")
        preferences = profile["learning_preferences"]
        first_hint = preferences["understands_after_first_hint"]
        if first_hint["sessions"] >= 2:
            success_rate = round(first_hint["successes"] / first_hint["sessions"] * 100)
            st.markdown(
                f'<div class="preference-card"><span class="material-symbols-outlined">lightbulb</span>'
                f'<div><strong>Short Socratic hints</strong><p>Understood after the first hint '
                f'in {success_rate}% of observed sessions.</p></div></div>',
                unsafe_allow_html=True,
            )
        multiple = preferences["needs_multiple_hints"]
        if multiple["total_sessions"] >= 2 and multiple["sessions"] / multiple["total_sessions"] >= 0.5:
            st.markdown(
                '<div class="preference-card"><span class="material-symbols-outlined">splitscreen</span>'
                '<div><strong>Smaller steps</strong><p>Progressive hints have helped in repeated sessions.</p></div></div>',
                unsafe_allow_html=True,
            )
        for key, title, icon in (
            ("worked_examples", "Worked examples", "auto_stories"),
            ("visual_explanations", "Visual explanations", "visibility"),
            ("simpler_language", "Simpler explanations", "translate"),
        ):
            preference = preferences[key]
            if preference["responses"] >= 2 and preference["helpful"] > preference["not_helpful"]:
                st.markdown(
                    f'<div class="preference-card"><span class="material-symbols-outlined">{escape(icon)}</span>'
                    f'<div><strong>{escape(title)}</strong><p>Rated helpful in '
                    f'{preference["helpful"]} practice sessions.</p></div></div>',
                    unsafe_allow_html=True,
                )
        if not any(
            pref["responses"] >= 2 and pref["helpful"] > pref["not_helpful"]
            for key, pref in preferences.items()
            if key in {"worked_examples", "visual_explanations", "simpler_language"}
        ) and first_hint["sessions"] < 2:
            st.info("Your profile is still learning what helps you best.")
    st.write("")
    stats = st.columns(3)
    for column, label, value, note in zip(
        stats,
        ["Practice sessions", "Mistakes identified", "Corrected independently"],
        [
            profile["questions_attempted"],
            profile["mistakes_identified"],
            profile["independent_corrections"],
        ],
        ["Saved to your account", "First-step checks", "Verified on a fresh example"],
    ):
        with column:
            metric_card(label, str(value), note)
