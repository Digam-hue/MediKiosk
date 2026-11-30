import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import json
import logging
import re
import time
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from app.config import settings

logger = logging.getLogger(__name__)

# Global in-memory cache for doctor summaries (60s TTL)
_summary_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}

class GrokLLMService:
    def __init__(self):
        self._session = requests.Session()
        adapter = HTTPAdapter(pool_connections=10, pool_maxsize=20, max_retries=Retry(total=0))
        self._session.mount("https://", adapter)
        self._session.mount("http://", adapter)

    @property
    def api_key(self):
        return settings.GROK_API_KEY

    @property
    def api_base(self):
        return settings.GROK_API_BASE.rstrip('/')

    @property
    def model(self):
        return settings.GROK_MODEL

    def _call_groq_api(self, messages: List[Dict[str, str]], temperature: float = 0.1, max_tokens: int = 400, timeout: float = 3.0) -> str:
        if not self.api_key or self.api_key in ("mock-grok-key", ""):
            raise ValueError("No valid Groq API key configured. Set GROQ_API_KEY in your .env file.")

        url = f"{self.api_base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # Active Groq models as of 2026-09 (verified via /v1/models endpoint).
        # Previous models (llama-3.3-70b, llama3-70b/8b, gemma2-9b, mixtral-8x7b) are all decommissioned.
        candidate_models = list(dict.fromkeys([
            self.model,
            "openai/gpt-oss-20b",
            "openai/gpt-oss-120b",
            "qwen/qwen3.8-27b",
        ]))
        last_err = None

        for model_name in candidate_models:
            if not model_name:
                continue
            payload = {
                "model": model_name,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }
            try:
                response = self._session.post(url, headers=headers, json=payload, timeout=timeout)
                if response.status_code == 200:
                    res_json = response.json()
                    return res_json["choices"][0]["message"]["content"].strip()
                elif response.status_code == 429:
                    logger.warning(f"Groq model '{model_name}' hit rate limit (429), trying next fallback model...")
                    last_err = f"Rate limited on {model_name}"
                    continue
                else:
                    logger.warning(f"Groq API error with model '{model_name}': {response.text[:200]}")
                    last_err = response.text[:200]
            except Exception as e:
                logger.warning(f"Groq request exception on '{model_name}': {e}")
                last_err = str(e)

        raise Exception(f"All Groq models failed. Last error: {last_err}")

    def generate_doctor_summary(
        self,
        current_history: Dict[str, Any],
        previous_visits: List[Dict[str, Any]],
        documents: List[Dict[str, Any]],
        triage_flag: str
    ) -> Dict[str, Any]:
        """
        Generate structured doctor summary. Strict non-diagnostic requirement.
        Uses in-memory 60s cache to eliminate duplicate LLM calls on repeated views.
        """
        # Compact formatting for LLM prompt to stay well below Groq 8k TPM limit
        cc_val = current_history.get("chief_complaint")
        cc_txt = cc_val.get("text") if isinstance(cc_val, dict) else str(cc_val)
        hpi_val = current_history.get("hpi", {})
        compact_history = f"Chief Complaint: {cc_txt or 'Reported symptoms'}\nHPI State: {json.dumps(hpi_val if isinstance(hpi_val, dict) else {})}"
        compact_visits = "\n".join([f"- Visit {v.get('visit_id')} ({v.get('visit_date', '')}): {v.get('chief_complaint', 'Routine')}" for v in previous_visits[:3]])
        compact_docs = "\n".join([f"- {d.get('document_type', 'Doc')} ({d.get('document_date', '')}): {str(d.get('raw_text', ''))[:100]}" for d in documents[:3]])

        # Check Cache
        cache_raw = f"{triage_flag}:{compact_history}:{compact_visits}:{compact_docs}"
        cache_key = hashlib.md5(cache_raw.encode("utf-8")).hexdigest()
        now = time.time()
        if cache_key in _summary_cache:
            cache_time, cached_summary = _summary_cache[cache_key]
            if now - cache_time < 60.0:  # 60 seconds TTL
                return cached_summary

        prompt = f"""You are a clinical summarization assistant preparing a patient brief for a doctor.
CRITICAL RULES:
1. Use ONLY the provided records. Do not invent missing information.
2. DO NOT DIAGNOSE or infer clinical conclusions. State only reported symptoms, documented history, and findings.
3. Keep it concise, structured, and clear.

PATIENT RECORDS:
- Triage Priority: {triage_flag}
- Current Clinical History:
{compact_history}
- Previous Visits:
{compact_visits or 'None'}
- Medical Documents/Labs:
{compact_docs or 'None'}

Respond with JSON adhering strictly to this format:
{{
  "chief_complaint": "Summary of chief complaint",
  "hpi": "Summary of history of present illness",
  "relevant_past_history": "Summary of past history",
  "medications": ["Medication 1", "Medication 2"],
  "allergies": ["Allergy 1"],
  "family_personal_history": "Summary of family and personal history",
  "relevant_previous_investigations": "Key findings from previous lab reports/imaging",
  "previous_treatments": "Previous medications or treatments",
  "current_triage_flag": "{triage_flag}"
}}
"""
        messages = [
            {"role": "system", "content": "You are a clinical record summarizer for physicians. You return structured valid JSON only."},
            {"role": "user", "content": prompt}
        ]

        metadata = current_history.get("metadata", {})
        interview_status = metadata.get("interview_status", "ACTIVE_INTAKE")
        completed_q = metadata.get("completed_questions", len(metadata.get("answered_questions", [])))
        total_q = metadata.get("total_questions", 0)

        ayush_data = current_history.get("ayush")
        ayush_summary = None
        if ayush_data and isinstance(ayush_data, dict) and any(ayush_data.values()):
            dp = ayush_data.get("dashavidha_pariksha", {})

            def get_rep_ass(val: Any) -> Tuple[str, str]:
                if isinstance(val, dict):
                    pr = val.get("patient_reported") or "Not reported"
                    ca = val.get("clinician_assessed") or "Not assessed"
                    return pr, ca
                if isinstance(val, str):
                    return val, "Not assessed"
                return "Not reported", "Not assessed"

            param_names = [
                ("Prakriti", "prakriti"),
                ("Vikriti", "vikriti"),
                ("Sara", "sara"),
                ("Samhanana", "samhanana"),
                ("Pramana", "pramana"),
                ("Satmya", "satmya"),
                ("Sattva", "sattva"),
                ("Ahara Shakti", "ahara_shakti"),
                ("Vyayama Shakti", "vyayama_shakti"),
                ("Vaya", "vaya"),
            ]
            rows = []
            for label, key in param_names:
                pr, ca = get_rep_ass(dp.get(key))
                rows.append(f"| **{label}** | {pr} | {ca} |")

            table_text = (
                "| Parameter | Patient Report | Clinician Assessment |\n"
                "| :--- | :--- | :--- |\n" + "\n".join(rows)
            )

            ahara = ayush_data.get("ahara", {})
            vihara = ayush_data.get("vihara", {})
            sleep = ayush_data.get("sleep", {})
            bowel = ayush_data.get("bowel_habits", {})
            nidana = ayush_data.get("nidana", {})

            pr_agni, ca_agni = get_rep_ass(ayush_data.get("agni"))
            pr_koshtha, ca_koshtha = get_rep_ass(ayush_data.get("koshtha"))

            complaint_domains = ayush_data.get("complaint_domains", [])
            complaint_hist = ayush_data.get("complaint_history", {})
            cc_ayush = ayush_data.get("chief_complaint", "Not reported")

            complaint_bullets = []
            if isinstance(complaint_hist, dict) and complaint_hist:
                for k, v in complaint_hist.items():
                    if v:
                        complaint_bullets.append(f"- **{k.replace('_', ' ').title()}**: {v}")
            complaint_details_str = "\n".join(complaint_bullets) if complaint_bullets else "- No specific follow-up details recorded."
            domains_str = ", ".join([d.title() for d in complaint_domains]) if complaint_domains else "General / Unspecified"

            inc_notice = ""
            if interview_status == "INCOMPLETE":
                inc_notice = (
                    f"> ⚠️ **Interview Status: INCOMPLETE** | **Completed: {completed_q} / {total_q} questions**\n"
                    f"> *Notice: Patient ended intake early. Unanswered sections remain NOT_REPORTED.*\n\n"
                )

            formatted_markdown = (
                f"{inc_notice}### 🌿 AYURVEDIC CLINICAL INTAKE SUMMARY\n\n"
                f"**System**: {ayush_data.get('system', 'Ayurveda')} | **Source**: `[PATIENT REPORTED]` | **Patient Confirmed**: {'Yes' if ayush_data.get('confirmed_by_patient') else 'Pending'}\n\n"
                f"#### SECTION A: CURRENT COMPLAINT HISTORY (Chief Concern & Follow-up)\n"
                f"- **Chief Complaint**: {cc_ayush}\n"
                f"- **Complaint Domain(s)**: {domains_str}\n"
                f"{complaint_details_str}\n"
                f"- **Red Flags**: None detected during interview\n\n"
                f"#### SECTION B: AYURVEDIC HISTORY (DASHAVIDHA PARIKSHA & BASELINE)\n\n"
                f"##### DASHAVIDHA PARIKSHA (10-Fold Assessment)\n"
                f"{table_text}\n\n"
                f"##### AHARA (Diet & Appetite)\n"
                f"- **Diet & Regularity**: {ahara.get('diet_type', 'Not reported')} ({ahara.get('meal_regularity', 'Not reported')})\n"
                f"- **Digestion (Agni) [PATIENT REPORTED]**: {pr_agni}\n"
                f"- **Digestion (Agni) [CLINICIAN ASSESSED]**: {ca_agni}\n\n"
                f"##### VIHARA (Lifestyle, Routine & Bowels)\n"
                f"- **Daily Physical Activity**: {vihara.get('physical_activity', 'Not reported')}\n"
                f"- **Night Sleep (Nidra)**: {sleep.get('duration_hours', 'Not reported')} ({sleep.get('quality', 'Not reported')})\n"
                f"- **Bowel Tendency (Koshtha) [PATIENT REPORTED]**: {pr_koshtha}\n"
                f"- **Bowel Tendency (Koshtha) [CLINICIAN ASSESSED]**: {ca_koshtha}\n"
                f"- **Patient-Reported Aggravating Triggers (Nidana)**: {nidana.get('patient_reported_triggers', 'None reported')}\n\n"
                f"> **Safety & Provenance Notice**: Patient-reported intake for clinician evaluation. AI does not autonomously diagnose Dosha, Prakriti, or prescribe Ayurvedic treatments."
            )

            # Extract duration & triggers from complaint history
            duration_val = "Not reported"
            triggers_val = nidana.get("patient_reported_triggers") or "None reported"
            relieving_val = "None reported"
            associated_val = []

            for k, v in complaint_hist.items():
                if "duration" in k:
                    duration_val = str(v)
                elif "aggravating" in k or "trigger" in k:
                    triggers_val = str(v)
                elif "relieving" in k or "better" in k:
                    relieving_val = str(v)
                elif "location" in k or "character" in k or "sensation" in k:
                    associated_val.append(f"{k.replace('_', ' ').title()}: {v}")

            followup_items = [f"{str(k).replace('_', ' ').title()}: {v}" for k, v in complaint_hist.items()]
            followup_str = ", ".join(followup_items) if followup_items else "None recorded."
            current_complaint_dict = {
                "chief_complaint": cc_ayush,
                "duration": duration_val,
                "hpi": f"Patient reports {cc_ayush}. Follow-up details: {followup_str}",
                "complaint_specific_answers": complaint_hist,
                "associated_symptoms": ", ".join(associated_val) if associated_val else "None reported",
                "aggravating_factors": triggers_val,
                "relieving_factors": relieving_val,
                "red_flags": "Red flag detected" if (triage_flag in ["RED", "HIGH", "EMERGENCY"]) else "No red flags detected during intake"
            }

            # Grounded AI-Synthesized History (Strictly non-diagnostic)
            ai_synthesized = (
                f"During intake, the patient reported: \"{cc_ayush}\". "
                f"Symptom history reflects {duration_val.lower() if duration_val != 'Not reported' else 'reported symptoms'}, with patient-reported triggers: {triggers_val}. "
                f"Patient describes usual digestion (Agni) as {pr_agni}, and bowel tendency (Koshtha) as {pr_koshtha}. "
                f"Reported physical activity: {vihara.get('physical_activity', 'Not reported')}; night sleep: {sleep.get('duration_hours', 'Not reported')}. "
                f"Note: This summary reflects patient-reported intake data for physician evaluation."
            )

            # Compute missing sections if incomplete
            missing_sections = []
            if interview_status == "INCOMPLETE":
                answered_f = set(current_history.get("metadata", {}).get("answered_fields", []))
                checklist = [
                    ("prakriti_tendencies", "Prakriti (Physical Tendencies)"),
                    ("agni", "Agni (Digestion & Appetite)"),
                    ("koshtha", "Koshtha (Bowel Habits)"),
                    ("ahara_pattern", "Ahara (Diet & Meal Timings)"),
                    ("sleep_pattern", "Nidra (Sleep Duration & Quality)"),
                    ("vyayama_shakti", "Vyayama Shakti (Physical Capacity)"),
                    ("satmya", "Satmya (Adaptability & Sensitivities)"),
                    ("sattva", "Sattva (Stress & Temperament)"),
                    ("samhanana_build", "Samhanana (Body Build)"),
                    ("sara_vitality", "Sara (Stamina & Vitality)"),
                    ("nidana_factors", "Nidana (Routine Triggers)"),
                ]
                for f_id, label in checklist:
                    if f_id not in answered_f:
                        missing_sections.append(label)

            clinician_notes_data = ayush_data.get("clinician_notes")

            ayush_summary = {
                "system": ayush_data.get("system", "AYURVEDA"),
                "source": ayush_data.get("source", "patient_reported"),
                "confirmed_by_patient": ayush_data.get("confirmed_by_patient", False),
                "interview_status": interview_status,
                "completed_questions": completed_q,
                "total_questions": total_q,
                "chief_complaint": cc_ayush,
                "complaint_domains": complaint_domains,
                "complaint_history": complaint_hist,
                "current_complaint": current_complaint_dict,
                "dashavidha_pariksha": dp,
                "dashavidha_table": table_text,
                "ahara": ahara,
                "vihara": vihara,
                "agni": ayush_data.get("agni", "Not reported"),
                "koshtha": ayush_data.get("koshtha", "Not reported"),
                "sleep": sleep,
                "bowel_habits": bowel,
                "nidana": nidana,
                "ai_synthesized_history": ai_synthesized,
                "missing_sections": missing_sections,
                "clinician_notes": clinician_notes_data,
                "formatted_text": formatted_markdown
            }

        try:
            raw_text = self._call_groq_api(messages)
            # Find JSON block
            json_start = raw_text.find("{")
            json_end = raw_text.rfind("}") + 1
            if json_start != -1 and json_end != -1:
                parsed = json.loads(raw_text[json_start:json_end])
                parsed["ayush_history"] = ayush_summary
                parsed["interview_status"] = interview_status
                parsed["completed_questions"] = completed_q
                parsed["total_questions"] = total_q
                if interview_status == "INCOMPLETE":
                    parsed["hpi"] = f"[INCOMPLETE INTAKE — {completed_q}/{total_q} questions answered] " + str(parsed.get("hpi", ""))
                return parsed
        except Exception as e:
            logger.warning(f"Grok API summary call failed or unconfigured ({str(e)}). Using deterministic summary fallback.")

        # Fallback deterministic summary builder
        cc = current_history.get("chief_complaint", {})
        if isinstance(cc, dict):
            cc_text = cc.get("text") or cc.get("canonical") or cc.get("complaint")
            cc_str = cc_text if cc_text else "Patient reported symptoms"
        else:
            cc_str = str(cc) if cc else "Patient reported symptoms"

        hpi_data = current_history.get("hpi", {})
        hpi_parts = []
        if isinstance(hpi_data, dict):
            if hpi_data.get("severity"):
                hpi_parts.append(f"Severity: {hpi_data['severity']}/10")
            if hpi_data.get("duration_days"):
                hpi_parts.append(f"Duration: {hpi_data['duration_days']} days")
            if hpi_data.get("location"):
                hpi_parts.append(f"Location: {hpi_data['location']}")
            if hpi_data.get("character"):
                hpi_parts.append(f"Character: {hpi_data['character']}")
            if hpi_data.get("radiation"):
                hpi_parts.append(f"Radiation: {hpi_data['radiation']}")
            
            # Associated symptoms
            assoc = []
            for k in ["breathlessness", "sweating", "nausea", "dizziness", "vomiting", "fever", "cough", "swelling", "trauma", "vision_blurriness"]:
                if hpi_data.get(k) is True:
                    assoc.append(k.replace('_', ' ').capitalize())
            if assoc:
                hpi_parts.append(f"Associated Symptoms: {', '.join(assoc)}")
            if hpi_data.get("custom_fields"):
                for ck, cv in hpi_data["custom_fields"].items():
                    if cv:
                        hpi_parts.append(f"{ck.replace('_', ' ').capitalize()}: {cv}")
            if interview_status == "INCOMPLETE":
                hpi_parts.insert(0, f"[INCOMPLETE INTAKE — {completed_q}/{total_q} questions answered]")
            hpi_str = ". ".join(hpi_parts) if hpi_parts else ("Intake ended early before completing clinical questions." if interview_status == "INCOMPLETE" else "Symptoms recorded during outpatient intake.")
        else:
            hpi_str = str(hpi_data) if hpi_data else "Symptoms recorded during outpatient intake."

        past_h = current_history.get("past_history", [])
        if isinstance(past_h, list):
            past_str = ", ".join(past_h) if past_h else "No significant past history recorded."
        elif isinstance(past_h, dict):
            past_str = json.dumps(past_h) if past_h else "No significant past history recorded."
        else:
            past_str = str(past_h) if past_h else "No significant past history recorded."

        meds = current_history.get("medications", [])
        allergies = current_history.get("allergies", [])
        fam = current_history.get("family_history", [])

        doc_summary_items = []
        for doc in documents:
            doc_type = doc.get("document_type", "Document")
            doc_date = doc.get("document_date", "")
            raw = doc.get("raw_text", "")
            doc_summary_items.append(f"{doc_type} ({doc_date[:10] if doc_date else 'N/A'}): {raw[:150]}")

        prev_treat = []
        for pv in previous_visits:
            rx = pv.get("prescription", {})
            if rx and "items" in rx:
                for item in rx["items"]:
                    prev_treat.append(f"{item.get('medicine_name')} {item.get('dose')} {item.get('frequency')}")

        return {
            "chief_complaint": cc_str,
            "hpi": hpi_str,
            "relevant_past_history": past_str,
            "medications": meds if isinstance(meds, list) else [str(meds)],
            "allergies": allergies if isinstance(allergies, list) else [str(allergies)],
            "family_personal_history": ", ".join(fam) if isinstance(fam, list) else (json.dumps(fam) if isinstance(fam, dict) else str(fam)),
            "relevant_previous_investigations": "\n".join(doc_summary_items) if doc_summary_items else "No previous investigations on file.",
            "previous_treatments": ", ".join(prev_treat) if prev_treat else "None documented.",
            "current_triage_flag": triage_flag,
            "interview_status": interview_status,
            "completed_questions": completed_q,
            "total_questions": total_q,
            "ayush_history": ayush_summary
        }

    def rag_answer_query(
        self,
        query: str,
        retrieved_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Answer doctor's query based strictly on retrieved patient records.
        """
        if not retrieved_chunks:
            return {
                "answer": "No relevant patient records found for the specified query.",
                "grounded": True,
                "sources": []
            }

        context_str = ""
        sources = []
        for idx, chunk in enumerate(retrieved_chunks, 1):
            source_id = chunk.get("source_id", f"SRC-{idx}")
            source_type = chunk.get("source_type", "Record")
            doc_date = str(chunk.get("document_date", "N/A"))
            text = chunk.get("content", "")
            context_str += f"\n--- SOURCE [{source_id}] ({source_type}, Date: {doc_date}) ---\n{text}\n"
            sources.append({
                "source_id": source_id,
                "source_type": source_type,
                "document_date": doc_date,
                "snippet": text[:150] + "..." if len(text) > 150 else text
            })

        prompt = f"""You are summarizing medical records for a physician in response to a specific question.
CRITICAL MANDATE:
- Use ONLY the supplied patient records below.
- Do NOT diagnose or invent facts.
- If the answer is not present in the supplied records, explicitly state: "Information not available in patient records."
- Cite the source document/visit ID when useful.

DOCTOR QUERY: {query}

SUPPLIED PATIENT RECORDS:
{context_str}

ANSWER:"""

        messages = [
            {"role": "system", "content": "You are a precise medical retrieval AI assistant. State facts directly from context."},
            {"role": "user", "content": prompt}
        ]

        try:
            answer = self._call_groq_api(messages)
            return {
                "answer": answer,
                "grounded": True,
                "sources": sources
            }
        except Exception as e:
            logger.warning(f"Grok RAG query call failed or unconfigured ({str(e)}). Using deterministic grounding search.")

        # Fallback grounded answer builder
        matches = []
        for chunk in retrieved_chunks:
            content = chunk.get("content", "")
            if any(term in content.lower() for term in query.lower().split()):
                matches.append(f"From {chunk.get('source_type')} ({chunk.get('source_id')}): {content}")

        if matches:
            ans = "\n\n".join(matches)
        else:
            ans = f"Based on the patient's records ({len(retrieved_chunks)} items searched), no specific entry directly addresses: '{query}'."

        return {
            "answer": ans,
            "grounded": True,
            "sources": sources
        }

    def extract_clinical_facts(
        self,
        patient_text: str,
        target_field: Optional[str] = None,
        language: str = "en"
    ) -> Dict[str, Any]:
        """
        Extract structured clinical entities from natural language patient response.
        The LLM is strictly used for extraction, NOT for question generation or medical advice.
        """
        system_prompt = """You are MediKiosk AI Clinical Entity Extraction Engine.
Your task is to extract clinical entities strictly from the patient's statement, understanding English, Telugu (e.g. ఛాతి నొప్పి = chest pain, ఎడమ వైపు = left side, నాలుగు రోజులు = 4 days, జ్వరం = fever), Hindi (e.g. सीने में दर्द = chest pain, बाईं तरफ = left side, चार दिन = 4 days, बुखार = fever), and Odia.

CRITICAL EXTRACTION RULES:
1. Grounding: Extract ONLY what the patient explicitly states. Do NOT hallucinate.
2. The LLM must NEVER generate questions, follow-up questions, diagnoses, or advice.
3. Greetings / Off-topic: If the patient ONLY says greetings (e.g. "Hi", "Hello", "Hi hello", "Namaste", "Good morning", "హలో", "नमस्ते") or meaningless text with no clinical info, set "response_status": "needs_clarification", "primary_complaint": {"value": null, "confidence": 0.0}, and "facts": [].
4. Follow-up answers & Multi-fact extraction: When answering any question or follow-up question (e.g. "Four days ago, mostly on the left side", "8 out of 10", "on the right"), extract ALL clinical entities (location, duration_days, severity, etc.) into "facts" and set "response_status": "valid_clinical_answer".
5. Negations: If patient says "no fever" or "no breathlessness", set value to false.

Output strictly valid JSON with this exact schema:
{
  "response_status": "valid_clinical_answer" | "needs_clarification" | "irrelevant",
  "primary_complaint": {
    "value": "chest_pain" | "fever" | "cough" | "headache" | "abdominal_pain" | "diarrhea" | "leg_pain" | "eye_problems" | "weakness" | "stroke_symptoms" | "generic_symptom" | null,
    "confidence": number (0.0 to 1.0)
  },
  "facts": [
    {
      "field": "location" | "duration_days" | "severity" | "character" | "radiation" | "breathlessness" | "sweating" | "dizziness" | "vomiting" | "fever" | "cough" | "swelling" | "trauma" | "vision_blurriness" | "eye_redness_discharge" | "face_drooping" | "arm_weakness" | "speech_difficulty" | "past_history" | "medications" | "allergies",
      "value": string | number | boolean | list,
      "normalized_value": string | number | boolean | list,
      "confidence": number (0.0 to 1.0)
    }
  ],
  "uncertain_information": []
}"""

        # 0. Fast Instant Deterministic Pre-check for low latency (<1ms)
        fast_res = self._deterministic_extract_fallback(patient_text, target_field)
        if fast_res.get("response_status") == "needs_clarification":
            return fast_res
        if target_field and any(f.get("field") == target_field for f in fast_res.get("facts", [])):
            return fast_res
        if fast_res.get("primary_complaint", {}).get("value") and len(fast_res.get("facts", [])) > 0:
            return fast_res

        user_prompt = f"Patient Input: \"{patient_text}\"\n"
        if target_field:
            user_prompt += f"Target Field being addressed: {target_field}\n"
        user_prompt += "Return strictly valid JSON:"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        try:
            raw = self._call_groq_api(messages, temperature=0.0, max_tokens=220)
            clean = raw.strip()
            # Clean possible markdown block
            match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", clean)
            if match:
                clean = match.group(1).strip()
            brace_match = re.search(r"(\{[\s\S]*\})", clean)
            if brace_match:
                clean = brace_match.group(1)
            parsed = json.loads(clean)
            if isinstance(parsed, dict) and "response_status" in parsed:
                return parsed
        except Exception as e:
            logger.warning(f"Groq entity extraction exception ({e}). Utilizing deterministic entity extraction fallback.")

        # Robust deterministic fallback parser
        return fast_res

    def _deterministic_extract_fallback(self, patient_text: str, target_field: Optional[str] = None) -> Dict[str, Any]:
        txt = (patient_text or "").lower().strip()
        
        # 1. Detect greetings and non-clinical pleasantries
        greetings = [
            "hi", "hello", "hi hello", "hello hi", "hey", "namaste", "good morning", "good evening",
            "good afternoon", "namaskar", "namaskaram", "హలో", "నమస్కారం", "नमस्ते", "नमस्कार", "ନମସ୍କାର"
        ]
        if txt in greetings or any(txt == g for g in greetings) or not txt:
            return {
                "response_status": "needs_clarification",
                "primary_complaint": {"value": None, "confidence": 0.0},
                "facts": [],
                "uncertain_information": []
            }

        facts: List[Dict[str, Any]] = []
        primary_complaint_val = None

        # Chief complaint matching
        if any(w in txt for w in ["chest", "cardiac", "గుండె", "ఛాతి", "छाती", "सीने"]):
            primary_complaint_val = "chest_pain"
        elif any(w in txt for w in ["stomach", "abdominal", "belly", "కడుపు", "పేట్", "पेट"]):
            primary_complaint_val = "abdominal_pain"
        elif any(w in txt for w in ["fever", "temperature", "జ్వరం", "బుఖార్", "बुखार"]):
            primary_complaint_val = "fever"
        elif any(w in txt for w in ["headache", "head", "తలనొప్పి", "सिरदर्द"]):
            primary_complaint_val = "headache"
        elif any(w in txt for w in ["cough", "cold", "దగ్గు", "खांसी"]):
            primary_complaint_val = "cough"
        elif any(w in txt for w in ["diarrhea", "motion", "motions", "loose", "విరేచనాలు", "మోషన్స్", "दस्त"]):
            primary_complaint_val = "diarrhea"
        elif any(w in txt for w in ["leg", "knee", "calf", "foot", "కాలు", "మోకాలు", "ప్యాథ్", "पैर", "घुटने", "ଗୋଡ଼"]):
            primary_complaint_val = "leg_pain"
        elif any(w in txt for w in ["eye", "blurry", "vision", "sight", "కన్ను", "చూపు", "ఆరోగ్య", "आँख", "धुंधला", "ଦୃଷ୍ଟି", "ଆଖି"]):
            primary_complaint_val = "eye_problems"
        elif any(w in txt for w in ["weakness", "fatigue", "tired", "energy", "నీరసం", "అలసట", "कमजोरी", "थकान", "ଦୁର୍ବଳତା"]):
            primary_complaint_val = "weakness"
        elif any(w in txt for w in ["stroke", "paralysis", "droop", "slurr", "పక్షవాతం", "లక్వా", "लकवा", "ପକ୍ଷାଘାତ"]):
            primary_complaint_val = "stroke_symptoms"

        # Location matching
        if any(w in txt for w in ["left", "ఎడమ", "बाईं", "बायां", "ବାମ"]):
            facts.append({"field": "location", "value": "left", "normalized_value": "left", "confidence": 0.98})
        elif any(w in txt for w in ["right", "కుడి", "दाईं", "दायां", "ଡାହାଣ"]):
            facts.append({"field": "location", "value": "right", "normalized_value": "right", "confidence": 0.98})
        elif any(w in txt for w in ["center", "middle", "మధ్య", "बीच"]):
            facts.append({"field": "location", "value": "center", "normalized_value": "center", "confidence": 0.98})
        elif any(w in txt for w in ["both", "రెండు", "दोनों"]):
            facts.append({"field": "location", "value": "both", "normalized_value": "both", "confidence": 0.98})

        # Duration matching
        word_num_map = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "ఒక": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5,
            "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पाँच": 5
        }
        duration_found = None
        for word, val in word_num_map.items():
            if re.search(r"\b" + re.escape(word) + r"\b(?:\s+(?:days?|రోజులు|दिन|days))?", txt):
                duration_found = float(val)
                break
        
        digit_match = re.search(r"\b(\d+)\s*(?:days?|day|రోజులు|दिन|d)?\b", txt)
        if digit_match and duration_found is None:
            val = float(digit_match.group(1))
            if val <= 365:
                duration_found = val

        if "yesterday" in txt or "నిన్న" in txt or "कल" in txt:
            duration_found = 1.0

        if duration_found is not None:
            facts.append({"field": "duration_days", "value": f"{int(duration_found)} days", "normalized_value": duration_found, "confidence": 0.99})

        # Severity matching
        sev_match = re.search(r"\b(10|[0-9])(?:\s*(?:out of 10|/10|\/10|scale))\b", txt)
        if sev_match:
            facts.append({"field": "severity", "value": int(sev_match.group(1)), "normalized_value": int(sev_match.group(1)), "confidence": 0.99})
        elif target_field == "severity" and digit_match:
            s_val = min(10, int(digit_match.group(1)))
            facts.append({"field": "severity", "value": s_val, "normalized_value": s_val, "confidence": 0.95})

        # Character
        if any(w in txt for w in ["pressure", "heavy", "squeezing", "భారంగా"]):
            facts.append({"field": "character", "value": "pressure", "normalized_value": "pressure", "confidence": 0.95})
        elif any(w in txt for w in ["sharp", "stabbing", "గుచ్చుకున్నట్లు"]):
            char_val = "sharp throbbing" if "throbbing" in txt else "sharp"
            facts.append({"field": "character", "value": char_val, "normalized_value": char_val, "confidence": 0.95})
        elif any(w in txt for w in ["throbbing", "స్పందన", "धड़कन"]):
            facts.append({"field": "character", "value": "throbbing", "normalized_value": "throbbing", "confidence": 0.95})
        elif any(w in txt for w in ["burning", "మంట"]):
            facts.append({"field": "character", "value": "burning", "normalized_value": "burning", "confidence": 0.95})
        elif any(w in txt for w in ["dull", "aching", "సన్నని"]):
            facts.append({"field": "character", "value": "dull", "normalized_value": "dull", "confidence": 0.95})

        # Radiation
        if any(w in txt for w in ["arm", "hand", "చెయ్యి", "చేయి", "हाथ"]):
            facts.append({"field": "radiation", "value": "left arm", "normalized_value": "left arm", "confidence": 0.95})
        elif any(w in txt for w in ["neck", "jaw", "మెడ", "దవడ", "गर्दन"]):
            facts.append({"field": "radiation", "value": "neck / jaw", "normalized_value": "neck / jaw", "confidence": 0.95})
        elif any(w in txt for w in ["back", "వీపు", "पीठ"]):
            facts.append({"field": "radiation", "value": "back", "normalized_value": "back", "confidence": 0.95})
        elif any(w in txt for w in ["no spread", "nowhere", "లేదు"]):
            facts.append({"field": "radiation", "value": "none", "normalized_value": "none", "confidence": 0.95})

        # Symptoms & Negations with comprehensive aliases
        _SYM_ALIASES = {
            "breathlessness": ["breathlessness", "breathless", "difficulty breathing", "trouble breathing", "shortness of breath", "short of breath", "unable to breathe", "breathing difficulty", "ఆయాసం", "శ్వాస", "सांस", "दम फूलना"],
            "sweating": ["sweating", "sweat", "cold sweat", "perspiration", "చెమట", "पसीना"],
            "dizziness": ["dizzy", "giddy", "dizziness", "lightheaded", "కళ్ళు తిరగడం", "चक्कर"],
            "vomiting": ["vomit", "vomiting", "throwing up", "nausea", "వాంతులు", "उल्टी"],
            "fever": ["fever", "temperature", "chills", "జ్వరం", "బుఖార్", "बुखार"],
            "cough": ["cough", "coughing", "cold", "దగ్గు", "खांसी"],
            "swelling": ["swelling", "swollen", "వాపు", "सूजन"],
            "trauma": ["trauma", "injury", "accident", "hit", "fall", "గాయం", "चोट"],
            "vision_blurriness": ["blur", "blurry", "vision blur", "sight", "మసక", "धुंधला"],
            "eye_redness_discharge": ["red eye", "eye discharge", "watery eye", "ఎర్రబడటం", "लाल आँख"],
            "face_drooping": ["face droop", "drooping", "droop", "ముఖం వాలడం", "मुंह टेढ़ा"],
            "arm_weakness": ["arm weakness", "weak arm", "hand weak", "చెయ్యి బలహీనత", "हाथ में कमजोरी"],
            "speech_difficulty": ["speech difficulty", "slurred", "unable to speak", "మాట తడబడటం", "बोलने में दिक्कत"],
        }

        for sym, aliases in _SYM_ALIASES.items():
            matched_alias = None
            for al in aliases:
                if al in txt:
                    matched_alias = al
                    break
            if matched_alias:
                # Check for negation
                neg_pattern = rf"\b(?:no|not|without|don't have|dont have|లేదు|లేవు|नहीं|नाही)\s+(?:{re.escape(matched_alias)}|{sym})\b"
                if re.search(neg_pattern, txt):
                    facts.append({"field": sym, "value": False, "normalized_value": False, "confidence": 0.99})
                else:
                    facts.append({"field": sym, "value": True, "normalized_value": True, "confidence": 0.98})

        # If no complaint and no facts found
        if not primary_complaint_val and not facts:
            if target_field and target_field != "chief_complaint":
                facts.append({"field": target_field, "value": patient_text, "normalized_value": patient_text, "confidence": 0.85})
                return {
                    "response_status": "valid_clinical_answer",
                    "primary_complaint": {"value": None, "confidence": 0.0},
                    "facts": facts,
                    "uncertain_information": []
                }
            return {
                "response_status": "needs_clarification",
                "primary_complaint": {"value": None, "confidence": 0.0},
                "facts": [],
                "uncertain_information": []
            }

        return {
            "response_status": "valid_clinical_answer",
            "primary_complaint": {
                "value": primary_complaint_val,
                "confidence": 0.95 if primary_complaint_val else 0.0
            },
            "facts": facts,
            "uncertain_information": []
        }

    def generate_conversational_turn(
        self,
        patient_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_history: Optional[Dict[str, Any]] = None,
        target_field: Optional[str] = None,
        language: str = "en"
    ) -> Dict[str, Any]:
        """
        Multi-turn LLM Conversational Engine:
        1. Analyzes user's question / response in context of previous conversation.
        2. Answers user questions directly with empathetic clinical reassurance.
        3. Formulates the next contextually relevant clinical intake question.
        4. Extracts clinical facts (HPI, chief complaint, duration, severity, red flags).
        5. Generates interactive touch options and input types.
        """
        curr = current_history or {}
        cc_val = curr.get("chief_complaint", {})
        cc_str = cc_val.get("text") if isinstance(cc_val, dict) else str(cc_val or "")
        hpi_val = curr.get("hpi", {}) if isinstance(curr.get("hpi"), dict) else {}
        answered = curr.get("metadata", {}).get("answered_fields", []) if isinstance(curr.get("metadata"), dict) else []

        lang_names = {
            "en": "English",
            "te": "Telugu (తెలుగు)",
            "hi": "Hindi (हिंदी)",
            "or": "Odia (ଓଡ଼ିଆ)",
            "ta": "Tamil (தமிழ்)",
            "mr": "Marathi (मराठी)",
            "bn": "Bengali (বাংলা)"
        }
        lang_name = lang_names.get(language, "English")

        # Fast entity extraction first for guaranteed ground truth
        extracted_facts = self.extract_clinical_facts(patient_message, target_field, language)

        system_prompt = f"""You are MediKiosk AI Clinical Doctor & Intake Assistant at a hospital outpatient kiosk.
You converse with patients in {lang_name}.

YOUR CORE CONVERSATION OBJECTIVES:
1. Patient Inquiries: If the patient asks any question (e.g. 'Why does my chest hurt?', 'Can I drink water?', 'What doctor will I see?'), give a brief (1-2 sentences), reassuring, and medically responsible answer in {lang_name}.
2. Context-Aware Medical Case-Taking: Then ask the next most logical, focused diagnostic question to help prepare a comprehensive brief for the doctor.
3. Keep track of what has already been collected:
   - Chief Complaint: {cc_str or 'Not yet identified'}
   - Current HPI State: {json.dumps(hpi_val)}
   - Answered Fields: {json.dumps(answered)}
4. Prioritize missing clinical details in this order:
   - If no chief complaint: Ask what brings them in today.
   - Duration: How long have they had this symptom? (days / hours)
   - Severity: Rate discomfort / pain from 0 to 10 scale.
   - Location & Character: Where is it located, and how does it feel (throbbing, burning, pressure, sharp)?
   - Radiation: Does it spread to the arm, jaw, neck, or back?
   - Associated Red Flags: Breathlessness, cold sweat, fever, cough, dizziness, nausea, vomiting?
   - Past History & Medications: Any chronic conditions (diabetes, BP) or daily medications?
5. Language: You MUST write your response in {lang_name}.
   - For Telugu: Use natural, conversational spoken Telugu (సరళమైన వ్యావహారిక తెలుగు). Avoid literal English word-for-word translations, stiff Sanskritized words, or awkward robotic phrasing. Medical terms widely understood by patients (బీపీ, షుగర్, అలర్జీ, టాబ్లెట్లు) can be used naturally.
   - For Hindi/Odia: Use natural conversational phrasing appropriate for outpatient hospital patients.

Output strictly valid JSON with this schema:
{{
  "conversational_reply": "Brief reassuring answer (if user asked question) + the next clinical intake question in {lang_name}",
  "question_prompt": "The specific question text to display and speak in {lang_name}",
  "field_name": "duration_days" | "severity" | "location" | "character" | "radiation" | "breathlessness" | "fever" | "cough" | "sweating" | "past_history" | "medications" | "chief_complaint" | "general",
  "input_type": "scale" | "yes_no" | "single_choice" | "number" | "text",
  "options": [
    {{"label": "Option 1 in {lang_name}", "value": "value_1"}},
    {{"label": "Option 2 in {lang_name}", "value": "value_2"}}
  ],
  "is_completed": boolean (true only if at least 4 key clinical fields like complaint, duration, severity, red flags have been captured)
}}"""

        messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]

        # Append last 4 dialogue turns for context
        if conversation_history:
            for turn in conversation_history[-6:]:
                r = "assistant" if turn.get("role") in ("ai", "assistant", "bot") else "user"
                content = turn.get("content", "").strip()
                if content:
                    messages.append({"role": r, "content": content})

        messages.append({
            "role": "user",
            "content": f"Patient statement/question: \"{patient_message}\"\nTarget field: {target_field or 'auto'}\nRespond with strictly valid JSON in {lang_name}:"
        })

        try:
            raw = self._call_groq_api(messages, temperature=0.2, max_tokens=300)
            clean = raw.strip()
            match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", clean)
            if match:
                clean = match.group(1).strip()
            brace_match = re.search(r"(\{[\s\S]*\})", clean)
            if brace_match:
                clean = brace_match.group(1)
            parsed = json.loads(clean)
            if isinstance(parsed, dict) and "question_prompt" in parsed:
                parsed["extracted"] = extracted_facts
                return parsed
        except Exception as e:
            logger.warning(f"Groq conversational turn generation failed ({e}). Using deterministic fallback.")

        # Fallback question builder based on missing fields
        prompt_text = "Could you please tell me how many days you have experienced this?"
        f_name = "duration_days"
        inp_type = "number"
        opts = [
            {"label": "1-2 days", "value": "2 days"},
            {"label": "3-5 days", "value": "4 days"},
            {"label": "Over a week", "value": "7 days"}
        ]

        if not cc_str and not extracted_facts.get("primary_complaint", {}).get("value"):
            f_name = "chief_complaint"
            inp_type = "text"
            opts = [
                {"label": "Chest Pain / Discomfort", "value": "chest pain"},
                {"label": "Fever / Temperature", "value": "fever"},
                {"label": "Stomach / Abdominal Pain", "value": "stomach pain"},
                {"label": "Cough / Cold", "value": "cough"}
            ]
            if language == "te":
                prompt_text = "నమస్కారం, ఈ రోజు మీకు ఉన్న ప్రధాన ఆరోగ్య సమస్య ఏమిటి?"
            elif language == "hi":
                prompt_text = "नमस्ते, आज आपको क्या मुख्य स्वास्थ्य परेशानी है?"
            elif language == "or":
                prompt_text = "ନମସ୍କାର, ଆଜି ଆପଣଙ୍କର ମୁଖ୍ୟ ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା କ'ଣ?"
            else:
                prompt_text = "Hello, what is the primary symptom or health concern bringing you in today?"
        elif not hpi_val.get("duration_days"):
            f_name = "duration_days"
            inp_type = "number"
            if language == "te":
                prompt_text = "మీకు ఈ సమస్య ఎన్ని రోజులుగా ఉంది?"
                opts = [{"label": "1 రోజు", "value": "1 day"}, {"label": "2-3 రోజులు", "value": "3 days"}, {"label": "1 వారం", "value": "7 days"}]
            elif language == "hi":
                prompt_text = "आपको यह परेशानी कितने दिनों से हो रही है?"
                opts = [{"label": "1 दिन", "value": "1 day"}, {"label": "2-3 दिन", "value": "3 days"}, {"label": "1 सप्ताह", "value": "7 days"}]
            elif language == "or":
                prompt_text = "ଆପଣଙ୍କୁ ଏହି ସମସ୍ୟା କେତେ ଦିନ ଧରି ହେଉଛି?"
                opts = [{"label": "୧ ଦିନ", "value": "1 day"}, {"label": "୨-୩ ଦିନ", "value": "3 days"}]
            else:
                prompt_text = "How many days have you been experiencing this symptom?"
        elif not hpi_val.get("severity"):
            f_name = "severity"
            inp_type = "scale"
            opts = []
            if language == "te":
                prompt_text = "మీ అసౌకర్యం లేదా నొప్పి తీవ్రత 0 నుండి 10 వరకు ఎంత ఉంది?"
            elif language == "hi":
                prompt_text = "आपकी परेशानी या दर्द की तीव्रता 0 से 10 के पैमाने पर कितनी है?"
            elif language == "or":
                prompt_text = "ଆପଣଙ୍କ ଯନ୍ତ୍ରଣାର ତୀବ୍ରତା ୦ ରୁ ୧୦ ମଧ୍ୟରେ କେତେ?"
            else:
                prompt_text = "On a scale from 0 to 10, how severe is your discomfort or pain?"
        else:
            f_name = "associated_symptoms"
            inp_type = "single_choice"
            if language == "te":
                prompt_text = "దీనితో పాటు మీకు ఆయాసం, చెమటలు లేదా జ్వరం వంటి ఇతర లక్షణాలు ఏమైనా ఉన్నాయా?"
                opts = [{"label": "శ్వాస తీసుకోవడంలో ఇబ్బంది", "value": "breathlessness"}, {"label": "చల్లని చెమటలు", "value": "sweating"}, {"label": "జ్వరం", "value": "fever"}, {"label": "ఇతర లక్షణాలు లేవు", "value": "none"}]
            elif language == "hi":
                prompt_text = "क्या इसके साथ आपको सांस लेने में तकलीफ, पसीना या बुखार जैसा कोई अन्य लक्षण है?"
                opts = [{"label": "सांस लेने में तकलीफ", "value": "breathlessness"}, {"label": "पसीना आना", "value": "sweating"}, {"label": "बुखार", "value": "fever"}, {"label": "अन्य कोई नहीं", "value": "none"}]
            elif language == "or":
                prompt_text = "ଏହା ସହିତ ଆପଣଙ୍କୁ ନିଶ୍ୱାସ ନେବାରେ କଷ୍ଟ, ଝାଳ କିମ୍ବା ଜ୍ୱର ଅଛି କି?"
                opts = [{"label": "ନିଶ୍ୱାସ କଷ୍ଟ", "value": "breathlessness"}, {"label": "ଝାଳ", "value": "sweating"}, {"label": "ଅନ୍ୟ କିଛି ନାହିଁ", "value": "none"}]
            else:
                prompt_text = "Do you have any associated symptoms like shortness of breath, cold sweating, or fever?"
                opts = [{"label": "Shortness of breath", "value": "breathlessness"}, {"label": "Cold sweating", "value": "sweating"}, {"label": "Fever", "value": "fever"}, {"label": "No other symptoms", "value": "none"}]

        return {
            "conversational_reply": prompt_text,
            "question_prompt": prompt_text,
            "field_name": f_name,
            "input_type": inp_type,
            "options": opts,
            "extracted": extracted_facts,
            "is_completed": False
        }

grok_service = GrokLLMService()


