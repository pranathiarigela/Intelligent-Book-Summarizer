import streamlit as st
from utils.api import get, post
import streamlit.components.v1 as components
from utils.theme import init_theme, render_theme_toggle, apply_theme

init_theme()
render_theme_toggle()
apply_theme()

st.set_page_config(page_title="Compare Summaries", layout="wide")
st.title("📊 Compare Summary Versions")

# ---------------- AUTH CHECK ----------------
auth = get("/me")
if auth.status_code != 200:
    st.warning("Please login first.")
    st.switch_page("app.py")
    st.stop()

# ---------------- SELECT BOOK ----------------
books_res = get("/books")
if books_res.status_code != 200:
    st.error("Failed to load books")
    st.stop()

books = books_res.json().get("books", [])
if not books:
    st.info("No books available")
    st.stop()

book_map = {f"{b['title']} (ID {b['book_id']})": b["book_id"] for b in books}
selected_book = st.selectbox("Select a book", list(book_map.keys()))
book_id = book_map[selected_book]

# ---------------- FETCH SUMMARY HISTORY ----------------
history_res = get(f"/books/{book_id}/summary-history")
if history_res.status_code != 200:
    st.error("Failed to load summary history")
    st.stop()

summaries = history_res.json()["summaries"]
if len(summaries) < 1:
    st.info("No summaries found for this book")
    st.stop()

# ---------------- SUMMARY TABLE ----------------
st.subheader(" Summary Versions")

for s in summaries:
    col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
    with col1:
        st.markdown(
            f"""
            **Version {s['version']}**  
            Model: `{s['model']}`  
            {'⭐ Favorite' if s['is_favorite'] else ''} {'✅ Default' if s['is_default'] else ''}
            """
        )

    with col2:
        if st.button("⭐ Favorite", key=f"fav_{s['summary_id']}"):
            post(f"/summaries/{s['summary_id']}/favorite")
            st.rerun()
    with col3:
        if st.button("✅ Set Default", key=f"default_{s['summary_id']}"):
            post(f"/summaries/{s['summary_id']}/set-default")
            st.rerun()
    with col4:
        if st.button("♻ Restore", key=f"restore_{s['summary_id']}"):
            post(f"/summaries/{s['summary_id']}/restore")
            st.success("Restored as new version")
            st.rerun()

st.divider()

# ---------------- COMPARE TWO SUMMARIES ----------------
st.subheader("🔍 Compare Two Versions")

summary_ids = [s["summary_id"] for s in summaries]
labels = {
    s["summary_id"]: f"Version {s['version']}"
    for s in summaries
}

col1, col2 = st.columns(2)
with col1:
    s1 = st.selectbox("Select First Summary", summary_ids, format_func=lambda x: labels[x])
with col2:
    s2 = st.selectbox("Select Second Summary", summary_ids, format_func=lambda x: labels[x])

if st.button("Compare"):
    diff_res = get(f"/summaries/compare?id1={s1}&id2={s2}")
    if diff_res.status_code != 200:
        st.error("Comparison failed")
    else:
        diff_html = diff_res.json()["diff_html"]
        st.markdown("""
        ### 🧾 Difference Legend
        - <span style="color:green">🟢 Green</span>: Added sentences  
        - <span style="color:red">🔴 Red</span>: Removed sentences  
        - <span style="color:#444">⚪ Gray</span>: Unchanged sentences
        """, unsafe_allow_html=True)
        components.html(
            f"""
            <div style="
                font-family: Arial, sans-serif;
                line-height: 1.6;
                padding: 10px;
                background-color: #fafafa;
                border-radius: 8px;
            ">
                {diff_html}
            </div>
            """,
            height=600,
            scrolling=True
        )
