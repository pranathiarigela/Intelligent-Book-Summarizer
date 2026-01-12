import requests
import streamlit as st
from utils.api import get,BASE_URL,get_session,delete
from utils.theme import init_theme, render_theme_toggle, apply_theme
st.set_page_config(page_title="Dashboard", layout="wide")

init_theme()
render_theme_toggle()
apply_theme()

# ---------------- AUTH CHECK ----------------
auth = get("/me")
if auth.status_code != 200:
    st.warning("Please login first.")
    st.switch_page("app.py")
    st.stop()
# ---------------- FIRST TIME DASHBOARD GUIDE ----------------
if "dashboard_guide_seen" not in st.session_state:
    st.session_state.dashboard_guide_seen = False

if not st.session_state.dashboard_guide_seen:
    st.info("👋 Welcome to Intelligent Book Summarizer!")

    st.markdown("""
    ### 📌 What you can do here:
    - 📤 **Upload books** (TXT / PDF / DOCX)
    - 🧠 **Generate AI summaries**
    - 🔍 **View & manage uploaded books**
    - 📥 **Download summaries as TXT or PDF**

    👉 **Recommended first step:** Upload a document.
    """)

    if st.button("Got it, let's start 🚀"):
        st.session_state.dashboard_guide_seen = True
        st.rerun()

st.title("📚 Your Books Dashboard")

# ---------------- SESSION STATE ----------------
if "expanded_book" not in st.session_state:
    st.session_state["expanded_book"] = None

# ---------------- FILTERS ----------------
col1, col2 = st.columns([3, 1])

with col1:
    search = st.text_input("🔍 Search by title or author")

with col2:
    sort_label = st.selectbox(
        "Sort by",
        ["Newest first", "Oldest first", "Title A–Z", "Title Z–A"]
    )

sort_map = {
    "Newest first": "date_desc",
    "Oldest first": "date_asc",
    "Title A–Z": "title_asc",
    "Title Z–A": "title_desc",
}

# ---------------- LOAD BOOKS ----------------
params = {
    "search": search,
    "sort": sort_map[sort_label]
}

res = get("/books", params=params)

if res.status_code != 200:
    st.error("Failed to load books.")
    st.stop()

books = res.json().get("books", [])

if not books:
    st.markdown("## 📭 No books yet")

    st.info(
        "You haven't uploaded any books yet.\n\n"
        "Start by uploading a document to generate summaries."
    )

    if st.button("📤 Upload New Book", width="stretch"):
        st.switch_page("pages/3_Upload.py")

    st.stop()
# ---------------- BOOK LIST ----------------
for book in books:
    with st.container():
        c1, c2, c3, c4 = st.columns([5, 2, 2, 1])

        # ---- Book Info ----
        with c1:
            st.subheader(book["title"])
            st.caption(f"Author: {book.get('author', 'Unknown')}")
            st.caption(f"Uploaded: {book['uploaded']}")

        # ---- View Details ----
        with c2:
            if st.button("📄 View Details", key=f"details_{book['book_id']}"):
                if st.session_state["expanded_book"] == book["book_id"]:
                    st.session_state["expanded_book"] = None
                else:
                    st.session_state["expanded_book"] = book["book_id"]

        # ---- Generate Summary ----
        with c3:
            if st.button("🧠 Generate", key=f"gen_{book['book_id']}"):
                st.session_state["selected_book_id"] = book["book_id"]
                st.switch_page("pages/6_Generate_Summary.py")

        # ---- Delete ----
        with c4:
            if st.button("🗑 Delete", key=f"delete_{book['book_id']}"):
                res = delete(f"/books/{book['book_id']}")

                if res.status_code == 200:
                    st.toast("Book deleted successfully", icon="🗑")
                    st.rerun()
                else:
                    st.error(f"Delete failed ({res.status_code})")
        # ---------------- EXPANDED DETAILS ----------------
        if st.session_state["expanded_book"] == book["book_id"]:
            detail_res = get(f"/books/{book['book_id']}/details")

            if detail_res.status_code == 200:
                d = detail_res.json()

                st.markdown("#### 📘 Book Details")
                d1, d2, d3 = st.columns(3)
                d1.metric("File Type", d["file_type"].upper())
                d2.metric("Word Count", d["word_count"])
                d3.metric("Line Count", d["line_count"])
                st.caption(f"Characters: {d['char_count']}")
                st.caption(f"Uploaded on: {d['uploaded_date']}")
            else:
                st.error("Failed to load book details")

        st.divider()

# ---------------- FOOTER ----------------
st.page_link("pages/3_Upload.py", label="➕ Upload New Book")
