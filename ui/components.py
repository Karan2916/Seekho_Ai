"""Reusable presentational components."""

from html import escape

import streamlit as st


def feature_card(icon: str, title: str, description: str) -> None:
    st.markdown(
        f'<div class="card"><div class="feature-icon">'
        f'<span class="material-symbols-outlined">{escape(icon)}</span></div>'
        f'<div class="card-title">{escape(title)}</div>'
        f'<div class="card-copy">{escape(description)}</div></div>',
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, note: str = "", icon: str = "") -> None:
    symbol = (
        f'<span class="metric-icon material-symbols-outlined">{escape(icon)}</span>'
        if icon
        else ""
    )
    st.markdown(
        f'<div class="metric-card"><div class="metric-heading">{symbol}'
        f'<span>{escape(label)}</span></div><div class="metric">{escape(str(value))}</div>'
        f'<div class="card-copy">{escape(note)}</div></div>',
        unsafe_allow_html=True,
    )


def render_replay(items: list[tuple[str, str]]) -> None:
    if not items:
        st.info("Your learning journey will appear here after your first analysis.")
        return
    entries = "".join(
        f'<div class="timeline-item"><strong>{escape(str(title))}</strong>'
        f'<br>{escape(str(detail))}</div>'
        for title, detail in items
    )
    st.markdown(f'<div class="timeline">{entries}</div>', unsafe_allow_html=True)
