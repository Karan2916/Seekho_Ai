"""Shared authenticated sidebar navigation callbacks."""

import streamlit as st


def set_page(page: str) -> None:
    st.session_state["page"] = page
