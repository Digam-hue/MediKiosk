import streamlit as st
from components.common import apply_custom_css, api_login
from components.patient_view import render_patient_view
from components.doctor_view import render_doctor_view
from components.pharmacist_view import render_pharmacist_view
from components.staff_view import render_staff_view

st.set_page_config(
    page_title="MediKiosk Integration Layer",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_custom_css()

# Session State Initialization
if "token" not in st.session_state:
    st.session_state["token"] = None
if "role" not in st.session_state:
    st.session_state["role"] = None
if "username" not in st.session_state:
    st.session_state["username"] = None
if "user_data" not in st.session_state:
    st.session_state["user_data"] = {}

# Sidebar Navigation & Login
with st.sidebar:
    st.image("https://img.icons8.com/color/96/hospital-2.png", width=64)
    st.title("MediKiosk System")
    st.caption("Part 3 — Persistent Record & Integration Layer")
    st.divider()

    if not st.session_state["token"]:
        st.subheader("🔑 Role Authentication")
        
        quick_role = st.selectbox(
            "Quick Demo Account Login:", 
            ["Doctor (doctor1)", "Patient (patient1)", "Pharmacist (pharm1)", "Staff (staff1)"]
        )

        if quick_role.startswith("Doctor"):
            def_u, def_p = "doctor1", "doctor123"
        elif quick_role.startswith("Patient"):
            def_u, def_p = "patient1", "patient123"
        elif quick_role.startswith("Pharmacist"):
            def_u, def_p = "pharm1", "pharm123"
        else:
            def_u, def_p = "staff1", "staff123"

        username_input = st.text_input("Username:", value=def_u)
        password_input = st.text_input("Password:", value=def_p, type="password")

        if st.button("🚀 Login"):
            res, err = api_login(username_input, password_input)
            if res:
                st.session_state["token"] = res["access_token"]
                st.session_state["role"] = res["role"]
                st.session_state["username"] = res["username"]
                st.session_state["user_data"] = res
                st.success(f"Logged in as {res['role']}")
                st.rerun()
            else:
                st.error(f"Login failed: {err}")
    else:
        st.write(f"👤 **Logged in as:** `{st.session_state['username']}`")
        st.write(f"🛡️ **Role:** `{st.session_state['role']}`")

        # Allow switching view role for demo convenience
        role_map = {"DOCTOR": ("doctor1", "doctor123"), "PATIENT": ("patient1", "patient123"), "PHARMACIST": ("pharm1", "pharm123"), "STAFF": ("staff1", "staff123")}
        current_idx = ["DOCTOR", "PATIENT", "PHARMACIST", "STAFF"].index(st.session_state["role"]) if st.session_state["role"] in ["DOCTOR", "PATIENT", "PHARMACIST", "STAFF"] else 0
        
        active_role = st.selectbox(
            "Active Role View:", 
            ["DOCTOR", "PATIENT", "PHARMACIST", "STAFF"],
            index=current_idx
        )

        if active_role != st.session_state["role"]:
            # Auto switch demo credentials for seamless role switching
            demo_u, demo_p = role_map[active_role]
            res, err = api_login(demo_u, demo_p)
            if res:
                st.session_state["token"] = res["access_token"]
                st.session_state["role"] = res["role"]
                st.session_state["username"] = res["username"]
                st.session_state["user_data"] = res
                st.rerun()

        st.divider()
        if st.button("🚪 Logout"):
            st.session_state["token"] = None
            st.session_state["role"] = None
            st.session_state["username"] = None
            st.session_state["user_data"] = {}
            st.rerun()

# Main Body Routing based on Role
if not st.session_state["token"]:
    st.info("👋 Welcome to MediKiosk SIH26047 Prototype. Please log in from the sidebar to continue.")
    st.markdown("""
    ### System Architecture Overview
    - **Part 1 Integration**: Structured Clinical History Engine JSON ingestion & triage flagging.
    - **Part 2 Integration**: Medical Document OCR Engine JSON ingestion with JSONB flexibility.
    - **Part 3 Persistent Core**: PostgreSQL database, patient isolation security, doctor briefing summaries, RAG vector retrieval, and digital voice prescriptions.
    """)
else:
    view_role = active_role if 'active_role' in locals() else st.session_state["role"]

    if view_role == "PATIENT":
        render_patient_view()
    elif view_role == "DOCTOR":
        render_doctor_view()
    elif view_role == "PHARMACIST":
        render_pharmacist_view()
    elif view_role == "STAFF":
        render_staff_view()
    else:
        st.warning(f"Unknown role view: {view_role}")
