import streamlit as st
import requests

# ======================================================
# CONFIG
# ======================================================
BASE_URL = "http://localhost:5000"
st.set_page_config(page_title="Support Ticket System", layout="wide")

TICKET_PRIORITIES = ["Low", "Medium", "High"]
TICKET_STATUSES = ["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"]

# ======================================================
# SESSION STATE
# ======================================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "role" not in st.session_state:
    st.session_state.role = None

if "api" not in st.session_state:
    st.session_state.api = requests.Session()

# ======================================================
# API HELPERS
# ======================================================
def api_get(path, params=None):
    return st.session_state.api.get(
        f"{BASE_URL}{path}",
        params=params,
        timeout=5
    )


def api_post(path, payload=None):
    return st.session_state.api.post(
        f"{BASE_URL}{path}",
        json=payload,
        timeout=5
    )


# ======================================================
# TITLE
# ======================================================
st.title("🎫 Support Ticket System")

# ======================================================
# AUTH (LOGIN / REGISTER)
# ======================================================
if not st.session_state.logged_in:
    login_tab, register_tab = st.tabs(["Login", "Register"])

    # ---------------- LOGIN ----------------
    with login_tab:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")

        if st.button("Login", key="login_btn"):
            res = api_post("/login", {
                "email": email,
                "password": password
            })

            if res.status_code == 200:
                st.session_state.logged_in = True
                st.session_state.role = res.json()["role"]
                st.success("Logged in successfully")
                st.rerun()
            else:
                st.error("Invalid credentials")

    # ---------------- REGISTER ----------------
    with register_tab:
        reg_email = st.text_input("Email", key="reg_email")
        reg_username = st.text_input("Username", key="reg_username")
        reg_password = st.text_input(
            "Password",
            type="password",
            key="reg_password"
        )
        reg_confirm = st.text_input(
            "Confirm Password",
            type="password",
            key="reg_confirm"
        )

        if st.button("Register", key="register_btn"):
            res = api_post("/register", {
                "email": reg_email,
                "username": reg_username,
                "password": reg_password,
                "confirm_password": reg_confirm
            })

            if res.status_code == 201:
                st.success("Registered successfully. Please login.")
            else:
                st.error(res.json().get("error", "Registration failed"))

# ======================================================
# SIDEBAR NAVIGATION
# ======================================================
st.sidebar.title("📌 Navigation")

if st.session_state.role == "admin":
    page = st.sidebar.radio(
        "Go to",
        ["Dashboard", "All Tickets", "Customers"]
    )
else:
    page = st.sidebar.radio(
        "Go to",
        ["My Tickets", "Create Ticket"]
    )

# ======================================================
# ADMIN: DASHBOARD
# ======================================================
if st.session_state.role == "admin" and page == "Dashboard":
    st.header("📊 Admin Dashboard")

    res = api_get("/admin/stats")
    if res.status_code == 200:
        stats = res.json()
        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Customers", stats["total_customers"])
        col2.metric("Total Tickets", stats["total_tickets"])
        col3.metric("Open Tickets", stats["open_tickets"])
        col4.metric("High Priority", stats["high_priority_tickets"])
    else:
        st.error("Failed to load dashboard")

# ======================================================
# ADMIN: CUSTOMERS
# ======================================================
if st.session_state.role == "admin" and page == "Customers":
    st.header("👥 Customers")

    res = api_get("/admin/customers")
    if res.status_code == 200:
        st.dataframe(res.json()["customers"], use_container_width=True)
    else:
        st.error("Failed to load customers")

# ======================================================
# CUSTOMER: CREATE TICKET
# ======================================================
if st.session_state.role == "customer" and page == "Create Ticket":
    st.header("📝 Create Ticket")

    with st.form("create_ticket"):
        title = st.text_input("Title")
        description = st.text_area("Description")
        priority = st.selectbox("Priority", TICKET_PRIORITIES)

        if st.form_submit_button("Create"):
            res = api_post("/ticket", {
                "title": title,
                "description": description,
                "priority": priority
            })

            if res.status_code in (200, 201):
                st.success("Ticket created")
                st.rerun()
            else:
                st.error(res.json().get("error", "Creation failed"))

# ======================================================
# CUSTOMER: MY TICKETS
# ======================================================
if st.session_state.role == "customer" and page == "My Tickets":
    st.header("🎟 My Tickets")

    col1, col2 = st.columns(2)
    filter_priority = col1.selectbox("Priority", ["ALL"] + TICKET_PRIORITIES)
    filter_status = col2.selectbox("Status", ["ALL"] + TICKET_STATUSES)

    res = api_get("/ticket/view")
    if res.status_code == 200:
        for t in res.json()["tickets"]:
            if filter_priority != "ALL" and t["priority"] != filter_priority:
                continue
            if filter_status != "ALL" and t["status"] != filter_status:
                continue

            with st.expander(f"🎟 {t['title']}"):
                st.write("Description:", t["description"])
                st.write("Priority:", t["priority"])
                st.write("Status:", t["status"])
                st.write("Created At:", t["created_at"])
    else:
        st.error("Failed to load tickets")

# ======================================================
# ADMIN (AGENT): ALL TICKETS
# ======================================================
if st.session_state.role == "admin" and page == "All Tickets":
    st.header("📋 All Tickets")

    res = api_get("/admin/tickets")
    if res.status_code == 200:
        for t in res.json()["tickets"]:
            with st.expander(f"🎟 {t['title']} (ID: {t['ticket_id']})"):
                st.write("User ID:", t["user_id"])
                st.write("Created:", t["created_at"])
                st.write("Description:", t["description"])

                new_priority = st.selectbox(
                    "Priority",
                    TICKET_PRIORITIES,
                    index=TICKET_PRIORITIES.index(t["priority"]),
                    key=f"p_{t['ticket_id']}"
                )

                new_status = st.selectbox(
                    "Status",
                    TICKET_STATUSES,
                    index=TICKET_STATUSES.index(t["status"]),
                    key=f"s_{t['ticket_id']}"
                )

                col1, col2, col3 = st.columns(3)

                with col1:
                    if st.button("Update Priority", key=f"up_{t['ticket_id']}"):
                        api_post("/admin/ticket/update", {
                            "ticket_id": t["ticket_id"],
                            "priority": new_priority
                        })
                        st.rerun()

                with col2:
                    if st.button("Update Status", key=f"us_{t['ticket_id']}"):
                        api_post("/agent/ticket/status", {
                            "ticket_id": t["ticket_id"],
                            "status": new_status
                        })
                        st.rerun()

                with col3:
                    if st.button("Delete", key=f"d_{t['ticket_id']}"):
                        api_post("/admin/ticket/delete", {
                            "ticket_id": t["ticket_id"]
                        })
                        st.rerun()
    else:
        st.error("Failed to load tickets")

# ======================================================
# LOGOUT
# ======================================================
st.divider()

if st.button("Logout"):
    api_post("/logout")
    st.session_state.logged_in = False
    st.session_state.role = None
    st.session_state.api = requests.Session()
    st.rerun()
