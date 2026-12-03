"""MathMind authenticated student learning application."""

import logging
import re
from html import escape

import streamlit as st

from agents.orchestrator import analyze_typed_work, analyze_uploaded_work
from config.settings import settings
from services.azure_ai_service import AzureConfigurationError, AzureServiceError
from services.image_service import ImageValidationError, validate_image
from services.student_store import StudentStore
from ui.analysis import render_analysis
from ui.auth import render_auth
from ui.dashboard import render_dashboard
from ui.history import render_history
from ui.learning import render_learning
from ui.navigation import set_page
from ui.profile import render_profile
from ui.styles import apply_styles
from ui.upload import render_upload_form

logger = logging.getLogger(__name__)
PAGES = ["Dashboard", "Solve a Problem", "My Learning", "Practice History", "My Profile"]
PAGE_ICONS = {
    "Dashboard": "dashboard",
    "Solve a Problem": "edit_note",
    "My Learning": "insights",
    "Practice History": "history",
    "My Profile": "account_circle",
}

st.set_page_config(
    page_title="MathMind · Your personal maths coach",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_styles()


def _logout() -> None:
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def _safe_exception_message(exc: Exception) -> str:
    message = " ".join(str(exc).split())
    api_key = settings.azure_ai_api_key
    if api_key:
        message = message.replace(api_key, "[REDACTED]")
    message = re.sub(r"(?i)(authorization\s*[:=]\s*bearer\s+)\S+", r"\1[REDACTED]", message)
    message = re.sub(r"(?i)(api[-_ ]?key\s*[:=]\s*)\S+", r"\1[REDACTED]", message)
    return message[:500] or "No error message was provided."


def _analyze(store: StudentStore, user_id: int, request: dict) -> None:
    question, steps, image_bytes = request["question"], request["steps"], request["image_bytes"]
    if image_bytes:
        try:
            image_format, _ = validate_image(image_bytes, request["filename"])
        except ImageValidationError as exc:
            st.error(str(exc))
            return
        mime_type = "image/png" if image_format == "PNG" else "image/jpeg"
        try:
            with st.spinner("Reading your working and checking each step…"):
                result = analyze_uploaded_work(image_bytes, request["filename"])
        except (AzureConfigurationError, AzureServiceError, RuntimeError) as exc:
            st.error(str(exc))
            return
        except Exception:
            logger.error("Math analysis failed before a result could be saved.")
            st.error("Analysis couldn't be completed. Please review the image and try again.")
            return
    elif question and steps:
        result = analyze_typed_work(question, steps)
        mime_type = ""
    else:
        st.error("Upload a JPG or PNG, or enter a question and at least one equation step.")
        return

    try:
        practice_id = store.save_practice(
            user_id,
            result,
            image_bytes=image_bytes,
            image_mime=mime_type,
        )
    except Exception as exc:
        logger.error(
            "Could not save an analyzed practice session "
            "(error_type=%s, error_message=%s)",
            type(exc).__name__,
            _safe_exception_message(exc),
        )
        st.error("Your analysis was completed, but the practice session couldn't be saved.")
        return
    st.session_state["active_practice_id"] = practice_id
    st.session_state["page"] = "Analysis"
    st.rerun()


def main() -> None:
    store = StudentStore()
    student = st.session_state.get("authenticated_user")
    if student:
        student = store.get_student(student.get("id"))
        if not student:
            _logout()
            st.rerun()
        st.session_state["authenticated_user"] = student
    if not student:
        render_auth(store)
        return

    user_id = student["id"]
    profile = store.get_profile(user_id)
    if profile is None:
        _logout()
        st.rerun()
    if "page" not in st.session_state or st.session_state["page"] not in PAGES + ["Analysis"]:
        st.session_state["page"] = "Dashboard"
    with st.sidebar:
        st.markdown(
            '<div class="brand-lockup"><span class="mathmind-mark">M</span>'
            '<span class="brand">MathMind</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="sidebar-subtitle">Your personal maths coach</div>'
            f'<div class="sidebar-grade">{escape(profile["grade"])}</div>',
            unsafe_allow_html=True,
        )
        st.divider()
        st.markdown('<div class="sidebar-label">YOUR LEARNING</div>', unsafe_allow_html=True)
        page = st.session_state["page"]
        active_page = "Solve a Problem" if page == "Analysis" else page
        for nav_page in PAGES:
            st.button(
                nav_page,
                key=f"nav_{nav_page.lower().replace(' ', '_')}",
                icon=f":material/{PAGE_ICONS[nav_page]}:",
                type="primary" if active_page == nav_page else "tertiary",
                use_container_width=True,
                on_click=set_page,
                args=(nav_page,),
            )
        st.button(
            "Settings",
            key="nav_settings",
            icon=":material/settings:",
            type="primary" if page == "My Profile" else "tertiary",
            use_container_width=True,
            on_click=set_page,
            args=("My Profile",),
        )
        st.divider()
        initials = "".join(
            part[0] for part in student["full_name"].split()[:2]
        ).upper() or "M"
        st.markdown(
            f'<div class="sidebar-user"><span class="sidebar-avatar">{escape(initials)}</span>'
            f'<span><strong>{escape(student["full_name"])}</strong>'
            f'<small>{escape(profile["grade"])}</small></span></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Logout",
            icon=":material/logout:",
            key="sign_out",
            use_container_width=True,
            on_click=_logout,
        )

    page = st.session_state["page"]
    recent_sessions = store.list_practices(user_id, limit=8)
    if page == "Dashboard":
        render_dashboard(student, profile, recent_sessions)
    elif page == "Solve a Problem":
        request = render_upload_form()
        if request is not None:
            _analyze(store, user_id, request)
    elif page == "Analysis":
        practice_id = st.session_state.get("active_practice_id")
        if practice_id:
            language = st.session_state.get("language", "en")
            render_analysis(store, user_id, practice_id, profile, language)
        else:
            st.info("Choose a practice session from your history or start a new problem.")
            st.button("Solve a Problem", type="primary", on_click=set_page, args=("Solve a Problem",))
    elif page == "My Learning":
        render_learning(profile)
    elif page == "Practice History":
        render_history(store, user_id, store.list_practices(user_id))
    elif page == "My Profile":
        render_profile(store, student, profile)


main()
