import streamlit as st
from utils.api import post
from utils.theme import init_theme, render_theme_toggle, apply_theme

init_theme()
render_theme_toggle()
apply_theme()

st.set_page_config(page_title="Sign In")
st.title("Sign In")

email = st.text_input("Email", placeholder="example@gmail.com")
password = st.text_input("Password", type="password")

if st.button("Sign In"):
    res = post("/login", {
        "email": email,
        "password": password
    })

    if res.status_code == 200:
        data = res.json()

        st.session_state.logged_in = True
        st.session_state.user_role = data.get("role", "user")
        st.session_state.user_email = email

        st.success("Login successful")

        # 🔁 Role-based redirect
        if st.session_state.user_role == "admin":
            st.switch_page("pages/8_Admin_Dashboard.py")
        else:
            st.switch_page("pages/4_Dashboard.py")

    else:
        st.error("Please enter email and password")

if st.button("Forgot password?"):
    st.switch_page("pages/5_Forgot_Password.py")
