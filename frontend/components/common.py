import streamlit as st
import requests
import os

API_BASE = os.getenv("BACKEND_API_BASE", "http://localhost:8000/api/v1")

def get_headers():
    token = st.session_state.get("token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}

def api_login(username, password):
    try:
        res = requests.post(f"{API_BASE}/auth/login", json={"username": username, "password": password}, timeout=5)
        if res.status_code == 200:
            return res.json(), None
        return None, res.json().get("detail", "Login failed")
    except Exception as e:
        return None, f"Could not connect to backend server ({str(e)})"

def api_get(endpoint, params=None):
    try:
        res = requests.get(f"{API_BASE}{endpoint}", headers=get_headers(), params=params, timeout=10)
        if res.status_code == 200:
            return res.json(), None
        return None, res.json().get("detail", f"Error {res.status_code}")
    except Exception as e:
        return None, str(e)

def api_get_bytes(endpoint):
    try:
        res = requests.get(f"{API_BASE}{endpoint}", headers=get_headers(), timeout=10)
        if res.status_code == 200:
            return res.content, None
        return None, f"Error {res.status_code}"
    except Exception as e:
        return None, str(e)

def api_post(endpoint, json_data=None, files=None):
    try:
        if files:
            res = requests.post(f"{API_BASE}{endpoint}", headers=get_headers(), data=json_data, files=files, timeout=15)
        else:
            res = requests.post(f"{API_BASE}{endpoint}", headers=get_headers(), json=json_data, timeout=15)
        if res.status_code in [200, 201]:
            return res.json(), None
        return None, res.json().get("detail", f"Error {res.status_code}")
    except Exception as e:
        return None, str(e)

def apply_custom_css():
    st.markdown("""
    <style>
    /* Modern UI Aesthetics */
    .stApp {
        background-color: #0F172A;
        color: #F8FAFC;
    }
    .metric-card {
        background: rgba(30, 41, 59, 0.7);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 16px;
        backdrop-filter: blur(10px);
        margin-bottom: 12px;
    }
    .badge-red {
        background-color: #EF4444;
        color: white;
        padding: 4px 10px;
        border-radius: 9999px;
        font-weight: bold;
        font-size: 0.8rem;
    }
    .badge-normal {
        background-color: #10B981;
        color: white;
        padding: 4px 10px;
        border-radius: 9999px;
        font-weight: bold;
        font-size: 0.8rem;
    }
    .badge-draft {
        background-color: #F59E0B;
        color: white;
        padding: 4px 10px;
        border-radius: 9999px;
        font-weight: bold;
        font-size: 0.8rem;
    }
    .rag-box {
        background-color: #1E293B;
        border-left: 4px solid #3B82F6;
        padding: 14px;
        border-radius: 6px;
        margin-top: 10px;
    }
    </style>
    """, unsafe_allow_html=True)
