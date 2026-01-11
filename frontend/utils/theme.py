import streamlit as st

def init_theme():
    if "dark_mode" not in st.session_state:
        st.session_state.dark_mode = False


def render_theme_toggle():
    with st.sidebar:
        st.markdown("### 🎨 Appearance")
        st.session_state.dark_mode = st.toggle(
            "Dark Mode",
            value=st.session_state.dark_mode
        )


def apply_theme():
    if st.session_state.dark_mode:
        st.markdown("""
        <style>
        /* PAGE */
        body, .stApp {
            background-color: #0E1117;
            color: #FAFAFA;
        }

        /* TEXT */
        h1, h2, h3, h4, h5, h6, p, span, label {
            color: #FAFAFA !important;
        }

        /* INPUTS */
        input, textarea, select {
            background-color: #1E1E1E !important;
            color: #FAFAFA !important;
            border: 1px solid #374151 !important;
        }

        /* BUTTONS */
        .stButton button {
            background-color: #2563EB !important;
            color: white !important;
            border-radius: 8px;
        }

        /* CARDS */
        .stContainer, .stExpander {
            background-color: #111827 !important;
            border-radius: 10px;
            padding: 1rem;
        }

        /* SIDEBAR */
        section[data-testid="stSidebar"] {
            background-color: #020617;
        }
        </style>
        """, unsafe_allow_html=True)
