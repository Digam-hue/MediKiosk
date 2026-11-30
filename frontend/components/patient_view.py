import streamlit as st
from components.common import api_get, api_post, api_get_bytes

def render_patient_view():
    patient_id = st.session_state.get("user_data", {}).get("patient_id", "PAT-000001")
    
    st.title("🏥 Patient Portal — MediKiosk")
    st.subheader(f"Welcome, Patient {patient_id}")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "👤 Profile", 
        "🩺 Interactive Clinical Intake (Part 1)", 
        "📑 Medical Document OCR (Part 2)", 
        "📋 Visit History", 
        "💊 Prescriptions"
    ])

    # ── Tab 1: Profile ────────────────────────────────────────────────────────
    with tab1:
        st.markdown("### Patient Profile & Demographics")
        patient, err = api_get(f"/patients/{patient_id}")
        if patient:
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Patient ID:** `{patient['patient_id']}`")
                st.write(f"**Name:** {patient['name']}")
                st.write(f"**Gender:** {patient.get('gender', 'N/A')}")
            with col2:
                st.write(f"**Date of Birth:** {patient.get('date_of_birth', 'N/A')}")
                st.write(f"**Phone:** {patient.get('phone', 'N/A')}")
                st.write(f"**Preferred Language:** {patient.get('preferred_language', 'English')}")
        else:
            st.warning("Patient details loading...")

    # ── Tab 2: Interactive Clinical Intake (Part 1 Real Engine) ───────────────
    with tab2:
        st.markdown("### Real-Time Multilingual Clinical History Intake")

        # 1. Active Visit check
        visits, _ = api_get(f"/patients/{patient_id}/visits")
        current_visit = visits[0] if visits and visits[0]["status"] != "COMPLETED" else None

        if not current_visit:
            st.info("No active consultation visit found. Register for today's visit below.")
            col_dept, col_btn = st.columns([2, 1])
            with col_dept:
                dept = st.selectbox("Select Specialty Department", ["General Medicine", "Cardiology", "Pulmonology", "Gastroenterology"])
            with col_btn:
                st.write("")
                st.write("")
                if st.button("➕ Start New Visit"):
                    new_v, err = api_post("/visits", json_data={
                        "patient_id": patient_id,
                        "department": dept,
                        "priority": "NORMAL"
                    })
                    if new_v:
                        st.success(f"Created Visit: {new_v['visit_id']}")
                        st.rerun()
                    else:
                        st.error(f"Error creating visit: {err}")
        else:
            visit_id = current_visit["visit_id"]
            st.success(f"**Active Visit ID:** `{visit_id}` | Department: **{current_visit.get('department', 'General Medicine')}** | Status: `{current_visit['status']}`")

            st.divider()

            # 2. Language Selection & Consent
            lang_col1, lang_col2 = st.columns([1, 2])
            with lang_col1:
                selected_lang = st.selectbox("🌐 Choose Language / భాష / भाषा", ["English", "తెలుగు (Telugu)", "హిందీ (Hindi)"])
                lang_code = "te" if "తెలుగు" in selected_lang else ("hi" if "హిందీ" in selected_lang else "en")
            with lang_col2:
                st.info("ℹ️ MediKiosk uses an adaptive conversational engine to understand your symptoms accurately before seeing the doctor.")

            # 3. Session state initialization
            if f"history_started_{visit_id}" not in st.session_state:
                st.session_state[f"history_started_{visit_id}"] = False

            if not st.session_state[f"history_started_{visit_id}"]:
                initial_comp = st.text_input("Enter your primary complaint or symptoms (e.g. Chest pain, Fever with cough, Stomach pain):", "Chest pain for 3 days")
                if st.button("🚀 Start Interactive History Session"):
                    res, err = api_post("/history/session/start", json_data={
                        "patient_id": patient_id,
                        "visit_id": visit_id,
                        "language": lang_code,
                        "initial_complaint": initial_comp
                    })
                    if res:
                        st.session_state[f"history_started_{visit_id}"] = True
                        st.session_state[f"session_data_{visit_id}"] = res
                        st.rerun()
                    else:
                        st.error(f"Failed to start history session: {err}")
            else:
                sess_data = st.session_state.get(f"session_data_{visit_id}", {})
                history_data = sess_data.get("history", {})
                next_q = sess_data.get("next_question")
                is_completed = sess_data.get("is_completed", False)
                triage = sess_data.get("triage", {})

                # Red flag notification banner
                if triage.get("flag") == "RED":
                    st.error("🚨 **PRIORITY CLINICAL ATTENTION REQUIRED!**\n\nRed-flag symptoms detected (e.g. chest pain with breathlessness/autonomic symptoms). Triage nursing staff alerted immediately.")

                if is_completed or not next_q:
                    st.success("🎉 **Clinical Intake Completed!** Your structured history has been automatically formatted and attached to your consultation file for the doctor.")
                    if st.button("🔄 Restart Intake Session"):
                        st.session_state[f"history_started_{visit_id}"] = False
                        st.rerun()
                else:
                    st.markdown(f"#### ❓ Question {next_q.get('progress_current', 1)} of {next_q.get('progress_total', 6)}")
                    st.progress(min(next_q.get("progress_current", 1) / max(next_q.get("progress_total", 6), 1), 1.0))
                    
                    st.subheader(f"🗣️ {next_q['prompt_text']}")
                    
                    field_name = next_q.get("field_name")
                    input_type = next_q.get("input_type")
                    options = next_q.get("options", [])

                    user_ans = None
                    touch_val = None

                    # Render Touch Quick Option Buttons
                    if options:
                        st.markdown("**Touch Options:**")
                        cols = st.columns(min(len(options), 4))
                        for i, opt in enumerate(options):
                            with cols[i % 4]:
                                if st.button(f"🔘 {opt['label']}", key=f"btn_opt_{field_name}_{opt['value']}"):
                                    user_ans = opt["label"]
                                    touch_val = opt["value"]

                    if input_type == "yes_no" and not options:
                        col_y, col_n = st.columns(2)
                        with col_y:
                            if st.button("✅ YES / అవును / हाँ", key=f"yes_{field_name}"):
                                user_ans = "YES"
                                touch_val = "true"
                        with col_n:
                            if st.button("❌ NO / లేదు / नहीं", key=f"no_{field_name}"):
                                user_ans = "NO"
                                touch_val = "false"

                    elif input_type == "scale":
                        scale_val = st.slider("Select Pain / Severity Scale (0 = None, 10 = Severe)", 0, 10, 5, key=f"slider_{field_name}")
                        if st.button("Confirm Scale Value"):
                            user_ans = str(scale_val)
                            touch_val = str(scale_val)

                    # Text / Voice fallback input
                    text_input = st.text_input("Or type your answer below (or use voice input):", key=f"txt_{field_name}")
                    if text_input and st.button("Submit Text Response"):
                        user_ans = text_input

                    if user_ans:
                        msg_res, err = api_post(f"/history/session/{visit_id}/message", json_data={
                            "patient_message": user_ans,
                            "target_field": field_name,
                            "is_touch_input": touch_val is not None,
                            "touch_value": touch_val,
                            "language": lang_code
                        })
                        if msg_res:
                            st.session_state[f"session_data_{visit_id}"] = msg_res
                            st.rerun()
                        else:
                            st.error(f"Error submitting message: {err}")

                st.divider()
                with st.expander("🔍 View Live Structured History JSON"):
                    st.json(history_data)

    # ── Tab 3: Medical Document OCR (Part 2 Real Engine) ───────────────────────
    with tab3:
        st.markdown("### Medical Document Intelligence & OCR Extraction (Part 2)")
        visits, _ = api_get(f"/patients/{patient_id}/visits")
        current_visit = visits[0] if visits else None
        visit_id = current_visit["visit_id"] if current_visit else f"VIS-{patient_id[:6]}"

        st.info("Upload any medical report (CBC Lab Report, X-Ray, Prescription, Discharge Summary). The pipeline will run OCR, classify the report type, extract clinical metrics, and calculate abnormal flags.")

        col_type, col_file = st.columns([1, 2])
        with col_type:
            doc_type = st.selectbox("Document Type Hint", ["LAB_REPORT", "PRESCRIPTION", "HANDWRITTEN_PRESCRIPTION", "XRAY", "DISCHARGE_SUMMARY"])
        with col_file:
            uploaded_file = st.file_uploader("Select PDF or Image", type=["pdf", "png", "jpg", "jpeg"])

        if uploaded_file and st.button("🔬 Process & Extract Document Data"):
            with st.spinner("Running Tesseract OCR & Extractor Agent..."):
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                data = {"patient_id": patient_id, "document_type": doc_type, "visit_id": visit_id}
                res, err = api_post("/documents/upload", json_data=data, files=files)
                if res:
                    st.success(f"Processing Complete! Document ID: `{res['document_id']}`")
                    st.write(f"**Document Type:** `{res['document_type']}` | **OCR Confidence:** `{res['ocr_confidence']*100:.1f}%`")
                    if res["verified"]:
                        st.success("✓ **Verified & Structured Successfully**")
                    else:
                        st.warning("⏳ **Pending Pharmacist / Staff Verification** (Handwritten or Low Confidence)")

                    st.markdown("#### Extracted Clinical Data")
                    s_data = res.get("structured_data", {})
                    if "tests" in s_data:
                        st.table(s_data["tests"])
                    elif "medications" in s_data:
                        st.table(s_data["medications"])
                    else:
                        st.json(s_data)

                    with st.expander("📄 Raw Extracted Text"):
                        st.text(res.get("raw_text", ""))
                else:
                    st.error(f"Error processing document: {err}")

    # ── Tab 4: Visit History ──────────────────────────────────────────────────
    with tab4:
        st.markdown("### Previous Consultation Visits (Never Overwritten)")
        visits, _ = api_get(f"/patients/{patient_id}/visits")
        if visits:
            for v in visits:
                with st.expander(f"🗓️ Visit `{v['visit_id']}` - {v['visit_date'][:10]} | Department: {v['department']} | Priority: {v['priority']}"):
                    st.write(f"**Status:** {v['status']}")
                    ch, _ = api_get(f"/history/{v['visit_id']}")
                    if ch:
                        st.write("**Clinical History Summary:**")
                        st.json(ch["history_json"])
                    else:
                        st.caption("No history recorded for this visit.")
        else:
            st.info("No visit history available.")

    # ── Tab 5: Prescriptions ──────────────────────────────────────────────────
    with tab5:
        st.markdown("### Digital Prescriptions & Downloads")
        rxs, _ = api_get(f"/patients/{patient_id}/prescriptions")
        if rxs:
            for rx in rxs:
                st.markdown(f"#### Prescription `{rx['prescription_id']}` (Visit: {rx['visit_id']})")
                st.write(f"**Status:** `{rx['status']}` | Doctor: `{rx['doctor_id']}`")
                
                if rx.get("items"):
                    st.table(rx["items"])
                
                if rx['status'] == "FINAL":
                    pdf_bytes, err = api_get_bytes(f"/prescriptions/{rx['prescription_id']}/pdf")
                    if pdf_bytes:
                        st.download_button(
                            label="📥 Download Printable PDF Prescription",
                            data=pdf_bytes,
                            file_name=f"{rx['prescription_id']}.pdf",
                            mime="application/pdf",
                            key=f"dl_pdf_{rx['prescription_id']}"
                        )
                    else:
                        st.error(f"Could not fetch PDF: {err}")
                st.divider()
        else:
            st.info("No prescriptions on record.")
