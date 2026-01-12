import streamlit as st
from utils.api import get, post, get_file
import pandas as pd
import plotly.express as px
from utils.theme import init_theme, render_theme_toggle, apply_theme

init_theme()
render_theme_toggle()
apply_theme()

st.set_page_config(page_title="Admin Dashboard", layout="wide")
st.title("🛠 Admin Dashboard")

# ---------------- AUTH CHECK ----------------
auth = get("/me")
if auth.status_code != 200 or auth.json().get("role") != "admin":
    st.error("Admin access required")
    st.stop()

# ---------------- DASHBOARD STATS ----------------
stats = get("/admin/dashboard").json()

col1, col2, col3 = st.columns(3)

col1.metric("👥 Total Users", stats["total_users"])
col2.metric("📚 Total Books", stats["total_books"])
col3.metric("📝 Total Summaries", stats["total_summaries"])

st.divider()

# ---------------- USAGE CHART ----------------
st.subheader("📈 System Usage Over Time")

usage_df = pd.DataFrame(stats["usage"])

if not usage_df.empty:
    usage_df["date"] = pd.to_datetime(usage_df["date"])
    fig = px.line(
        usage_df,
        x="date",
        y="count",
        markers=True,
        labels={"count": "Summaries Generated", "date": "Date"},
        title="Daily Summary Generation"
    )
    st.plotly_chart(fig, width="stretch")
else:
    st.info("No usage data yet.")

st.divider()

# ---------------- USER MANAGEMENT ----------------
st.subheader("👤 User Management")

users = get("/admin/users").json()["users"]
users_df = pd.DataFrame(users)

st.dataframe(
    users_df[["user_id", "username", "email", "role", "active"]],
    width="stretch"
)

st.markdown("### Actions")

for u in users:
    with st.expander(f"{u['username']} ({u['email']})"):
        col1, col2, col3 = st.columns(3)

        # Deactivate
        with col1:
            if u["active"]:
                if st.button("🚫 Deactivate", key=f"deact_{u['user_id']}"):
                    post(f"/admin/users/{u['user_id']}/deactivate")
                    st.success("User deactivated")
                    st.rerun()

        # Activate (NEW)
        with col2:
            if not u["active"]:
                if st.button("✅ Activate", key=f"act_{u['user_id']}"):
                    post(f"/admin/users/{u['user_id']}/activate")
                    st.success("User activated")
                    st.rerun()

        # Reset password
        with col3:
            if st.button("🔑 Reset Password", key=f"reset_{u['user_id']}"):
                res = post(f"/admin/users/{u['user_id']}/reset-password")
                temp_pass = res.json().get("temporary_password")
                st.warning(f"Temporary password: `{temp_pass}`")

st.divider()

# ---------------- BACKUP ----------------
st.subheader("💾 Database Backup")

backup = get_file("/admin/backup")
st.download_button(
    "⬇️ Download Backup",
    data=backup.content,
    file_name="database_backup.db",
    mime="application/octet-stream"
)
