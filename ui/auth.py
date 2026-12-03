"""Student account entry screens following the Stitch split-screen design."""

from html import escape

import streamlit as st

from services.student_store import RegistrationError, StudentStore


def _brand_panel(create_account: bool = False) -> None:
    if create_account:
        headline = "Your personal maths tutor, built around how you think."
        copy = (
            "Create your student profile to save handwritten practice, track topic progress, "
            "and build lasting problem-solving confidence."
        )
        features = [
            ("document_scanner", "Handwritten step detection", "Find the first line where work changes."),
            ("forum", "Socratic hints, never spoilers", "One focused question at a time."),
            ("trending_up", "Adaptive learning profile", "Learn which explanations help over time."),
        ]
    else:
        headline = "Learn mathematics by understanding your mistakes."
        copy = (
            "Upload handwritten work. MathMind finds the first step to revisit and guides you "
            "with calm, Socratic questions."
        )
        features = [
            ("psychology", "Socratic AI tutor", "Built to guide—not give away the answer."),
            ("calculate", "Step-by-step checking", "Your working stays at the center."),
        ]
    feature_markup = "".join(
        f'<div class="auth-feature"><span class="material-symbols-outlined">{escape(icon)}</span>'
        f'<div><strong>{escape(title)}</strong><p>{escape(description)}</p></div></div>'
        for icon, title, description in features
    )
    st.markdown(
        '<div class="auth-brand-panel">'
        '<div class="auth-brand-lockup"><span class="mathmind-mark">M</span>'
        '<span>MathMind</span><span class="grade-pill">Personalized learning</span></div>'
        f'<div class="auth-copy"><div class="eyebrow">Learn at your pace</div>'
        f'<h1>{escape(headline)}</h1><p>{escape(copy)}</p></div>'
        f'<div class="math-illustration"><div class="illustration-label">'
        '<span class="material-symbols-outlined">edit_note</span> YOUR WORK, UNDERSTOOD</div>'
        '<div class="equation-line">2(x + 3) = 14</div>'
        '<div class="equation-line equation-error">2x + 3 = 14 <span>check this step</span></div>'
        '<div class="equation-line">2x + 6 = 14</div>'
        '<div class="illustration-hint"><span class="material-symbols-outlined">lightbulb</span>'
        'What happens to each term inside the brackets?</div></div>'
        f'<div class="auth-features">{feature_markup}</div>'
        '<div class="auth-tagline">“Don’t just find the answer. Understand your mistake.”</div></div>',
        unsafe_allow_html=True,
    )


def render_auth(store: StudentStore) -> None:
    left, right = st.columns([1.05, 0.95], gap="large", vertical_alignment="center")
    with left:
        _brand_panel()
    with right:
        st.markdown(
            '<div class="auth-form-heading"><div class="eyebrow">Welcome to MathMind</div>'
            '<h2>Make every step count.</h2>'
            '<p class="muted">Sign in to continue practising, or create a student account.</p></div>',
            unsafe_allow_html=True,
        )
        sign_in, create_account = st.tabs(["Sign In", "Create Account"])
        with sign_in:
            with st.form("sign_in_form"):
                identifier = st.text_input(
                    "Email or username", autocomplete="username", placeholder="you@example.com"
                )
                password = st.text_input(
                    "Password", type="password", autocomplete="current-password"
                )
                submitted = st.form_submit_button(
                    "Sign In", type="primary", use_container_width=True
                )
            if submitted:
                student = store.authenticate(identifier, password)
                if student:
                    st.session_state["authenticated_user"] = student
                    st.session_state["page"] = "Dashboard"
                    st.rerun()
                st.error("We couldn't sign you in with those details.")
            st.markdown(
                '<div class="auth-footnote">New to MathMind? Create your account to save your progress.</div>',
                unsafe_allow_html=True,
            )
        with create_account:
            with st.form("create_account_form"):
                full_name = st.text_input("Full name", autocomplete="name")
                username = st.text_input("Username", autocomplete="username")
                email = st.text_input("Email", autocomplete="email")
                password = st.text_input(
                    "Password", type="password", autocomplete="new-password"
                )
                confirm = st.text_input(
                    "Confirm password", type="password", autocomplete="new-password"
                )
                grade = st.selectbox(
                    "Class / Grade",
                    [f"Class {number}" for number in range(9, 13)],
                    index=1,
                )
                submitted = st.form_submit_button(
                    "Create Account", type="primary", use_container_width=True
                )
            if submitted:
                try:
                    student = store.register_student(
                        username,
                        email,
                        password,
                        confirm,
                        grade,
                        full_name=full_name,
                    )
                except RegistrationError as exc:
                    st.error(str(exc))
                else:
                    st.session_state["authenticated_user"] = student
                    st.session_state["page"] = "Dashboard"
                    st.rerun()
