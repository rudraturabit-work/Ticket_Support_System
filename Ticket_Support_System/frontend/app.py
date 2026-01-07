
import streamlit as st
import requests

API_BASE_URL = "http://127.0.0.1:5000"

def init_state():
    if "api_session" not in st.session_state:
        st.session_state.api_session = requests.Session()

    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if "role" not in st.session_state:
        st.session_state.role = None
    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "register" 

init_state()




st.title("Support System")
def register_form():
    st.subheader("Register")

    email = st.text_input("Email")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    confirm_password = st.text_input("Confirm Password", type="password")

    if st.button("Register"):
        resp = st.session_state.api_session.post(
            f"{API_BASE_URL}/register",
            json={
                "email": email,
                "username": username,
                "password": password,
                "confirm_password": confirm_password
            }
        )

        if resp.status_code == 201:
            st.success("Registration successful. Please login.")
            st.session_state.auth_mode = "login"
            st.rerun()
        else:
            st.error(resp.json().get("error", "Registration failed"))

    st.markdown("Already registered?")
    if st.button("Go to Login"):
        st.session_state.auth_mode = "login"
        st.rerun()

# -------------------------
# LOGIN FORM
# -------------------------
def login_form():
    st.subheader("Login")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        resp = st.session_state.api_session.post(
            f"{API_BASE_URL}/login",
            json={
                "email": email,
                "password": password
            }
        )
        st.write("RAW RESPONSE:", resp.json())
        if resp.status_code == 200:
            try:
                data = resp.json()
            except Exception:
                st.error("Server returned invalid JSON")
                st.text(resp.text)
                return

            role = data.get("role")
            if not role:
                st.error("Login succeeded but role not returned from server")
                st.json(data)
                return

            st.session_state.logged_in = True
            st.session_state.role = role
            st.success(f"Logged in as {role}")
            st.rerun()

        else:
            try:
                error_msg = resp.json().get("error", "Login failed")
            except Exception:
                error_msg = "Login failed (invalid server response)"
            st.error(error_msg)


        st.markdown("New user?")
        if st.button("Go to Register"):
            st.session_state.auth_mode = "register"
            st.rerun()
# -------------------------
# DASHBOARD (LOGGED IN)
# -------------------------
def dashboard():
    st.success(f"Logged in as {st.session_state.role}")

    if st.session_state.role == "admin":
        st.header("Admin Dashboard")
        st.write("• Assign tickets")
        st.write("• View all users")
    else:
        st.header("Customer Dashboard")
        st.write("• Create ticket")
        st.write("• View tickets")

    if st.button("Logout"):
        st.session_state.api_session.post(f"{API_BASE_URL}/logout")
        st.session_state.logged_in = False
        st.session_state.role = None
        st.session_state.auth_mode = "login"
        st.rerun()


if not st.session_state.logged_in:
    if st.session_state.auth_mode == "register":
        register_form()
    else:
        login_form()
else:
    dashboard()
