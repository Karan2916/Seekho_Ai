"""MathMind's Stitch-aligned visual system."""

import streamlit as st


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Material+Symbols+Outlined:FILL@0..1&display=swap');
        :root {
          --primary:#4338CA; --primary-soft:#E3DFFF; --primary-ink:#1E1B4B;
          --violet:#7C3AED; --violet-soft:#EDE9FE; --ink:#172033; --muted:#64748B;
          --paper:#F8F9FC; --surface:#FFFFFF; --surface-low:#F8F9FC;
          --surface-mid:#F1F4F9; --surface-high:#E6EBF3; --line:#E2E8F0;
          --outline:#CBD5E1; --green:#15803D; --green-soft:#DCFCE7;
          --amber:#B45309; --amber-soft:#FEF3C7; --red:#B91C1C; --red-soft:#FEE2E2;
          --shadow:0 2px 8px rgba(23,32,51,.035),0 12px 28px rgba(23,32,51,.035);
        }
        [data-testid="stSidebar"] .st-key-nav_dashboard button,
        [data-testid="stSidebar"] .st-key-nav_solve_a_problem button,
        [data-testid="stSidebar"] .st-key-nav_my_learning button,
        [data-testid="stSidebar"] .st-key-nav_practice_history button,
        [data-testid="stSidebar"] .st-key-nav_my_profile button,
        [data-testid="stSidebar"] .st-key-nav_settings button {
          padding-left:8px!important; padding-right:8px!important;
          font-size:12px!important; white-space:nowrap;
        }
        html, body, [class*="css"], button, input, textarea, select {
          font-family:'Inter',sans-serif;
        }
        .stApp { background:var(--paper); color:var(--ink); }
        [data-testid="stHeader"] { background:rgba(248,249,252,.96); }
        [data-testid="stToolbar"] { right:1rem; }
        [data-testid="stSidebar"] {
          background:var(--surface); border-right:1px solid var(--line);
          width:256px!important; min-width:256px!important; max-width:256px!important;
        }
        [data-testid="stSidebar"] > div:first-child { padding:18px 16px 20px; }
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.45rem; }
        [data-testid="stMain"] .block-container {
          max-width:1216px; padding:32px 36px 64px;
        }
        h1,h2,h3,h4 { font-family:'Inter',sans-serif!important; color:var(--ink); letter-spacing:-.035em; }
        h1 { font-size:28px!important; font-weight:700!important; line-height:1.28!important; }
        h2 { font-size:22px!important; font-weight:600!important; line-height:1.35!important; }
        h3 { font-size:18px!important; font-weight:600!important; line-height:1.45!important; }
        p, label, [data-testid="stMarkdownContainer"] { color:var(--ink); }
        .material-symbols-outlined {
          font-family:'Material Symbols Outlined'; font-weight:normal; font-style:normal;
          font-size:20px; line-height:1; letter-spacing:normal; text-transform:none;
          display:inline-block; white-space:nowrap; direction:ltr; font-feature-settings:'liga';
          -webkit-font-feature-settings:'liga'; -webkit-font-smoothing:antialiased;
          vertical-align:middle;
        }
        .brand { font-family:'Inter',sans-serif; font-size:20px; font-weight:700; color:var(--ink); }
        [data-testid="stSidebar"] .brand { font-size:17px; }
        [data-testid="stSidebar"] .mathmind-mark { flex-basis:28px; width:28px; height:28px; font-size:16px; }
        [data-testid="stSidebar"] .brand-lockup { gap:7px; white-space:nowrap; }
        .brand-lockup,.auth-brand-lockup { display:flex; align-items:center; gap:10px; font-weight:700; }
        .mathmind-mark {
          display:inline-flex; align-items:center; justify-content:center; width:34px; height:34px;
          flex:0 0 34px; border-radius:9px; background:var(--primary);
          color:white; font-size:19px; font-weight:700; white-space:nowrap;
        }
        .grade-pill,.badge,.status-pill {
          display:inline-flex; align-items:center; gap:5px; padding:5px 10px; border-radius:999px;
          background:var(--surface-mid); color:var(--ink); font-size:12px; font-weight:600;
          white-space:nowrap;
        }
        .eyebrow {
          color:var(--primary); font-size:11px; font-weight:700; letter-spacing:.13em;
          text-transform:uppercase; margin-bottom:7px;
        }
        .muted,.caption { color:var(--muted)!important; line-height:1.65; }
        .hero {
          padding:25px 28px; border:1px solid var(--line); border-radius:16px;
          background:linear-gradient(115deg,#fff 8%,#F2F1FF 100%); box-shadow:var(--shadow);
        }
        .hero h1 { margin:.25rem 0 .45rem; }
        .card {
          background:var(--surface); border:1px solid var(--line); border-radius:12px;
          padding:18px 20px; box-shadow:var(--shadow); height:100%;
        }
        .card-title { font-weight:600; font-size:16px; margin:.1rem 0 .45rem; }
        .card-copy { color:var(--muted); font-size:13px; line-height:1.6; }
        .metric { font-size:28px; font-weight:700; letter-spacing:-.04em; color:var(--ink); }
        .metric-card {
          min-height:112px; padding:15px 16px; background:white;
          border:1px solid var(--line); border-radius:11px; box-shadow:var(--shadow);
        }
        .metric-heading { display:flex; align-items:center; gap:7px; color:var(--muted);
          font-size:12px; font-weight:600; line-height:1.4; min-height:30px; }
        .metric-icon { color:var(--primary); font-size:17px; }
        .metric-card .metric { margin:5px 0 2px; font-size:26px; }
        .metric-card .card-copy { font-size:11px; }
        .feature-icon,.action-icon {
          display:flex; align-items:center; justify-content:center; width:38px; height:38px;
          color:var(--primary); background:var(--primary-soft); border-radius:10px; margin-bottom:13px;
        }
        .feature-icon .material-symbols-outlined,.action-icon .material-symbols-outlined { font-size:21px; }
        .action-card {
          min-height:132px; padding:17px 19px; background:white; border:1px solid var(--line);
          border-radius:12px 12px 0 0; box-shadow:var(--shadow);
        }
        .action-card-primary { background:linear-gradient(125deg,#fff,#F5F4FF); }
        .action-icon { width:32px; height:32px; margin-bottom:9px; }
        .action-icon-violet { color:var(--violet); background:var(--violet-soft); }
        .st-key-dashboard_solve button,.st-key-continue_learning button,
        .st-key-continue_empty button { border-radius:0 0 10px 10px!important; }
        .dashboard-title { margin:.25rem 0 .1rem!important; }
        .dashboard-intro { margin:0 0 20px; }
        .dashboard-section { margin:22px 0 12px; }
        .progress-card {
          padding:17px 19px; border:1px solid var(--line); border-radius:12px;
          background:white; box-shadow:var(--shadow);
        }
        .progress-card-heading { display:flex; align-items:center; gap:8px; color:var(--primary); }
        .progress-card-heading strong { color:var(--ink); font-size:14px; }
        .progress-stat { font-size:24px; font-weight:700; margin:15px 0 10px; }
        .progress-stat span { font-size:12px; font-weight:500; color:var(--muted); }
        .progress-track { height:8px; overflow:hidden; background:var(--surface-high); border-radius:99px; }
        .progress-fill { height:100%; background:linear-gradient(90deg,var(--primary),var(--violet)); border-radius:99px; }
        .progress-caption { margin-top:8px; color:var(--muted); font-size:11px; }
        .topic-item {
          display:flex; align-items:center; justify-content:space-between; gap:10px;
          padding:11px 0; border-bottom:1px solid var(--line); font-size:13px;
        }
        .topic-item:last-child { border-bottom:0; }
        .topic-item strong { color:var(--muted); font-size:11px; font-weight:500; text-align:right; }
        .empty-note {
          padding:15px 16px; border:1px dashed var(--outline); border-radius:10px;
          background:var(--surface-low); color:var(--muted); font-size:13px; line-height:1.6;
        }
        .guidance-card {
          padding:20px; background:white; border:1px solid var(--line); border-radius:12px;
          box-shadow:var(--shadow);
        }
        .guidance-icon {
          display:grid; place-items:center; width:36px; height:36px; border-radius:10px;
          background:var(--violet-soft); color:var(--violet); margin-bottom:13px;
        }
        .guidance-divider { border-top:1px solid var(--line); margin:17px 0 12px; }
        .guidance-step { display:flex; gap:10px; align-items:flex-start; margin:12px 0; }
        .guidance-step > span {
          display:grid; place-items:center; flex:0 0 auto; width:22px; height:22px;
          border-radius:50%; background:var(--primary-soft); color:var(--primary);
          font-size:11px; font-weight:700;
        }
        .guidance-step strong { display:block; font-size:12px; }
        .guidance-step small { display:block; color:var(--muted); font-size:11px; line-height:1.5; margin-top:3px; }
        .history-primary { display:flex; flex-direction:column; gap:4px; min-width:0; }
        .history-primary span { display:-webkit-box; -webkit-line-clamp:1; -webkit-box-orient:vertical;
          overflow:hidden; max-width:790px; font-size:12px; }
        .profile-summary {
          display:flex; align-items:flex-start; gap:12px; padding:15px 17px;
          background:white; border:1px solid var(--line); border-radius:11px; box-shadow:var(--shadow);
        }
        .profile-summary-icon {
          display:grid; place-items:center; width:34px; height:34px; flex:0 0 auto;
          background:var(--violet-soft); color:var(--violet); border-radius:9px;
        }
        .profile-summary strong { font-size:13px; }
        .profile-summary p { margin:4px 0 0; color:var(--muted); font-size:12px; line-height:1.55; }
        .sidebar-subtitle { margin:4px 0 0 44px; color:var(--muted); font-size:11px; }
        .sidebar-grade { margin:3px 0 0 44px; color:var(--muted); font-size:10px; font-weight:600; }
        .sidebar-label { padding:2px 10px 7px; color:var(--muted); font-size:10px;
          font-weight:700; letter-spacing:.12em; }
        .sidebar-user {
          display:flex; align-items:center; gap:10px; padding:7px 4px 14px;
        }
        .sidebar-avatar {
          display:grid; place-items:center; width:34px; height:34px; border-radius:50%;
          background:var(--primary-soft); color:var(--primary-ink); font-weight:700; font-size:12px;
        }
        .sidebar-user strong { display:block; font-size:12px; }
        .sidebar-user small { display:block; color:var(--muted); font-size:11px; margin-top:2px; }
        .section-heading { color:var(--ink); font-size:18px; font-weight:600; margin:4px 0 14px; }
        .profile-row,.history-row {
          display:flex; gap:12px; align-items:center; justify-content:space-between;
          background:var(--surface); border:1px solid var(--line); border-radius:12px;
          padding:12px 15px; margin:7px 0; box-shadow:0 2px 8px rgba(23,32,51,.025);
        }
        .profile-row span,.history-row span { color:var(--muted); }
        .history-row { align-items:flex-start; flex-direction:column; gap:4px; }
        .st-key-nav_dashboard button,.st-key-nav_solve button,.st-key-nav_learning button,
        .st-key-nav_history button,.st-key-nav_profile button {
          border:0!important; justify-content:flex-start!important; text-align:left!important;
          border-radius:8px!important; min-height:42px; font-size:14px!important;
          font-weight:500!important; padding:8px 12px!important;
          color:var(--muted)!important; background:transparent!important;
        }
        .st-key-nav_dashboard button:hover,.st-key-nav_solve button:hover,
        .st-key-nav_learning button:hover,.st-key-nav_history button:hover,
        .st-key-nav_profile button:hover { color:var(--ink)!important; background:var(--surface-mid)!important; }
        [data-testid="stSidebar"] .st-key-nav_dashboard button,
        [data-testid="stSidebar"] .st-key-nav_solve_a_problem button,
        [data-testid="stSidebar"] .st-key-nav_my_learning button,
        [data-testid="stSidebar"] .st-key-nav_practice_history button,
        [data-testid="stSidebar"] .st-key-nav_my_profile button {
          border:0!important; justify-content:flex-start!important; text-align:left!important;
          border-radius:8px!important; min-height:41px; font-size:13px!important;
          font-weight:500!important; padding:8px 11px!important;
        }
        [data-testid="stSidebar"] .st-key-nav_settings button,
        [data-testid="stSidebar"] .st-key-sign_out button {
          border:0!important; justify-content:flex-start!important; text-align:left!important;
          border-radius:8px!important; min-height:41px; font-size:13px!important;
          font-weight:500!important; padding:8px 11px!important;
          color:var(--muted)!important; background:transparent!important;
        }
        [data-testid="stSidebar"] .st-key-nav_dashboard button[kind="tertiary"],
        [data-testid="stSidebar"] .st-key-nav_solve_a_problem button[kind="tertiary"],
        [data-testid="stSidebar"] .st-key-nav_my_learning button[kind="tertiary"],
        [data-testid="stSidebar"] .st-key-nav_practice_history button[kind="tertiary"],
        [data-testid="stSidebar"] .st-key-nav_my_profile button[kind="tertiary"] {
          color:var(--muted)!important; background:transparent!important;
        }
        [data-testid="stSidebar"] .st-key-nav_dashboard button[kind="primary"],
        [data-testid="stSidebar"] .st-key-nav_solve_a_problem button[kind="primary"],
        [data-testid="stSidebar"] .st-key-nav_my_learning button[kind="primary"],
        [data-testid="stSidebar"] .st-key-nav_practice_history button[kind="primary"],
        [data-testid="stSidebar"] .st-key-nav_my_profile button[kind="primary"] {
          color:var(--primary-ink)!important; background:var(--primary-soft)!important;
          border-color:transparent!important; font-weight:600!important;
        }
        [data-testid="stSidebar"] div.stButton { margin:0; }
        .st-key-nav_dashboard-active button,.st-key-nav_solve-active button,
        .st-key-nav_learning-active button,.st-key-nav_history-active button,
        .st-key-nav_profile-active button {
          color:var(--primary-ink)!important; background:var(--primary-soft)!important; font-weight:600!important;
        }
        div.stButton > button {
          border-radius:8px; border:1px solid var(--line); min-height:40px;
          color:var(--ink); background:var(--surface); font-weight:600;
          transition:background .12s ease,border-color .12s ease,transform .12s ease;
        }
        div.stButton > button:hover { border-color:#A5B4FC; color:var(--primary); background:#F8F8FF; }
        div.stButton > button[kind="primary"],button[kind="primaryFormSubmit"] {
          border-radius:8px; background:var(--primary); border:1px solid var(--primary);
          color:#fff; font-weight:600; min-height:42px;
        }
        div.stButton > button[kind="primary"]:hover,button[kind="primaryFormSubmit"]:hover {
          background:#3730A3; border-color:#3730A3; color:white;
        }
        [data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {
          background:white; border-color:var(--outline); border-radius:8px; min-height:42px;
        }
        [data-testid="stTextInput"] input:focus,[data-testid="stTextArea"] textarea:focus {
          border-color:var(--primary); box-shadow:0 0 0 2px rgba(67,56,202,.13);
        }
        [data-testid="stTextArea"] textarea::placeholder,
        [data-testid="stTextInput"] input::placeholder {
          color:var(--muted)!important; opacity:1;
        }
        [data-testid="stFileUploader"] {
          padding:24px; border:2px dashed var(--outline); border-radius:12px;
          background:var(--surface-low);
        }
        [data-testid="stTabs"] [role="tab"] { font-weight:600; color:var(--muted); }
        [data-testid="stTabs"] [aria-selected="true"] { color:var(--primary); }
        [data-testid="stProgressBar"] > div > div { background:var(--primary); border-radius:99px; }
        [data-testid="stChatMessage"] {
          background:var(--surface); border:1px solid var(--line); border-radius:12px;
          padding:12px 16px; margin:8px 0;
        }
        .step {
          display:flex; gap:11px; align-items:flex-start; border-left:3px solid var(--outline);
          margin:7px 0; padding:12px 14px; background:white;
          border-radius:0 10px 10px 0; box-shadow:0 2px 6px rgba(23,32,51,.025);
        }
        .step code { font-family:'JetBrains Mono',monospace; font-size:14px; color:var(--ink); }
        .step-number {
          display:grid; place-items:center; width:24px; height:24px; flex:0 0 auto;
          border-radius:50%; background:var(--surface-mid); color:var(--muted);
          font-size:11px; font-weight:700;
        }
        .step-content { min-width:0; overflow-wrap:anywhere; }
        .step-content .card-copy { margin-top:5px; font-size:11px; }
        .step-good { border-left-color:var(--green); }
        .step-error { border-left-color:var(--red); background:#FFFAFA; }
        .step-uncertain { border-left-color:var(--amber); background:#FFFCF5; }
        .question-card,.diagnosis-card,.coach-header {
          padding:15px 17px; margin:9px 0; background:white; border:1px solid var(--line);
          border-radius:11px; box-shadow:0 2px 8px rgba(23,32,51,.025);
        }
        .question-card .eyebrow,.diagnosis-card .eyebrow { font-size:9px; }
        .question-text { font-size:15px; line-height:1.55; }
        .analysis-subheading { margin-top:19px; }
        .diagnosis-card { border-left:3px solid var(--amber); background:#FFFCF5; margin-top:15px; }
        .diagnosis-card .card-title { margin-bottom:5px; }
        .coach-header { margin-top:4px; background:linear-gradient(130deg,#fff,#F8F6FF); }
        .coach-header .section-heading { margin:0 0 3px; }
        .analysis-page-title {
          margin:0!important; font-size:19px!important; line-height:1.35!important;
          font-weight:600!important; letter-spacing:-.025em!important;
        }
        .mode-badge {
          display:flex; align-items:center; justify-content:center; gap:5px;
          padding:6px 10px; white-space:nowrap; border-radius:999px;
          background:var(--violet-soft); color:#4C1D95; font-size:11px; font-weight:600;
        }
        .mode-badge .material-symbols-outlined { font-size:15px; }
        .st-key-solution_panel,.st-key-tutor_panel {
          padding:18px 19px; background:white; border:1px solid var(--line);
          border-radius:14px; box-shadow:0 2px 6px rgba(23,32,51,.035);
        }
        .st-key-solution_panel [data-testid="stVerticalBlock"],
        .st-key-tutor_panel [data-testid="stVerticalBlock"] { gap:.7rem; }
        .analysis-card-heading {
          display:flex; align-items:center; justify-content:space-between; gap:10px;
          margin:0 0 8px;
        }
        .analysis-card-heading h2 {
          margin:0; font-size:16px!important; line-height:1.5!important;
          font-weight:600!important; white-space:nowrap;
        }
        .analysis-card-heading > span {
          color:var(--muted); font-size:10px; line-height:1.5; text-align:right;
        }
        .st-key-solution_panel [data-testid="stImage"] {
          padding:6px; margin:4px 0 0; border:1px solid var(--line);
          border-radius:11px; background:var(--surface-low);
        }
        .st-key-solution_panel [data-testid="stImage"] img {
          max-height:218px; object-fit:cover; border-radius:7px;
        }
        .st-key-solution_panel [data-testid="stImage"] figcaption {
          padding:5px 2px 0; color:var(--muted); font-size:10px; line-height:1.45;
        }
        .equation-row {
          display:flex; align-items:center; justify-content:space-between; gap:12px;
          margin:2px 0 5px; font-size:10px; color:var(--muted);
        }
        .equation-row code,.solution-step code {
          font-family:'JetBrains Mono',monospace; color:var(--ink)!important;
          font-size:12px; line-height:1.5; overflow-wrap:anywhere;
          background-color:var(--surface-low)!important; padding:0!important; border:0!important;
          white-space:pre-wrap;
        }
        .solution-step {
          margin:7px 0; padding:9px 10px; border:1px solid var(--line);
          border-radius:11px; background:var(--surface-low);
        }
        .solution-step-main {
          display:flex; align-items:center; gap:8px; min-height:24px;
        }
        .solution-step-main > code { flex:1; }
        .solution-step .step-number {
          width:21px; height:21px; background:var(--surface-high);
          color:var(--ink); font-size:10px;
        }
        .solution-step-warning {
          padding:10px; background:rgba(254,243,199,.48);
          border:1.5px solid var(--amber); border-radius:10px;
        }
        .solution-step-warning .step-number { background:var(--amber); color:white; }
        .step-status {
          display:inline-flex; align-items:center; justify-content:center; gap:3px;
          padding:4px 7px; border-radius:999px; background:var(--surface-mid);
          color:#475569; font-size:9px; font-weight:500; line-height:1.3; white-space:nowrap;
        }
        .step-status .material-symbols-outlined { font-size:12px; }
        .step-status-warning { background:var(--amber-soft); color:#78350F; }
        .step-status-good { background:var(--green-soft); color:#14532D; }
        .solution-step-note {
          margin:5px 0 0 29px; color:#78350F; font-size:10px; line-height:1.5;
        }
        .diagnosis-card {
          padding:11px 13px; margin:9px 0 0; border:1px solid #F3D28A;
          border-left:3px solid var(--amber); border-radius:0 9px 9px 0;
          background:rgba(254,243,199,.4);
        }
        .diagnosis-card .eyebrow { margin-bottom:4px; font-size:9px; }
        .diagnosis-card .card-copy { color:#78350F!important; font-size:10px; line-height:1.5; }
        .diagnosis-card-neutral { border-color:var(--line); background:var(--surface-low); color:var(--muted); }
        .tutor-heading {
          display:flex; align-items:center; justify-content:space-between;
          padding:1px 0 12px; margin-bottom:1px; border-bottom:1px solid var(--line);
        }
        .tutor-title { display:flex; align-items:center; gap:8px; }
        .tutor-title h2 {
          margin:0; font-size:15px!important; line-height:1.4!important;
          font-weight:600!important; letter-spacing:-.02em!important;
        }
        .tutor-icon {
          display:grid; place-items:center; width:29px; height:29px;
          border-radius:50%; background:var(--violet-soft); color:#4C1D95; font-size:17px;
        }
        .tutor-progress-label {
          display:flex; align-items:center; justify-content:space-between; gap:8px;
          margin:0 0 6px; color:var(--primary); font-size:9px; font-weight:500;
        }
        .tutor-progress-track {
          height:4px; width:100%; overflow:hidden; margin-bottom:9px;
          border-radius:999px; background:var(--surface-mid);
        }
        .tutor-progress-fill {
          height:100%; border-radius:inherit; background:var(--primary);
          transition:width .2s ease-out;
        }
        .st-key-tutor_message {
          padding:15px 16px; margin:5px 0 3px; border:1px solid var(--line);
          border-radius:10px; background:var(--surface-low); color:var(--ink);
        }
        .st-key-tutor_message [data-testid="stMarkdownContainer"] {
          font-size:19px; line-height:1.65;
        }
        .st-key-tutor_message p { margin:0 0 10px; font-size:19px; line-height:1.65; }
        .st-key-tutor_message p:last-child { margin-bottom:0; }
        .st-key-tutor_message .tutor-encouragement {
          margin:0 0 9px; color:var(--primary); font-size:16px; font-weight:600;
        }
        .student-response-bubble {
          padding:8px 11px; margin:4px 0; border-radius:9px;
          background:var(--primary-soft); color:var(--primary-ink); font-size:14px;
        }
        .student-response-bubble span { font-weight:600; }
        .student-response-bubble p { margin:3px 0 0; font-size:14px; }
        .st-key-hint_card {
          padding:13px 15px; border:1px solid rgba(124,58,237,.25);
          border-radius:10px; background:rgba(237,233,254,.65);
        }
        .st-key-hint_card .hint-card-title {
          display:flex; align-items:center; gap:6px; margin-bottom:6px;
          color:#4C1D95; font-size:14px; font-weight:600;
        }
        .st-key-hint_card .hint-card-title .material-symbols-outlined { font-size:18px; }
        .st-key-hint_card [data-testid="stMarkdownContainer"] {
          color:#3B0764; font-size:17px; line-height:1.65;
        }
        .st-key-hint_card p { margin:5px 0 9px; font-size:17px; line-height:1.65; }
        .st-key-tutor_hint_ button { min-height:42px!important; font-size:14px!important; }
        .st-key-tutor_panel [data-testid="stTextArea"] label {
          margin:0 0 5px; font-size:14px; font-weight:600;
        }
        .st-key-tutor_panel [data-testid="stTextArea"] textarea {
          min-height:88px; padding:10px 12px; font-size:16px; line-height:1.55;
        }
        .tutor-reassurance { color:var(--muted); font-size:13px; line-height:1.5; }
        .st-key-tutor_panel [data-testid="stFormSubmitButton"] button {
          min-height:42px!important; padding:8px 12px!important; font-size:14px!important;
          white-space:nowrap; color:#fff!important;
        }
        .st-key-analysis_upload_another button {
          min-height:32px!important; padding:4px 9px!important; font-size:10px!important;
          white-space:nowrap;
        }
        .timeline { border-left:2px solid var(--primary-soft); padding-left:16px; margin:8px 0 16px; }
        .timeline-item { position:relative; margin:0 0 14px; color:var(--muted); font-size:13px; }
        .timeline-item:before {
          content:''; position:absolute; left:-21px; top:4px; width:8px; height:8px;
          background:var(--violet); border-radius:50%;
        }
        .auth-brand-panel {
          min-height:650px; display:flex; flex-direction:column; justify-content:space-between;
          padding:28px; background:#F1F3FA; border:1px solid var(--line); border-radius:16px;
        }
        .auth-brand-lockup { font-size:17px; }
        .auth-brand-lockup .grade-pill { margin-left:auto; }
        .auth-copy { margin:30px 0 14px; }
        .auth-copy h1 { font-size:34px!important; max-width:560px; margin:.35rem 0 .6rem; }
        .auth-copy p { color:var(--muted); line-height:1.7; max-width:510px; }
        .math-illustration {
          padding:18px 20px; border:1px solid #DDE1F0; border-radius:12px;
          background:linear-gradient(135deg,#fff 0%,#FAFAFF 100%);
          box-shadow:0 12px 26px rgba(38,48,100,.07); transform:rotate(-1deg);
        }
        .illustration-label { display:flex; align-items:center; gap:7px; color:var(--primary);
          font-size:10px; font-weight:700; letter-spacing:.11em; }
        .equation-line { padding:9px 5px; font:500 16px 'JetBrains Mono',monospace;
          border-bottom:1px solid var(--line); color:var(--ink); }
        .equation-error { color:var(--red); background:#FFF7F7; }
        .equation-error span { font:500 11px 'Inter',sans-serif; float:right; }
        .illustration-hint { display:flex; align-items:center; gap:8px; margin-top:12px;
          padding:10px 12px; border-radius:8px; background:var(--violet-soft); color:#4C1D95;
          font-size:12px; line-height:1.5; }
        .auth-features { display:grid; gap:10px; margin:20px 0; }
        .auth-feature,.preference-card { display:flex; align-items:flex-start; gap:11px; }
        .auth-feature > span,.preference-card > span {
          display:flex; align-items:center; justify-content:center; width:34px; height:34px;
          border-radius:9px; color:var(--primary); background:var(--primary-soft); flex:0 0 auto;
        }
        .auth-feature strong,.preference-card strong { display:block; font-size:13px; font-weight:600; }
        .auth-feature p,.preference-card p { margin:2px 0 0; color:var(--muted); font-size:12px; line-height:1.5; }
        .auth-tagline { padding-top:14px; border-top:1px solid var(--line); color:var(--muted); font-size:13px; }
        .auth-form-heading { margin:0 0 18px; }
        .auth-form-heading h2 { margin:.2rem 0 .35rem; }
        .auth-footnote { color:var(--muted); font-size:12px; text-align:center; padding-top:12px; }
        .profile-identity {
          display:flex; align-items:center; gap:14px; padding:18px 20px;
          background:white; border:1px solid var(--line); border-radius:12px; box-shadow:var(--shadow);
        }
        .profile-identity h3 { margin:0; }
        .profile-identity p { margin:3px 0 0; color:var(--muted); font-size:13px; }
        .avatar {
          width:54px; height:54px; border-radius:50%; display:grid; place-items:center;
          background:var(--primary-soft); color:var(--primary-ink); font-weight:700; font-size:18px;
        }
        .profile-identity .status-pill { margin-left:auto; color:var(--green); background:var(--green-soft); }
        .preference-card {
          padding:12px; margin:8px 0; background:white; border:1px solid var(--line); border-radius:10px;
        }
        .preference-card > span { width:30px; height:30px; }
        hr { border-color:var(--line); }
        @media(max-width:900px) {
          [data-testid="stMain"] .block-container { padding:22px 20px 48px; }
          [data-testid="stSidebar"] {
            width:192px!important; min-width:192px!important; max-width:192px!important;
          }
          [data-testid="stSidebar"] .brand-lockup { gap:7px; }
          .auth-brand-panel { min-height:unset; padding:22px; }
          .auth-copy h1 { font-size:28px!important; }
          .math-illustration { margin:8px 0; }
          .mode-badge { font-size:10px; }
        }
        @media(max-width:650px) {
          h1 { font-size:24px!important; }
          h2 { font-size:20px!important; }
          [data-testid="stMain"] .block-container { padding:18px 15px 40px; }
          .hero { padding:18px; }
          .card { padding:15px; }
          .auth-brand-panel { padding:18px; }
          .math-illustration { display:none; }
          .auth-features { margin:14px 0; }
          .profile-identity { align-items:flex-start; flex-wrap:wrap; }
          .profile-identity .status-pill { margin-left:0; }
          .profile-row { align-items:flex-start; flex-direction:column; }
          .metric-card { min-height:unset; }
          .action-card { min-height:unset; }
          .analysis-page-title { font-size:17px!important; }
          .analysis-card-heading { align-items:flex-start; flex-direction:column; gap:2px; }
          .analysis-card-heading > span { text-align:left; }
          .solution-step-main { flex-wrap:wrap; }
          .step-status { margin-left:28px; }
          .tutor-progress-label { font-size:9px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
