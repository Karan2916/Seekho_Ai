"""Evidence-based, account-specific learning profile."""

from html import escape

import streamlit as st

from ui.components import metric_card


def _preference_copy(value: dict) -> str:
    responses = value["responses"]
    if responses < 2:
        return "Still learning what works best for you."
    helpful = value["helpful"]
    if helpful > value["not_helpful"]:
        return f"Helpful in {helpful} of {responses} sessions."
    if helpful < value["not_helpful"]:
        return f"Not helpful in {value['not_helpful']} of {responses} sessions."
    return f"Mixed feedback across {responses} sessions."


def render_learning(profile: dict) -> None:
    st.markdown('<div class="eyebrow">Personalized to your practice</div>', unsafe_allow_html=True)
    st.title("My Learning")
    st.markdown(
        '<p class="muted">Your learning profile grows with evidence from your actual practice. '
        'It does not assign a fixed learning type.</p>',
        unsafe_allow_html=True,
    )
    columns = st.columns(4)
    for column, label, value, note in zip(
        columns,
        ["Questions attempted", "Mistakes identified", "Corrected independently", "Hints used"],
        [
            profile["questions_attempted"],
            profile["mistakes_identified"],
            profile["independent_corrections"],
            profile["hint_usage"],
        ],
        ["Total practice sessions", "First incorrect steps", "After a fresh transfer check", "Across all sessions"],
    ):
        with column:
            metric_card(label, str(value), note)

    preferences = profile["learning_preferences"]
    st.subheader("What helps you learn")
    first = preferences["understands_after_first_hint"]
    observed = first["sessions"]
    if observed >= 2:
        st.markdown(
            f'<div class="card"><strong>First-hint understanding</strong>'
            f'<div class="card-copy">You independently understood after the first hint in '
            f'{first["successes"]} of {observed} coached sessions.</div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("Keep practising to build a reliable picture of what works for you.")
    multiple = preferences["needs_multiple_hints"]
    if multiple["sessions"] >= 2:
        st.caption(
            f"Multiple hints were needed in {multiple['sessions']} of "
            f"{multiple['total_sessions']} observed sessions."
        )
    st.write("")
    for key, label in (
        ("worked_examples", "Worked examples"),
        ("visual_explanations", "Visual explanations"),
        ("simpler_language", "Simpler explanations"),
    ):
        st.markdown(
            f'<div class="profile-row"><strong>{escape(label)}</strong>'
            f'<span>{escape(_preference_copy(preferences[key]))}</span></div>',
            unsafe_allow_html=True,
        )
    st.subheader("Topics you've practised")
    if profile["topics"]:
        for topic, count in sorted(profile["topics"].items(), key=lambda item: (-item[1], item[0])):
            st.markdown(
                f'<div class="profile-row"><strong>{escape(topic)}</strong>'
                f'<span>{count} practice session(s)</span></div>',
                unsafe_allow_html=True,
            )
    else:
        st.caption("Topics will appear here as you practise.")
    st.subheader("Concepts to practise")
    topics = profile["misconceptions"]
    if topics:
        for topic, count in sorted(topics.items(), key=lambda item: (-item[1], item[0])):
            st.markdown(
                f'<div class="profile-row"><strong>{escape(topic)}</strong>'
                f'<span>Identified in {count} session(s)</span></div>',
                unsafe_allow_html=True,
            )
    else:
        st.caption("No repeated misconceptions identified so far.")
    st.caption(
        "Preferences adapt gradually and are shown only after repeated evidence. "
        "You can rate what helped after each tutoring session."
    )
