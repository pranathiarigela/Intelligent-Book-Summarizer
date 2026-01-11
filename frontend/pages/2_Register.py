import streamlit as st
from utils.api import post
from utils.theme import init_theme, render_theme_toggle, apply_theme

init_theme()
render_theme_toggle()
apply_theme()

st.title("Create Account")

username = st.text_input("Username")
email = st.text_input("Email")
if not email:
    st.warning("Email is required")
elif "@" not in email:
    st.error("Enter a valid email")

password = st.text_input("Password", type="password")
if len(password) < 8:
    st.warning("Password must be at least 8 characters")
if st.button("Register"):
    res = post("/register", {
        "username": username,
        "email": email,
        "password": password
    })

    if res.status_code == 200:
        st.success("Account created. Please login.")
        st.switch_page("pages/1_Login.py")
    else:
        st.error("User already exists")
