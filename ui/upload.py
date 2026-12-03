"""Question and handwriting upload form."""

import streamlit as st


def render_upload_form() -> dict | None:
    st.markdown('<div class="eyebrow">Solve a problem</div>', unsafe_allow_html=True)
    st.title("Let’s look at your working")
    st.markdown(
        '<p class="muted">Upload a clear photo of your question and handwritten steps, '
        'or enter your work below.</p>',
        unsafe_allow_html=True,
    )
    input_method = st.radio(
        "How would you like to share your work?",
        ["Upload a handwritten photo", "Type question and steps"],
        horizontal=True,
        key="problem_input_method",
    )
    input_column, guidance_column = st.columns([1.2, 0.8], gap="large")
    with input_column:
        st.markdown(
            '<div class="section-heading">Your question</div>',
            unsafe_allow_html=True,
        )
        with st.form("analysis_form", clear_on_submit=False):
            uploaded = None
            question = ""
            steps = ""
            if input_method == "Upload a handwritten photo":
                uploaded = st.file_uploader(
                    "Question + handwritten working",
                    type=["jpg", "jpeg", "png"],
                    help="JPG or PNG · up to 8 MB",
                    key="math_upload",
                )
                if uploaded:
                    st.image(
                        uploaded,
                        caption="Your attempt · stored privately with this practice session",
                        width=450,
                    )
            else:
                question = st.text_input(
                    "Math question",
                    placeholder="For example: Solve 2(x + 3) = 14",
                    key="question_input",
                )
                steps = st.text_area(
                    "One expression or equation per line",
                    placeholder="2(x + 3) = 14\n2x + 6 = 14\n2x = 8\nx = 4",
                    height=160,
                    key="steps_input",
                )
            submitted = st.form_submit_button(
                "Analyze My Working",
                type="primary",
                icon=":material/auto_awesome:",
                use_container_width=True,
            )
    with guidance_column:
        st.markdown(
            '<div class="guidance-card"><div class="guidance-icon">'
            '<span class="material-symbols-outlined">tips_and_updates</span></div>'
            '<div class="card-title">A clear photo helps</div>'
            '<div class="card-copy">Keep the full question and every handwritten step in frame. '
            'Use good light and avoid shadows or glare.</div>'
            '<div class="guidance-divider"></div>'
            '<div class="guidance-step"><span>1</span><div><strong>We read your work</strong>'
            '<small>Handwriting is reconstructed for you to review.</small></div></div>'
            '<div class="guidance-step"><span>2</span><div><strong>We check each step</strong>'
            '<small>MathMind finds the first line to revisit.</small></div></div>'
            '<div class="guidance-step"><span>3</span><div><strong>You work it out</strong>'
            '<small>Your tutor offers hints, not the final answer.</small></div></div></div>',
            unsafe_allow_html=True,
        )
    if not submitted:
        return None
    return {
        "question": question.strip(),
        "steps": [line.strip() for line in steps.splitlines() if line.strip()],
        "image_bytes": uploaded.getvalue() if uploaded else None,
        "filename": uploaded.name if uploaded else "typed-work",
    }
