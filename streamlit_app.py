import json
import os
from typing import Any

import requests
import streamlit as st


def _api_base() -> str:
    return os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")


def _post_json(path: str, payload: dict) -> tuple[int, Any]:
    url = f"{_api_base()}{path}"
    r = requests.post(url, json=payload, timeout=120)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text


def _get_resumes() -> tuple[int, Any]:
    url = f"{_api_base()}/resumes"
    r = requests.get(url, timeout=30)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text


def _post_upload(file) -> tuple[int, Any]:
    url = f"{_api_base()}/upload"
    files = {"file": (file.name, file.getvalue(), file.type)}
    r = requests.post(url, files=files, timeout=120)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text


st.set_page_config(page_title="AI Resume Analyzer", layout="wide")

st.title("AI Resume Analyzer")
st.caption("Upload a resume, select resume_id, and ask questions using a RAG pipeline.")

if "resume_ids" not in st.session_state:
    st.session_state["resume_ids"] = []
if "chat" not in st.session_state:
    st.session_state["chat"] = []

with st.sidebar:
    st.subheader("Backend")
    st.text_input("API base URL", value=_api_base(), key="api_base_url", disabled=True)
    st.write("Set `API_BASE_URL` env var to point at a deployed FastAPI server.")

    st.subheader("Upload resume")
    up = st.file_uploader("Choose a PDF/DOCX", type=["pdf", "docx"], accept_multiple_files=False)
    if st.button("Upload", disabled=(up is None)):
        status, data = _post_upload(up)
        if status >= 400:
            st.error(data)
        else:
            rid = data.get("resume_id") if isinstance(data, dict) else None
            if rid and rid not in st.session_state["resume_ids"]:
                st.session_state["resume_ids"].insert(0, rid)
            st.success(data)

    st.subheader("Select resume")
    if st.button("Refresh resume list"):
        status, data = _get_resumes()
        if status >= 400:
            st.error(data)
        else:
            ids = data.get("resume_ids", []) if isinstance(data, dict) else []
            if ids:
                st.session_state["resume_ids"] = ids

    if st.session_state["resume_ids"]:
        selected = st.selectbox("resume_id", options=st.session_state["resume_ids"], index=0)
    else:
        selected = st.text_input("resume_id (paste from /upload)", value="")

    st.divider()
    if st.button("Clear chat"):
        st.session_state["chat"] = []

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Chat")
    for role, content in st.session_state["chat"]:
        with st.chat_message(role):
            st.write(content)

    question = st.chat_input("Ask about this resume (ATS, missing skills, improvements, job fit, etc.)")
    if question:
        st.session_state["chat"].append(("user", question))

        payload = {"question": question, "top_k": 5}
        if selected:
            payload["resume_id"] = selected

        status, data = _post_json("/ask", payload)
        if status >= 400:
            assistant_msg = data
        else:
            assistant_msg = json.dumps(data, indent=2)

        st.session_state["chat"].append(("assistant", assistant_msg))
        st.rerun()

with col2:
    st.subheader("Tips")
    st.write("- Upload a resume first; copy the returned `resume_id`.")
    st.write("- Ask targeted questions like: 'What skills are missing for a data analyst role?' or 'How can I improve ATS score?' ")
    st.write("- If you upload multiple resumes, select the right `resume_id` in the sidebar.")
