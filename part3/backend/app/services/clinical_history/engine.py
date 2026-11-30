import yaml
import re
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import datetime

# Valid interview_status values (state machine)
InterviewStatus = Literal[
    "NEW",
    "IDENTIFYING_COMPLAINT",
    "ACTIVE_INTAKE",
    "RED_FLAGGED",
    "COMPLETED",
    "INCOMPLETE",
    "ERROR"
]

# ── 1. Models ─────────────────────────────────────────────────────────────────

LanguageCode = Literal["en", "te", "hi", "or"]
QuestionType = Literal["yes_no", "single_choice", "multiple_choice", "scale", "number", "text"]
TriageFlag = Literal["GREEN", "YELLOW", "RED"]

class LocalizedText(BaseModel):
    en: str
    te: Optional[str] = None
    hi: Optional[str] = None
    or_: Optional[str] = Field(default=None, alias="or")

    def get_for_lang(self, lang: str) -> str:
        if lang in ("or", "od", "or_"):
            return self.or_ or self.en
        val = getattr(self, lang, None)
        return val or self.en

class OptionChoice(BaseModel):
    value: str
    label: LocalizedText

class QuestionDefinition(BaseModel):
    field_name: str
    question: LocalizedText
    input_type: QuestionType
    required: bool = True
    priority: int = 10
    options: List[OptionChoice] = Field(default_factory=list)
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    section: str = "hpi"

class QuestionPrompt(BaseModel):
    field_name: str
    prompt_text: str
    input_type: QuestionType
    options: List[Dict[str, str]] = Field(default_factory=list)
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    progress_current: int = 1
    progress_total: int = 10
    section: str = "hpi"

    @property
    def target_field(self) -> str:
        return self.field_name

class TriageResult(BaseModel):
    flag: TriageFlag = "GREEN"
    priority: bool = False
    reason_codes: List[str] = Field(default_factory=list)
    triggering_parameters: Dict[str, Any] = Field(default_factory=dict)
    evaluated_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    recommendation: str = "Proceed with routine clinical consultation."

class ChiefComplaint(BaseModel):
    text: Optional[str] = None
    canonical: Optional[str] = None

class HPIState(BaseModel):
    duration_days: Optional[float] = None
    location: Optional[str] = None
    severity: Optional[int] = None
    character: Optional[str] = None
    radiation: Optional[str] = None
    aggravating_factors: List[str] = Field(default_factory=list)
    relieving_factors: List[str] = Field(default_factory=list)
    breathlessness: Optional[bool] = None
    sweating: Optional[bool] = None
    nausea: Optional[bool] = None
    dizziness: Optional[bool] = None
    vomiting: Optional[bool] = None
    fever: Optional[bool] = None
    cough: Optional[bool] = None
    swelling: Optional[bool] = None
    trauma: Optional[bool] = None
    vision_blurriness: Optional[bool] = None
    eye_redness_discharge: Optional[bool] = None
    focal_weakness: Optional[str] = None
    face_drooping: Optional[bool] = None
    arm_weakness: Optional[bool] = None
    speech_difficulty: Optional[bool] = None
    onset_hours: Optional[float] = None
    # Extended Emergency Red-Flag Indicators
    hematemesis: Optional[bool] = None  # Vomiting blood
    melena: Optional[bool] = None       # Black / bloody stools
    rigid_abdomen: Optional[bool] = None # Abdominal wall rigidity / peritonism
    facial_swelling: Optional[bool] = None # Lip/tongue/facial swelling (anaphylaxis)
    altered_consciousness: Optional[bool] = None # Confusion, delirium, severe lethargy
    cyanosis: Optional[bool] = None     # Blue/grey lips or face, unable to speak full sentences
    custom_fields: Dict[str, Any] = Field(default_factory=dict)

# ── AYUSH & Traditional Medicine Models ──────────────────────────────────────

class ProvenanceValue(BaseModel):
    """
    Separates patient-reported, clinician-assessed, and AI-summarized clinical data.
    Guarantees AI never silently converts patient answers into clinician assessments.
    """
    patient_reported: Optional[str] = "Not reported"
    clinician_assessed: Optional[str] = None
    ai_summarized: Optional[str] = None

    def get_effective_value(self) -> str:
        """Returns clinician assessment if available, otherwise patient reported."""
        if self.clinician_assessed and self.clinician_assessed.strip():
            return self.clinician_assessed
        return self.patient_reported or "Not reported"

    def __str__(self) -> str:
        return self.get_effective_value()

class DashavidhaPariksha(BaseModel):
    """
    Ten-fold comprehensive Ayurvedic clinical examination parameters (Dashavidha Pariksha).
    Strictly patient-reported or clinician-assessed. NEVER hallucinated by AI.
    """
    prakriti: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    vikriti: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    sara: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    samhanana: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    pramana: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    satmya: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    sattva: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    ahara_shakti: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    vyayama_shakti: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    vaya: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))

    @field_validator(
        "prakriti", "vikriti", "sara", "samhanana", "pramana",
        "satmya", "sattva", "ahara_shakti", "vyayama_shakti", "vaya",
        mode="before"
    )
    @classmethod
    def coerce_provenance(cls, v: Any) -> Any:
        if isinstance(v, str):
            return {"patient_reported": v, "clinician_assessed": None, "ai_summarized": None}
        return v

class AharaDetails(BaseModel):
    diet_type: str = "Not reported"
    meal_regularity: str = "Not reported"
    appetite: str = "Not reported"
    food_preferences: List[str] = Field(default_factory=list)
    water_intake: str = "Not reported"

class ViharaDetails(BaseModel):
    physical_activity: str = "Not reported"
    daily_routine: str = "Not reported"
    work_nature: str = "Not reported"
    rest_pattern: str = "Not reported"

class SleepDetails(BaseModel):
    duration_hours: str = "Not reported"
    quality: str = "Not reported"
    daytime_sleep: str = "Not reported"

class BowelDetails(BaseModel):
    frequency: str = "Not reported"
    consistency: str = "Not reported"
    regularity: str = "Not reported"

class ClinicianNotes(BaseModel):
    """
    Doctor-entered assessment and notes for Ayurvedic OPD.
    Strictly physician-determined; AI does not fabricate or autonomously diagnose.
    """
    clinical_assessment: Optional[str] = None
    ayurvedic_assessment: Optional[str] = None
    provisional_diagnosis: Optional[str] = None
    differential_diagnosis: Optional[str] = None
    treatment_plan: Optional[str] = None
    advice: Optional[str] = None
    follow_up: Optional[str] = None
    additional_notes: Optional[str] = None
    assessed_by: Optional[str] = None
    assessed_at: Optional[str] = None

class AyushHistory(BaseModel):
    """
    Structured AYUSH / Ayurvedic Clinical History Container.
    Separates patient-reported findings from clinician assessment.
    """
    source: Literal["patient_reported", "clinician_assessed", "ai_summarized"] = "patient_reported"
    mode: Literal["AYUSH"] = "AYUSH"
    system: Literal["AYURVEDA", "YOGA_NATUROPATHY", "UNANI", "SIDDHA", "HOMOEOPATHY", "SOWA_RIGPA"] = "AYURVEDA"
    chief_complaint: str = "Not reported"
    dashavidha_pariksha: DashavidhaPariksha = Field(default_factory=DashavidhaPariksha)
    ahara: AharaDetails = Field(default_factory=AharaDetails)
    vihara: ViharaDetails = Field(default_factory=ViharaDetails)
    nidana: Dict[str, Any] = Field(default_factory=dict)
    agni: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    koshtha: ProvenanceValue = Field(default_factory=lambda: ProvenanceValue(patient_reported="Not reported"))
    sleep: SleepDetails = Field(default_factory=SleepDetails)
    bowel_habits: BowelDetails = Field(default_factory=BowelDetails)
    lifestyle: Dict[str, Any] = Field(default_factory=dict)
    complaint_domains: List[str] = Field(default_factory=list)
    complaint_history: Dict[str, Any] = Field(default_factory=dict)
    clinician_notes: ClinicianNotes = Field(default_factory=ClinicianNotes)
    confirmed_by_patient: bool = False
    confirmed_at: Optional[str] = None

    @field_validator("agni", "koshtha", mode="before")
    @classmethod
    def coerce_agni_koshtha(cls, v: Any) -> Any:
        if isinstance(v, str):
            return {"patient_reported": v, "clinician_assessed": None, "ai_summarized": None}
        return v

class ClinicalMetadata(BaseModel):
    completed: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    engine_version: str = "2.0"
    answered_fields: List[str] = Field(default_factory=list)
    # Explicit state machine field — single authoritative interview status
    interview_status: InterviewStatus = "NEW"
    # Track actual question IDs presented and answered (not DB fields)
    answered_questions: List[str] = Field(default_factory=list)
    completed_questions: int = 0
    total_questions: int = 0
    current_question: Optional[str] = None
    stopped_at: Optional[str] = None
    # SHA-256 of last processed (visit_id + message + target_field) for idempotency
    last_processed_hash: Optional[str] = None

class ClinicalHistoryJSON(BaseModel):
    patient_id: str
    visit_id: str
    language: str = "en"
    consultation_mode: Literal["MODERN", "AYUSH"] = "MODERN"
    ayush_system: Optional[str] = "AYURVEDA"
    chief_complaint: ChiefComplaint = Field(default_factory=ChiefComplaint)
    hpi: HPIState = Field(default_factory=HPIState)
    ayush: Optional[AyushHistory] = None
    past_history: List[str] = Field(default_factory=list)
    past_surgical_history: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    family_history: List[str] = Field(default_factory=list)
    personal_history: Dict[str, Any] = Field(default_factory=dict)
    review_of_systems: Dict[str, Any] = Field(default_factory=dict)
    triage: TriageResult = Field(default_factory=TriageResult)
    metadata: ClinicalMetadata = Field(default_factory=ClinicalMetadata)


# ── 2. Symptom Loader ─────────────────────────────────────────────────────────

# Search for YAML symptom configs across candidate directories
# (supports both Part 3's own config and Part 1's config/symptoms directory)
def _find_symptoms_dir() -> Path:
    """Return the first directory that contains *.yaml symptom files."""
    here = Path(__file__).resolve()
    # Find project root (directory containing part1, part3, etc.)
    root = here
    for parent in here.parents:
        if (parent / "part1" / "config" / "symptoms").exists() or (parent / "config" / "symptoms").exists():
            root = parent
            break

    candidates = [
        root / "part1" / "config" / "symptoms",
        root / "config" / "symptoms",
        root / "part3" / "config" / "symptoms",
        Path("part1") / "config" / "symptoms",
        Path("config") / "symptoms",
        here.parents[4] / "part1" / "config" / "symptoms",
    ]
    for c in candidates:
        if c.exists() and any(c.glob("*.yaml")):
            return c
    return root / "part1" / "config" / "symptoms"

SYMPTOMS_DIR = _find_symptoms_dir()

class SymptomLoader:
    _configs: Dict[str, dict] = {}

    @classmethod
    def load_all(cls) -> Dict[str, dict]:
        if cls._configs:
            return cls._configs

        if SYMPTOMS_DIR.exists():
            for yml in SYMPTOMS_DIR.glob("*.yaml"):
                try:
                    with open(yml, "r", encoding="utf-8") as f:
                        data = yaml.safe_load(f)
                        if data and "symptom" in data:
                            cls._configs[data["symptom"]] = data
                except Exception as e:
                    print(f"Error loading {yml}: {e}")
        return cls._configs

    @classmethod
    def match_symptom(cls, complaint_text: Optional[str]) -> str:
        if not complaint_text or not complaint_text.strip():
            return "general"

        t = complaint_text.lower().strip()
        configs = cls.load_all()

        if t in configs:
            return t

        for s_key, c_data in configs.items():
            canonicals = [c.lower() for c in c_data.get("canonical_names", [])]
            if t in canonicals or any(c in t for c in canonicals):
                return s_key

        if any(w in t for w in ["motion", "motions", "diarrhea", "loose", "విరేచనాలు", "మోషన్స్", "दस्त"]):
            return "diarrhea"
        if any(w in t for w in ["stomach", "abdominal", "belly", "కడుపు", "పేట్", "पेट"]):
            return "abdominal_pain"
        if any(w in t for w in ["chest", "cardiac", "గుండె", "ఛాతి", "छाती", "सीने"]):
            return "chest_pain"
        if any(w in t for w in ["fever", "temperature", "జ్వరం", "బుఖార్", "बुखार"]):
            return "fever"
        if any(w in t for w in ["headache", "head", "తలనొప్పి", "सिरदर्द"]):
            return "headache"
        if any(w in t for w in ["cough", "cold", "దగ్గు", "खांसी"]):
            return "cough"
        if any(w in t for w in ["leg", "knee", "calf", "foot", "కాలు", "మోకాలు", "ప్యాథ్", "पैर", "घुटने", "ଗୋଡ଼"]):
            return "leg_pain"
        if any(w in t for w in ["eye", "blurry", "vision", "sight", "కన్ను", "చూపు", "ఆరోగ్య", "आँख", "धुंधला", "ଦୃଷ୍ଟି", "ଆଖି"]):
            return "eye_problems"
        if any(w in t for w in ["weakness", "fatigue", "tired", "energy", "నీరసం", "అలసట", "कमजोरी", "थकान", "ଦୁର୍ବଳତା"]):
            return "weakness"
        if any(w in t for w in ["stroke", "paralysis", "droop", "slurr", "పక్షవాతం", "లక్వా", "लकवा", "ପକ୍ଷାଘାତ"]):
            return "stroke_symptoms"

        return "dynamic"

    @classmethod
    def get_questions_for_complaint(cls, complaint_text: Optional[str]) -> List[QuestionDefinition]:
        symptom_key = cls.match_symptom(complaint_text)
        configs = cls.load_all()

        if symptom_key == "dynamic" and complaint_text:
            return cls._build_dynamic_questionnaire(complaint_text)

        config = configs.get(symptom_key) or configs.get("general")
        q_list: List[QuestionDefinition] = []
        if not config:
            return q_list

        for q in config.get("questions", []):
            options = []
            for opt in q.get("options", []):
                options.append(OptionChoice(
                    value=str(opt["value"]),
                    label=LocalizedText(**opt["label"])
                ))
            q_list.append(QuestionDefinition(
                field_name=q["field_name"],
                question=LocalizedText(**q["question"]),
                input_type=q["input_type"],
                required=q.get("required", True),
                priority=q.get("priority", 10),
                options=options,
                min_val=q.get("min_val"),
                max_val=q.get("max_val"),
                section=q.get("section", "hpi")
            ))

        if symptom_key != "general":
            gen_cfg = configs.get("general_history")
            if gen_cfg:
                for gq in gen_cfg.get("questions", []):
                    options = []
                    for opt in gq.get("options", []):
                        options.append(OptionChoice(
                            value=str(opt["value"]),
                            label=LocalizedText(**opt["label"])
                        ))
                    q_list.append(QuestionDefinition(
                        field_name=gq["field_name"],
                        question=LocalizedText(**gq["question"]),
                        input_type=gq["input_type"],
                        required=gq.get("required", False),
                        priority=gq.get("priority", 20),
                        options=options,
                        section=gq.get("section", "past_history")
                    ))

        q_list.sort(key=lambda x: x.priority)
        return q_list

    @classmethod
    def _build_dynamic_questionnaire(cls, complaint_text: str) -> List[QuestionDefinition]:
        return [
            QuestionDefinition(
                field_name="duration_days",
                section="hpi",
                priority=1,
                required=True,
                input_type="number",
                min_val=0,
                max_val=365,
                question=LocalizedText(
                    en=f"How many days have you had this {complaint_text}?",
                    te=f"మీకు ఈ సమస్య ({complaint_text}) ఎన్ని రోజులుగా ఉంది?",
                    hi=f"आपको यह परेशानी ({complaint_text}) कितने दिनों से है?",
                    or_=f"ଆପଣଙ୍କୁ ଏହି ସମସ୍ୟା ({complaint_text}) କେତେ ଦିନ ଧରି ହେଉଛି?"
                )
            ),
            QuestionDefinition(
                field_name="severity",
                section="hpi",
                priority=2,
                required=True,
                input_type="scale",
                min_val=0,
                max_val=10,
                question=LocalizedText(
                    en=f"How severe is your {complaint_text} on a scale from 0 to 10?",
                    te=f"మీ సమస్య తీవ్రత 0 నుండి 10 వరకు ఎంత ఉంది?",
                    hi=f"आपकी परेशानी की तीव्रता 0 से 10 के पैमाने पर कितनी है?",
                    or_=f"ଆପଣଙ୍କ ସମସ୍ୟାର ତୀବ୍ରତା ୦ ରୁ ୧୦ ମଧ୍ୟରେ କେତେ?"
                )
            ),
            QuestionDefinition(
                field_name="fever",
                section="hpi",
                priority=3,
                required=True,
                input_type="yes_no",
                question=LocalizedText(
                    en="Do you have fever accompanying this problem?",
                    te=f"ఈ సమస్యతో పాటు మీకు జ్వరం ఉందా?",
                    hi=f"क्या इसके साथ बुखार भी है?",
                    or_=f"ଏହି ସମସ୍ୟା ସହିତ ଜ୍ୱର ଅଛି କି?"
                ),
                options=[
                    OptionChoice(value="true", label=LocalizedText(en="YES", te="అవును (Yes)", hi="हाँ (Yes)", or_="ହଁ")),
                    OptionChoice(value="false", label=LocalizedText(en="NO", te="లేదు (No)", hi="नहीं (No)", or_="ନାହିଁ"))
                ]
            ),
            QuestionDefinition(
                field_name="breathlessness",
                section="hpi",
                priority=4,
                required=True,
                input_type="yes_no",
                question=LocalizedText(
                    en="Are you experiencing any difficulty in breathing or chest tightness?",
                    te="మీకు శ్వాస తీసుకోవడంలో ఇబ్బంది లేదా ఆయాసం ఉందా?",
                    hi="क्या आपको सांस लेने में कोई तकलीफ है?",
                    or_="ଆପଣଙ୍କୁ ନିଶ୍ୱାସ ନେବାରେ କଷ୍ଟ ହେଉଛି କି?"
                ),
                options=[
                    OptionChoice(value="true", label=LocalizedText(en="YES", te="అవును (Yes)", hi="हाँ (Yes)", or_="ହଁ")),
                    OptionChoice(value="false", label=LocalizedText(en="NO", te="లేదు (No)", hi="नहीं (No)", or_="ନାହିଁ"))
                ]
            )
        ]


# ── 3. Red Flag Rule Engine ────────────────────────────────────────────────────

# Canonical complaint categories recognized by RedFlagRuleEngine
_CANONICAL_CHEST = frozenset(["chest_pain", "chest pain", "cardiac"])
_CANONICAL_FEVER = frozenset(["fever", "high fever"])
_CANONICAL_EYE   = frozenset(["eye_problems", "eye problems", "eye"])
_CANONICAL_STROKE = frozenset(["stroke_symptoms", "stroke symptoms", "stroke"])


class RedFlagRuleEngine:
    @staticmethod
    def evaluate(
        chief_complaint: str,
        hpi: HPIState,
        past_history: List[str] = None,
        canonical_complaint: Optional[str] = None,
    ) -> TriageResult:
        """
        Deterministic red-flag evaluation.

        Parameters
        ----------
        chief_complaint : str
            Raw complaint text (kept for fallback substring matching).
        hpi : HPIState
            Structured symptom facts extracted by the LLM.
        past_history : list, optional
            Past medical history entries.
        canonical_complaint : str, optional
            Normalized canonical complaint (e.g. "chest_pain", "fever").
            When provided, used for routing instead of raw substring matching.
            This is the PREFERRED routing mechanism — multilingual synonyms
            are resolved by the LLM extraction step, not here.
        """
        # ── Routing: canonical first, substring fallback ─────────────────────
        canon = (canonical_complaint or "").lower().strip()
        raw = (chief_complaint or "").lower()

        is_chest  = canon in _CANONICAL_CHEST  or (not canon and any(
            w in raw for w in ["chest", "cardiac", "గుండె", "ఛాతి", "छाती", "सीने"]))
        is_fever  = canon in _CANONICAL_FEVER   or (not canon and any(
            w in raw for w in ["fever", "జ్వరం", "బుఖార్", "बुखार", "temperature"]))
        is_eye    = canon in _CANONICAL_EYE     or (not canon and any(
            w in raw for w in ["eye", "కన్ను", "आँख", "vision", "blurry", "sight"]))
        is_stroke = canon in _CANONICAL_STROKE  or (not canon and any(
            w in raw for w in ["stroke", "paralysis", "droop", "slurr", "పక్షవాతం", "లక్వా", "लकवा"]))
        is_abdo   = any(w in canon or w in raw for w in ["abdom", "stomach", "belly", "కడుపు", "पेट", "ପେଟ"])
        is_allergy = any(w in canon or w in raw for w in ["allerg", "anaphylax", "దద్దుర్లు", "एलर्जी", "ଆଲର୍ଜି"])

        reasons: List[str] = []
        triggering: Dict[str, Any] = {}

        # 1. Acute Neurological / Stroke Protocol (FAST)
        #    Triggered regardless of complaint category — FAST signs are universal
        if hpi.face_drooping is True or hpi.arm_weakness is True or hpi.speech_difficulty is True:
            reasons.append("ACUTE_STROKE_FAST_CRITERIA_MET")
            triggering["face_drooping"] = hpi.face_drooping
            triggering["arm_weakness"] = hpi.arm_weakness
            triggering["speech_difficulty"] = hpi.speech_difficulty

        # 2. Chest pain / Cardiac red flags
        if is_chest:
            if hpi.breathlessness is True:
                reasons.append("CHEST_PAIN_WITH_BREATHLESSNESS")
                triggering["chief_complaint"] = chief_complaint
                triggering["breathlessness"] = True

            if (hpi.severity is not None and hpi.severity >= 7) and (
                hpi.sweating is True or (hpi.radiation and "arm" in str(hpi.radiation).lower())
            ):
                reasons.append("SEVERE_CHEST_PAIN_WITH_AUTONOMIC_FEATURES")
                triggering["severity"] = hpi.severity
                triggering["sweating"] = hpi.sweating
                triggering["radiation"] = hpi.radiation

            if hpi.dizziness is True:
                reasons.append("CHEST_PAIN_WITH_SYNCOPE_DIZZINESS")
                triggering["dizziness"] = True

        # 3. Respiratory distress with fever or Acute Respiratory Failure
        if is_fever and hpi.breathlessness is True:
            reasons.append("FEVER_WITH_RESPIRATORY_DISTRESS")
            triggering["fever"] = True
            triggering["breathlessness"] = True

        # 4. Acute Respiratory Distress / Cyanosis / Inability to breathe
        if hpi.cyanosis is True or (hpi.breathlessness is True and hpi.severity is not None and hpi.severity >= 8):
            reasons.append("ACUTE_RESPIRATORY_DISTRESS_CYANOSIS")
            triggering["cyanosis"] = hpi.cyanosis
            triggering["breathlessness"] = hpi.breathlessness

        # 5. Sudden acute vision loss
        if is_eye and hpi.vision_blurriness is True:
            reasons.append("ACUTE_VISION_LOSS_RED_FLAG")
            triggering["vision_blurriness"] = True

        # 6. Abdominal Emergencies (Hematemesis, Melena, Rigidity, or Peritonism)
        if (is_abdo or hpi.vomiting is True or hpi.hematemesis is True or hpi.melena is True or hpi.rigid_abdomen is True):
            if hpi.hematemesis is True or any(w in raw for w in ["vomit blood", "blood in vomit", "రక్తం వాంతి", "खून की उल्टी", "ବାନ୍ତିରେ ରକ୍ତ"]):
                reasons.append("ABDOMINAL_EMERGENCY_HEMATEMESIS")
                triggering["hematemesis"] = True
            if hpi.melena is True or any(w in raw for w in ["black stool", "blood in stool", "నల్లని మలం", "काले दस्त", "କଳା ଝାଡ଼ା"]):
                reasons.append("ABDOMINAL_EMERGENCY_MELENA")
                triggering["melena"] = True
            if hpi.rigid_abdomen is True or ((hpi.severity is not None and hpi.severity >= 8) and hpi.vomiting is True and (hpi.fever is True or hpi.dizziness is True)):
                reasons.append("ACUTE_SURGICAL_ABDOMEN_SUSPECTED")
                triggering["rigid_abdomen"] = hpi.rigid_abdomen
                triggering["severity"] = hpi.severity

        # 7. Severe Allergic Emergency / Anaphylaxis (Breathing Difficulty + Facial/Tongue Swelling)
        if hpi.facial_swelling is True or any(w in raw for w in ["face swell", "lip swell", "tongue swell", "throat swell", "ముఖం వాపు", "चेहरे पर सूजन"]):
            if hpi.breathlessness is True or is_allergy:
                reasons.append("ANAPHYLAXIS_AIRWAY_EMERGENCY")
                triggering["facial_swelling"] = True
                triggering["breathlessness"] = hpi.breathlessness

        # 8. Sepsis / Severe Infection with Altered Consciousness
        if (is_fever or hpi.fever is True) and (hpi.altered_consciousness is True or any(w in raw for w in ["confusion", "unconscious", "faint", "delirious", "స్పృహ", "बेहोश", "ଅଚେତ"])):
            reasons.append("SEVERE_INFECTION_SEPSIS_WARNING")
            triggering["fever"] = True
            triggering["altered_consciousness"] = True

        if reasons:
            return TriageResult(
                flag="RED",
                priority=True,
                reason_codes=reasons,
                triggering_parameters=triggering,
                evaluated_at=datetime.now().isoformat(),
                recommendation=(
                    "Priority clinical attention required. "
                    "Alert triage nursing and emergency staff immediately."
                ),
            )

        if hpi.severity is not None and hpi.severity >= 8:
            return TriageResult(
                flag="YELLOW",
                priority=False,
                reason_codes=["SEVERE_PAIN_REQUIRING_PROMPT_EVALUATION"],
                triggering_parameters={"severity": hpi.severity},
                evaluated_at=datetime.now().isoformat(),
                recommendation="Priority queuing recommended for prompt clinical assessment.",
            )

        return TriageResult(
            flag="GREEN",
            priority=False,
            reason_codes=[],
            triggering_parameters={},
            evaluated_at=datetime.now().isoformat(),
            recommendation="Proceed with standard clinical consultation workflow.",
        )


# ── 4. Clinical Question Engine (Deterministic Selection) ──────────────────────

class ClinicalQuestionEngine:
    @classmethod
    def get_next_question(
        cls,
        history: ClinicalHistoryJSON,
        max_questions: int = 12
    ) -> Tuple[Optional[QuestionPrompt], bool]:
        # 1. Red-Flag safety check
        triage = RedFlagRuleEngine.evaluate(
            chief_complaint=history.chief_complaint.canonical or history.chief_complaint.text or "",
            hpi=history.hpi,
            past_history=history.past_history
        )
        history.triage = triage
        if triage.flag == "RED" and triage.priority:
            return None, True

        # 2. Check Chief Complaint (First default question if missing)
        complaint_text = history.chief_complaint.text
        if not complaint_text or not complaint_text.strip():
            general_questions = SymptomLoader.get_questions_for_complaint("general")
            if general_questions:
                q0 = general_questions[0]
                lang: str = history.language or "en"
                prompt_text = q0.question.get_for_lang(lang)
                return QuestionPrompt(
                    field_name=q0.field_name,
                    prompt_text=prompt_text,
                    input_type=q0.input_type,
                    options=[],
                    progress_current=1,
                    progress_total=6,
                    section="chief_complaint"
                ), False

        # 3. Load Predefined Question Configuration for matched complaint
        question_defs = SymptomLoader.get_questions_for_complaint(complaint_text)

        known_hpi = history.hpi.model_dump(exclude={"custom_fields"})
        known_hpi.update(history.hpi.custom_fields)
        answered_fields = set(history.metadata.answered_fields)

        missing_questions: List[QuestionDefinition] = []
        for q in question_defs:
            field = q.field_name
            section = q.section

            # Skip if explicitly marked answered or already populated
            if field in answered_fields:
                continue

            val = None
            if section == "hpi":
                val = known_hpi.get(field)
            elif section == "past_history":
                val = history.past_history if len(history.past_history) > 0 else None
            elif section == "allergies":
                val = history.allergies if len(history.allergies) > 0 else None
            elif section == "medications":
                val = history.medications if len(history.medications) > 0 else None

            if val is None:
                missing_questions.append(q)

        if not missing_questions:
            return None, True

        # Prioritize required missing fields
        missing_required = [q for q in missing_questions if q.required]
        next_q_def = missing_required[0] if missing_required else missing_questions[0]

        lang: str = history.language or "en"
        prompt_text = next_q_def.question.get_for_lang(lang)

        rendered_options = []
        for opt in next_q_def.options:
            opt_label = opt.label.get_for_lang(lang)
            rendered_options.append({
                "value": opt.value,
                "label": opt_label
            })

        total_q_count = len(question_defs)
        answered_count = total_q_count - len(missing_questions)

        prompt = QuestionPrompt(
            field_name=next_q_def.field_name,
            prompt_text=prompt_text,
            input_type=next_q_def.input_type,
            options=rendered_options,
            min_val=next_q_def.min_val,
            max_val=next_q_def.max_val,
            progress_current=min(total_q_count, answered_count + 1),
            progress_total=max(1, total_q_count),
            section=next_q_def.section
        )

        return prompt, False


# ── 5. Session Coordinator & LLM Entity Extraction ────────────────────────────

class RealHistoryEngine:
    _active_sessions: Dict[str, ClinicalHistoryJSON] = {}

    @classmethod
    def start_session(
        cls,
        patient_id: str,
        visit_id: str,
        language: str = "en",
        initial_complaint: Optional[str] = None
    ) -> Tuple[ClinicalHistoryJSON, Optional[QuestionPrompt]]:
        history = ClinicalHistoryJSON(
            patient_id=patient_id,
            visit_id=visit_id,
            language=language or "en",
            chief_complaint=ChiefComplaint(
                text=initial_complaint,
                canonical=initial_complaint.lower() if initial_complaint else None
            ),
            metadata=ClinicalMetadata(completed=False)
        )
        if initial_complaint:
            history.metadata.interview_status = "IDENTIFYING_COMPLAINT"
            history.metadata.answered_questions = ["chief_complaint"]
            history.metadata.completed_questions = 1
            history.triage = RedFlagRuleEngine.evaluate(
                chief_complaint=history.chief_complaint.canonical or "",
                hpi=history.hpi,
                past_history=history.past_history,
                canonical_complaint=history.chief_complaint.canonical,
            )
        cls._active_sessions[visit_id] = history
        prompt, is_comp = ClinicalQuestionEngine.get_next_question(history)
        if prompt:
            history.metadata.current_question = prompt.field_name
        if is_comp or (history.triage.flag == "RED" and history.triage.priority):
            history.metadata.completed = True
            history.metadata.interview_status = (
                "RED_FLAGGED" if history.triage.flag == "RED" else "COMPLETED"
            )
        return history, prompt

    @classmethod
    def get_session(cls, visit_id: str) -> Optional[ClinicalHistoryJSON]:
        if visit_id in cls._active_sessions:
            return cls._active_sessions[visit_id]
        try:
            from app.database import SessionLocal
            from app import models
            with SessionLocal() as db:
                ch = db.query(models.ClinicalHistory).filter(models.ClinicalHistory.visit_id == visit_id).first()
                if ch and ch.history_json:
                    hist = ClinicalHistoryJSON(**ch.history_json)
                    cls._active_sessions[visit_id] = hist
                    return hist
        except Exception:
            pass
        return None

    @classmethod
    def process_message(
        cls,
        visit_id: str,
        patient_message: str,
        target_field: Optional[str] = None,
        is_touch_input: bool = False,
        touch_value: Optional[str] = None,
        language: str = "en",
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Tuple[ClinicalHistoryJSON, Optional[QuestionPrompt], bool, str]:
        """
        Processes patient natural language answer / question:
        1. Calls LLM Conversational Engine to answer any user inquiries and generate context-aware questions.
        2. Merges multi-fact extraction into structured clinical state.
        3. Evaluates real-time red-flag triage.
        4. Returns updated state, conversational next question prompt, and options.
        """
        from app.services.llm_service import grok_service

        history = cls.get_session(visit_id)
        if not history:
            history, _ = cls.start_session(patient_id="PAT-000001", visit_id=visit_id, language=language)

        if language:
            history.language = language

        # ── Duplicate-submission idempotency guard ─────────────────────────
        submission_hash = hashlib.sha256(
            f"{visit_id}|{patient_message}|{target_field or ''}".encode("utf-8")
        ).hexdigest()
        if history.metadata.last_processed_hash == submission_hash:
            prompt, is_comp = ClinicalQuestionEngine.get_next_question(history)
            return history, prompt, history.metadata.completed, "duplicate_skipped"
        history.metadata.last_processed_hash = submission_hash

        # ── Transition to IDENTIFYING_COMPLAINT if still NEW ──────────────
        if history.metadata.interview_status == "NEW":
            history.metadata.interview_status = "IDENTIFYING_COMPLAINT"

        # 1. Multi-turn Conversational Turn & Entity Extraction
        llm_turn: Dict[str, Any] = {}
        if not is_touch_input and not touch_value:
            try:
                llm_turn = grok_service.generate_conversational_turn(
                    patient_message=patient_message,
                    conversation_history=conversation_history,
                    current_history=history.model_dump(),
                    target_field=target_field,
                    language=language
                )
                extracted = llm_turn.get("extracted") or grok_service.extract_clinical_facts(
                    patient_text=patient_message,
                    target_field=target_field,
                    language=language
                )
            except Exception as e:
                extracted = grok_service.extract_clinical_facts(
                    patient_text=patient_message,
                    target_field=target_field,
                    language=language
                )
        else:
            extracted = {
                "response_status": "valid_clinical_answer",
                "primary_complaint": {"value": touch_value or patient_message, "confidence": 1.0} if (target_field in ("chief_complaint", None) and not history.chief_complaint.text) else {"value": None, "confidence": 0.0},
                "facts": [],
                "uncertain_information": []
            }
            if target_field:
                extracted["facts"].append({
                    "field": target_field,
                    "value": touch_value or patient_message,
                    "normalized_value": touch_value or patient_message,
                    "confidence": 1.0
                })

        response_status = extracted.get("response_status", "valid_clinical_answer")

        # Flatten extracted facts from list or top-level keys
        extracted_facts_map: Dict[str, Any] = {}
        if isinstance(extracted.get("facts"), list):
            for item in extracted["facts"]:
                if isinstance(item, dict) and "field" in item:
                    f_name = item["field"]
                    f_val = item.get("normalized_value", item.get("value"))
                    extracted_facts_map[f_name] = f_val
        for k, v in extracted.items():
            if k not in ("response_status", "primary_complaint", "facts", "uncertain_information") and v is not None:
                extracted_facts_map[k] = v

        # Extract primary complaint
        primary_complaint_obj = extracted.get("primary_complaint")
        extracted_cc = None
        if isinstance(primary_complaint_obj, dict):
            extracted_cc = primary_complaint_obj.get("value")
        elif isinstance(primary_complaint_obj, str):
            extracted_cc = primary_complaint_obj
        elif "chief_complaint" in extracted_facts_map:
            extracted_cc = extracted_facts_map["chief_complaint"]
        elif "chief_complaint" in extracted:
            extracted_cc = extracted["chief_complaint"]

        matched_from_raw = SymptomLoader.match_symptom(patient_message)
        if extracted_cc:
            matched_sym = SymptomLoader.match_symptom(str(extracted_cc))
            if matched_sym in ("general", "dynamic") and matched_from_raw not in ("general", "dynamic"):
                extracted_cc = matched_from_raw.replace("_", " ")
        elif matched_from_raw not in ("general", "dynamic") and response_status != "needs_clarification":
            extracted_cc = matched_from_raw.replace("_", " ")

        # 2. Edge-case / Clarification Handling ("Hi hello", greetings, irrelevant text)
        if response_status in ("needs_clarification", "irrelevant") or (not extracted_cc and not extracted_facts_map and not is_touch_input):
            if not history.chief_complaint.text:
                # Do NOT advance the interview, return predefined initial question
                prompt, _ = ClinicalQuestionEngine.get_next_question(history)
                cls._active_sessions[visit_id] = history
                return history, prompt, False, "needs_clarification"

        # 3. Update Chief Complaint if extracted
        if extracted_cc:
            if not history.chief_complaint.text:
                history.chief_complaint.text = str(extracted_cc).replace("_", " ").strip().lower()
                history.chief_complaint.canonical = str(extracted_cc).replace("_", " ").strip().lower()
                if "chief_complaint" not in history.metadata.answered_fields:
                    history.metadata.answered_fields.append("chief_complaint")
            elif not history.chief_complaint.canonical:
                history.chief_complaint.canonical = str(extracted_cc).replace("_", " ").strip().lower()

        # 4. Merge all extracted facts into HPI State
        hpi_dict = history.hpi.model_dump()
        hpi_fields = [
            "duration_days", "location", "severity", "character", "radiation",
            "breathlessness", "sweating", "dizziness", "vomiting", "fever", "cough",
            "swelling", "trauma", "vision_blurriness", "eye_redness_discharge",
            "focal_weakness", "face_drooping", "arm_weakness", "speech_difficulty",
            "onset_hours"
        ]

        # Word → number mapping for severity described verbally
        _SEVERITY_WORDS = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "mild": 2, "moderate": 5, "severe": 8, "very severe": 9, "extreme": 10,
        }

        for field in hpi_fields:
            val = extracted_facts_map.get(field)
            if val is not None:
                # ── Normalize location to canonical token ───────────────────
                if field == "location" and isinstance(val, str):
                    v_low = val.lower()
                    if "left" in v_low:
                        val = "left"
                    elif "right" in v_low:
                        val = "right"
                    elif "center" in v_low or "middle" in v_low:
                        val = "center"
                    elif "both" in v_low:
                        val = "both"
                # ── Coerce severity to int ──────────────────────────────
                elif field == "severity":
                    if isinstance(val, str):
                        v_low = val.lower().strip()
                        if v_low.isdigit():
                            val = int(v_low)
                        elif v_low in _SEVERITY_WORDS:
                            val = _SEVERITY_WORDS[v_low]
                        else:
                            # Extract first digit if embedded ("8/10", "8 out of 10")
                            m = re.search(r'\b([0-9]{1,2})\b', v_low)
                            if m:
                                val = min(10, int(m.group(1)))
                            else:
                                # Cannot coerce — skip this field safely
                                continue
                    elif isinstance(val, float):
                        val = int(val)
                # ── Coerce boolean fields ────────────────────────────────
                elif field in (
                    "breathlessness", "sweating", "dizziness", "vomiting",
                    "fever", "cough", "swelling", "trauma", "vision_blurriness",
                    "eye_redness_discharge", "face_drooping", "arm_weakness", "speech_difficulty"
                ):
                    if isinstance(val, str):
                        val = val.lower().strip() in ("true", "yes", "1", "y")
                hpi_dict[field] = val
                if field not in history.metadata.answered_fields:
                    history.metadata.answered_fields.append(field)

        # 5. Handle Direct Touch / Button Input if present
        if is_touch_input and target_field and touch_value:
            t_val = touch_value.strip().lower()
            if target_field == "severity":
                try:
                    hpi_dict["severity"] = int(t_val)
                except ValueError:
                    pass
            elif target_field in ["breathlessness", "sweating", "dizziness", "vomiting", "fever", "cough", "swelling", "trauma", "vision_blurriness", "eye_redness_discharge", "face_drooping", "arm_weakness", "speech_difficulty"]:
                hpi_dict[target_field] = (t_val in ["true", "yes", "1"])
            elif target_field == "duration_days":
                try:
                    hpi_dict["duration_days"] = float(t_val)
                except ValueError:
                    pass
            elif target_field == "location":
                hpi_dict["location"] = t_val
            elif target_field == "character":
                hpi_dict["character"] = t_val
            elif target_field == "radiation":
                hpi_dict["radiation"] = t_val
            elif target_field in ["past_history", "diabetes_hypertension"]:
                if t_val != "none" and patient_message not in history.past_history:
                    history.past_history.append(patient_message)
            elif target_field in ["medications", "regular_medications"]:
                if t_val != "none" and patient_message not in history.medications:
                    history.medications.append(patient_message)
            elif target_field in ["allergies", "drug_allergies"]:
                if t_val != "none" and patient_message not in history.allergies:
                    history.allergies.append(patient_message)
            else:
                hpi_dict[target_field] = touch_value

            if target_field not in history.metadata.answered_fields:
                history.metadata.answered_fields.append(target_field)

        # 6. Merge Lists (Past history, medications, allergies)
        for k in ["past_history", "medications", "allergies"]:
            vals = extracted_facts_map.get(k, extracted.get(k, []))
            if vals and isinstance(vals, list):
                existing = getattr(history, k, [])
                for v in vals:
                    if v and str(v).lower() != "none" and v not in existing:
                        existing.append(str(v))
                setattr(history, k, existing)
                if existing and k not in history.metadata.answered_fields:
                    history.metadata.answered_fields.append(k)

        # Mark target_field as answered if explicitly asked
        if target_field and target_field not in history.metadata.answered_fields:
            history.metadata.answered_fields.append(target_field)

        # Track actual question ID presented and answered (not DB fields)
        q_answered = target_field or ("chief_complaint" if history.chief_complaint.text else None)
        if q_answered and q_answered not in history.metadata.answered_questions:
            history.metadata.answered_questions.append(q_answered)
        history.metadata.completed_questions = len(history.metadata.answered_questions)

        history.hpi = HPIState(**hpi_dict)

        # ── Transition to ACTIVE_INTAKE once complaint is known ────────────
        if history.chief_complaint.canonical and history.metadata.interview_status in ("NEW", "IDENTIFYING_COMPLAINT"):
            history.metadata.interview_status = "ACTIVE_INTAKE"

        # 7. Check Red-Flag triage — using CANONICAL complaint for routing
        triage = RedFlagRuleEngine.evaluate(
            chief_complaint=history.chief_complaint.canonical or history.chief_complaint.text or "",
            hpi=history.hpi,
            past_history=history.past_history,
            canonical_complaint=history.chief_complaint.canonical,
        )
        history.triage = triage

        # 8. Determine next question deterministically
        prompt, is_completed = ClinicalQuestionEngine.get_next_question(history)

        # Blend LLM conversational reply and dynamic question if available
        if llm_turn and (llm_turn.get("conversational_reply") or llm_turn.get("question_prompt")):
            llm_text = llm_turn.get("conversational_reply") or llm_turn.get("question_prompt")
            llm_opts = llm_turn.get("options") or []
            llm_type = llm_turn.get("input_type") or (prompt.input_type if prompt else "text")
            llm_field = llm_turn.get("field_name") or (prompt.field_name if prompt else "general")

            if prompt:
                # Retain deterministic field and input_type from ClinicalQuestionEngine
                if not prompt.field_name or prompt.field_name == "general":
                    if llm_field:
                        prompt.field_name = llm_field
                if not prompt.prompt_text:
                    prompt.prompt_text = llm_text
                if llm_opts and not prompt.options:
                    prompt.options = [{"value": str(o.get("value", "")), "label": str(o.get("label", ""))} for o in llm_opts]
            elif not is_completed and not (triage.flag == "RED" and triage.priority):
                prompt = QuestionPrompt(
                    field_name=llm_field,
                    prompt_text=llm_text,
                    input_type=llm_type,
                    options=[{"value": str(o.get("value", "")), "label": str(o.get("label", ""))} for o in llm_opts],
                    progress_current=5,
                    progress_total=6,
                    section="hpi"
                )

        if prompt:
            history.metadata.current_question = prompt.field_name

        if triage.flag == "RED" and triage.priority:
            history.metadata.completed = True
            history.metadata.interview_status = "RED_FLAGGED"
            is_completed = True
        elif is_completed:
            history.metadata.completed = True
            history.metadata.interview_status = "COMPLETED"

        cls._active_sessions[visit_id] = history
        return history, prompt, is_completed, "ok"

    @classmethod
    def end_session(cls, visit_id: str) -> ClinicalHistoryJSON:
        """
        Safely ends and pauses an active clinical intake session (Modern or AYUSH).
        1. Preserves all answers collected so far.
        2. Preserves red-flag safety priority: emergency status cannot be overwritten.
        3. Sets interview_status to 'INCOMPLETE' and completed to False.
        4. Calculates completed_questions (based on actual question IDs presented and answered)
           and total_questions.
        5. Preserves provenance without fabricating unanswered questions.
        """
        history = cls.get_session(visit_id)
        if not history:
            raise ValueError(f"Active clinical history session for visit_id '{visit_id}' not found.")

        # 1. Red-flag safety priority: Emergency status CANNOT be overwritten or bypassed
        if history.metadata.interview_status == "RED_FLAGGED" or (history.triage and history.triage.flag == "RED"):
            history.metadata.interview_status = "RED_FLAGGED"
            history.metadata.completed = True
        else:
            history.metadata.interview_status = "INCOMPLETE"
            history.metadata.completed = False
            history.metadata.stopped_at = datetime.now().isoformat()

        # 2. Track completed questions based on actual question IDs presented and answered
        history.metadata.completed_questions = len(set(history.metadata.answered_questions))

        # 3. Compute total questions and current question for resume support
        if history.consultation_mode == "AYUSH":
            dynamic_seq = AyushQuestionEngine.get_interview_sequence(history)
            history.metadata.total_questions = max(len(dynamic_seq), history.metadata.completed_questions)
            answered_set = set(history.metadata.answered_questions)
            unanswered = [q["field_name"] for q in dynamic_seq if q["field_name"] not in answered_set]
            history.metadata.current_question = unanswered[0] if unanswered else None
        else:
            complaint_text = history.chief_complaint.canonical or history.chief_complaint.text or "general"
            question_defs = SymptomLoader.get_questions_for_complaint(complaint_text)
            total_count = max(len(question_defs) + (1 if not history.chief_complaint.text else 0), 1)
            history.metadata.total_questions = max(total_count, history.metadata.completed_questions)
            next_q, _ = ClinicalQuestionEngine.get_next_question(history)
            history.metadata.current_question = next_q.field_name if next_q else None

        cls._active_sessions[visit_id] = history
        return history

    @classmethod
    def resume_session(cls, visit_id: str) -> Tuple[ClinicalHistoryJSON, Optional[QuestionPrompt]]:
        """
        Resumes an incomplete intake session from the next unanswered question.
        Does not repeat already answered questions.
        """
        history = cls.get_session(visit_id)
        if not history:
            raise ValueError(f"Active clinical history session for visit_id '{visit_id}' not found.")

        # Red-flag safety priority: cannot resume normal intake if emergency red flag was triggered
        if history.metadata.interview_status == "RED_FLAGGED" or (history.triage and history.triage.flag == "RED"):
            return history, None

        if history.metadata.interview_status in ("INCOMPLETE", "NEW"):
            history.metadata.interview_status = "ACTIVE_INTAKE"
            history.metadata.completed = False

        if history.consultation_mode == "AYUSH":
            prompt, is_completed, is_review = AyushQuestionEngine.get_next_question(history)
        else:
            prompt, is_completed = ClinicalQuestionEngine.get_next_question(history)

        if prompt:
            history.metadata.current_question = prompt.field_name

        cls._active_sessions[visit_id] = history
        return history, prompt

    # ── AYUSH Session Coordinator Methods ─────────────────────────────────────

    @classmethod
    def start_ayush_session(
        cls,
        patient_id: str,
        visit_id: str,
        language: str = "en",
        ayush_system: str = "AYURVEDA",
        initial_complaint: Optional[str] = None
    ) -> Tuple[ClinicalHistoryJSON, Optional[QuestionPrompt]]:
        """
        Initialize an AYUSH traditional medicine intake session.
        Initializes structured AyushHistory and prompts the first question.
        """
        history = ClinicalHistoryJSON(
            patient_id=patient_id,
            visit_id=visit_id,
            language=language,
            consultation_mode="AYUSH",
            ayush_system=ayush_system or "AYURVEDA",
            ayush=AyushHistory(
                source="patient_reported",
                mode="AYUSH",
                system=ayush_system if ayush_system in ("AYURVEDA", "YOGA_NATUROPATHY", "UNANI", "SIDDHA", "HOMOEOPATHY") else "AYURVEDA",
                chief_complaint=initial_complaint or "Not reported"
            )
        )
        history.metadata.interview_status = "ACTIVE_INTAKE"

        if initial_complaint:
            AyushQuestionEngine.apply_ayush_answer(history, "ayush_chief_complaint", initial_complaint, initial_complaint)

        prompt, is_completed, is_review = AyushQuestionEngine.get_next_question(history)
        if prompt:
            history.metadata.current_question = prompt.field_name
        cls._active_sessions[visit_id] = history
        return history, prompt

    @classmethod
    def process_ayush_message(
        cls,
        visit_id: str,
        patient_message: str,
        target_field: Optional[str] = None,
        is_touch_input: bool = False,
        touch_value: Optional[str] = None,
        language: str = "en"
    ) -> Tuple[ClinicalHistoryJSON, Optional[QuestionPrompt], bool, bool, str]:
        """
        Processes a patient response during an AYUSH intake session.
        Returns (history, prompt, is_completed, is_review_ready, status).
        """
        history = cls.get_session(visit_id)
        if not history or not history.ayush:
            history, _ = cls.start_ayush_session("PAT-000001", visit_id, language=language)

        history.language = language
        val = (touch_value if is_touch_input and touch_value else patient_message).strip()

        # 1. Deterministic Emergency Red-Flag Check
        # If acute medical emergency is mentioned, immediately stop AYUSH questionnaire!
        is_emergency, triage = AyushQuestionEngine.check_emergency(val, history)
        if is_emergency:
            history.triage = triage
            history.metadata.completed = True
            history.metadata.interview_status = "RED_FLAGGED"
            cls._active_sessions[visit_id] = history
            return history, None, True, False, "EMERGENCY_HALTED"

        # 2. Determine target field
        field = target_field
        if not field:
            next_q, _, _ = AyushQuestionEngine.get_next_question(history)
            field = next_q.field_name if next_q else "ayush_chief_complaint"

        # 3. Apply answer deterministically
        AyushQuestionEngine.apply_ayush_answer(history, field, val, raw_text=patient_message)

        # 4. Get next question or review state
        prompt, is_completed, is_review = AyushQuestionEngine.get_next_question(history)
        if prompt:
            history.metadata.current_question = prompt.field_name

        cls._active_sessions[visit_id] = history
        return history, prompt, is_completed, is_review, "ok"

    @classmethod
    def get_ayush_review_data(cls, visit_id: str, language: str = "en") -> Dict[str, Any]:
        """Retrieve patient-friendly summary for pre-submission confirmation screen."""
        history = cls.get_session(visit_id)
        if not history or not history.ayush:
            return {"items": [], "confirmed": False}
        return AyushQuestionEngine.get_review_summary(history, language)

    @classmethod
    def confirm_ayush_session(cls, visit_id: str) -> ClinicalHistoryJSON:
        """Confirms and finalizes the AYUSH history upon patient review approval."""
        history = cls.get_session(visit_id)
        if not history or not history.ayush:
            raise ValueError("No active AYUSH intake session found for visit")

        history = AyushQuestionEngine.confirm_history(history)
        cls._active_sessions[visit_id] = history
        return history

    @classmethod
    def get_modern_review_data(cls, visit_id: str, language: str = "en") -> Dict[str, Any]:
        """
        Builds a patient-friendly, verified summary of collected modern clinical history
        prior to final submission, allowing the patient to confirm or change answers.
        """
        history = cls.get_session(visit_id)
        if not history:
            from app.database import SessionLocal
            from app import crud
            db = SessionLocal()
            try:
                ch = crud.get_clinical_history(db, visit_id)
                if ch and ch.history_json:
                    history = ClinicalHistoryJSON(**ch.history_json)
            finally:
                db.close()

        if not history:
            return {"items": [], "confirmed": False, "chief_complaint": "Not reported"}

        lang = language if language in ("en", "te", "hi", "or") else (history.language or "en")
        
        # Localized label dictionary for patient presentation
        LABELS = {
            "chief_complaint": {
                "en": "Main Problem / Symptom",
                "te": "ప్రధాన సమస్య / లక్షణం",
                "hi": "मुख्य समस्या / लक्षण",
                "or": "ମୁଖ୍ୟ ସମସ୍ୟା"
            },
            "duration": {
                "en": "Started / Duration",
                "te": "వ్యవధి / ఎన్ని రోజులుగా",
                "hi": "कितने दिनों से / अवधि",
                "or": "କେତେ ଦିନ ଧରି"
            },
            "severity": {
                "en": "Pain / Discomfort Severity",
                "te": "తీవ్రత స్థాయి (0-10)",
                "hi": "दर्द की तीव्रता (0-10)",
                "or": "ତୀବ୍ରତା"
            },
            "location": {
                "en": "Location on Body",
                "te": "శరీరంలో నొప్పి ప్రాంతం",
                "hi": "शरीर में स्थान",
                "or": "ସ୍ଥାନ"
            },
            "fever": {
                "en": "Fever Present",
                "te": "జ్వరం ఉందా",
                "hi": "बुखार की उपस्थिति",
                "or": "ଜ୍ୱର"
            },
            "breathlessness": {
                "en": "Breathing Difficulty",
                "te": "శ్వాస తీసుకోవడంలో ఇబ్బంది",
                "hi": "सांस लेने में तकलीफ",
                "or": "ନିଶ୍ୱାସ ନେବାରେ କଷ୍ଟ"
            },
            "cough": {
                "en": "Cough Present",
                "te": "దగ్గు ఉందా",
                "hi": "खांसी की उपस्थिति",
                "or": "କାଶ"
            },
            "vomiting": {
                "en": "Vomiting / Nausea",
                "te": "వాంతులు / వికారం",
                "hi": "उल्टी / मतली",
                "or": "ବାନ୍ତି"
            },
            "medications": {
                "en": "Current Medications",
                "te": "ప్రస్తుతం వాడుతున్న మందులు",
                "hi": "वर्तमान दवाइयाँ",
                "or": "ଔଷଧ"
            },
            "allergies": {
                "en": "Drug Allergies",
                "te": "మందుల అలర్జీలు",
                "hi": "दवाइयों से एलर्जी",
                "or": "ଆଲର୍ଜି"
            },
            "past_history": {
                "en": "Past Medical Conditions",
                "te": "గత అనారోగ్య సమస్యలు",
                "hi": "पिछली बीमारियाँ",
                "or": "ପୁରୁଣା ରୋଗ"
            }
        }

        items = []

        # 1. Chief Complaint
        cc = history.chief_complaint.canonical or history.chief_complaint.text or "Not reported"
        items.append({
            "field_name": "chief_complaint",
            "label": LABELS["chief_complaint"].get(lang, LABELS["chief_complaint"]["en"]),
            "value": cc,
            "provenance": "PATIENT_REPORTED"
        })

        # 2. Duration
        if history.hpi.duration_days is not None:
            days = history.hpi.duration_days
            val = f"{int(days)} day(s)" if days == int(days) else f"{days} days"
            items.append({
                "field_name": "duration_days",
                "label": LABELS["duration"].get(lang, LABELS["duration"]["en"]),
                "value": val,
                "provenance": "PATIENT_REPORTED"
            })

        # 3. Severity
        if history.hpi.severity is not None:
            items.append({
                "field_name": "severity",
                "label": LABELS["severity"].get(lang, LABELS["severity"]["en"]),
                "value": f"{history.hpi.severity} / 10",
                "provenance": "PATIENT_REPORTED"
            })

        # 4. Location
        if history.hpi.location:
            items.append({
                "field_name": "location",
                "label": LABELS["location"].get(lang, LABELS["location"]["en"]),
                "value": str(history.hpi.location).capitalize(),
                "provenance": "PATIENT_REPORTED"
            })

        # 5. Breathlessness
        if history.hpi.breathlessness is not None:
            val_bool = "Yes" if history.hpi.breathlessness else "No"
            items.append({
                "field_name": "breathlessness",
                "label": LABELS["breathlessness"].get(lang, LABELS["breathlessness"]["en"]),
                "value": val_bool,
                "provenance": "PATIENT_REPORTED"
            })

        # 6. Fever
        if history.hpi.fever is not None:
            val_bool = "Yes" if history.hpi.fever else "No"
            items.append({
                "field_name": "fever",
                "label": LABELS["fever"].get(lang, LABELS["fever"]["en"]),
                "value": val_bool,
                "provenance": "PATIENT_REPORTED"
            })

        # 7. Cough
        if history.hpi.cough is not None:
            val_bool = "Yes" if history.hpi.cough else "No"
            items.append({
                "field_name": "cough",
                "label": LABELS["cough"].get(lang, LABELS["cough"]["en"]),
                "value": val_bool,
                "provenance": "PATIENT_REPORTED"
            })

        # 8. Medications
        if history.medications:
            items.append({
                "field_name": "medications",
                "label": LABELS["medications"].get(lang, LABELS["medications"]["en"]),
                "value": ", ".join(history.medications),
                "provenance": "PATIENT_REPORTED"
            })

        # 9. Allergies
        if history.allergies:
            items.append({
                "field_name": "allergies",
                "label": LABELS["allergies"].get(lang, LABELS["allergies"]["en"]),
                "value": ", ".join(history.allergies),
                "provenance": "PATIENT_REPORTED"
            })

        # 10. Past History
        if history.past_history:
            items.append({
                "field_name": "past_history",
                "label": LABELS["past_history"].get(lang, LABELS["past_history"]["en"]),
                "value": ", ".join(history.past_history),
                "provenance": "PATIENT_REPORTED"
            })

        return {
            "visit_id": visit_id,
            "patient_id": history.patient_id,
            "chief_complaint": cc,
            "items": items,
            "triage_flag": history.triage.flag if history.triage else "GREEN",
            "confirmed": history.metadata.interview_status == "COMPLETED" and history.metadata.completed
        }

    @classmethod
    def confirm_modern_session(cls, visit_id: str) -> ClinicalHistoryJSON:
        """Confirms and finalizes modern clinical history session upon patient review."""
        history = cls.get_session(visit_id)
        if not history:
            raise ValueError(f"No active clinical session found for visit {visit_id}")

        history.metadata.completed = True
        history.metadata.interview_status = "COMPLETED"
        cls._active_sessions[visit_id] = history
        return history

    @classmethod
    def update_clinician_ayush_assessment(
        cls,
        visit_id: str,
        dashavidha_assessments: Optional[Dict[str, str]] = None,
        clinician_notes: Optional[Dict[str, Any]] = None,
        doctor_username: Optional[str] = None
    ) -> ClinicalHistoryJSON:
        """
        Records or updates doctor-entered assessments for Dashavidha Pariksha and clinical notes.
        Strictly preserves original patient-reported data.
        Sets provenance to CLINICIAN_ASSESSED.
        """
        history = cls.get_session(visit_id)
        if not history:
            from app.database import SessionLocal
            from app import crud
            db = SessionLocal()
            try:
                ch = crud.get_clinical_history(db, visit_id)
                if ch and ch.history_json:
                    history = ClinicalHistoryJSON(**ch.history_json)
            finally:
                db.close()

        if not history:
            raise ValueError(f"No clinical history found for visit {visit_id}")

        if not history.ayush:
            history.ayush = AyushHistory()

        # 1. Update Dashavidha Clinician Assessments
        if dashavidha_assessments:
            dp = history.ayush.dashavidha_pariksha
            for param_key, val in dashavidha_assessments.items():
                if hasattr(dp, param_key):
                    pv = getattr(dp, param_key)
                    clean_val = val.strip() if (val and isinstance(val, str) and val.strip() and val.strip() != "Not assessed") else None
                    if isinstance(pv, ProvenanceValue):
                        pv.clinician_assessed = clean_val
                    else:
                        setattr(dp, param_key, ProvenanceValue(patient_reported=str(pv) if pv else "Not reported", clinician_assessed=clean_val))

        # 2. Update Clinician Notes
        if clinician_notes:
            existing = history.ayush.clinician_notes or ClinicianNotes()
            notes_dict = existing.model_dump()
            for k, v in clinician_notes.items():
                if k in notes_dict and v is not None:
                    notes_dict[k] = v
            if doctor_username:
                notes_dict["assessed_by"] = doctor_username
            notes_dict["assessed_at"] = datetime.now().isoformat()
            history.ayush.clinician_notes = ClinicianNotes(**notes_dict)

        cls._active_sessions[visit_id] = history

        # 3. Persist to DB
        from app.database import SessionLocal
        from app import crud, schemas
        db = SessionLocal()
        try:
            crud.create_or_update_clinical_history(
                db,
                schemas.ClinicalHistoryCreate(
                    visit_id=visit_id,
                    patient_id=history.patient_id,
                    history_json=history.model_dump(),
                    source="AYUSH_Clinical_Engine"
                )
            )
        finally:
            db.close()

        return history


# ── 5. AYUSH Adaptive Question Engine ─────────────────────────────────────────

def _find_ayurveda_flows_dir() -> Path:
    """Return the directory containing Ayurveda symptom YAML configuration files."""
    here = Path(__file__).resolve()
    candidates = [
        here.parent / "flows" / "ayurveda",
        here.parents[2] / "flows" / "ayurveda",
        Path("app/services/clinical_history/flows/ayurveda"),
        Path("part3/backend/app/services/clinical_history/flows/ayurveda"),
    ]
    for c in candidates:
        if c.exists() and any(c.glob("*.yaml")):
            return c
    return here.parent / "flows" / "ayurveda"

AYURVEDA_FLOWS_DIR = _find_ayurveda_flows_dir()

class AyushFlowLoader:
    _cache: Dict[str, dict] = {}

    @classmethod
    def load_flow(cls, domain: str) -> Optional[dict]:
        if domain in cls._cache:
            return cls._cache[domain]
        yaml_file = AYURVEDA_FLOWS_DIR / f"{domain}.yaml"
        if yaml_file.exists():
            try:
                with open(yaml_file, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                    cls._cache[domain] = data
                    return data
            except Exception:
                pass
        return None

    @classmethod
    def get_all_flows(cls) -> Dict[str, dict]:
        if AYURVEDA_FLOWS_DIR.exists():
            for yf in AYURVEDA_FLOWS_DIR.glob("*.yaml"):
                dom = yf.stem
                if dom not in cls._cache:
                    cls.load_flow(dom)
        return cls._cache


def detect_symptom_domains(text: str) -> List[str]:
    """
    Deterministically maps patient-reported chief complaint into one or more symptom domains.
    IMPORTANT: Symptom domains are solely for question routing, NEVER treated as a disease diagnosis.
    """
    if not text:
        return ["general"]
    txt = text.lower().strip()

    # Vague or unsure response check
    if any(tok in txt for tok in ["don't know", "dont know", "not sure", "తెలియదు", "पता नहीं", "ଜଣାନାହିଁ", "other", "ఇతర", "अन्य"]):
        has_specific = any(k in txt for k in ["pain", "cough", "fever", "acid", "stomach", "నొప్పి", "దగ్గు", "జ్వరం", "दर्द", "बुखार", "କାଶ", "ଯନ୍ତ୍ରଣା", "ପେଟ"])
        if not has_specific:
            return ["general"]

    detected: List[str] = []

    domain_keywords = {
        "digestive": [
            "stomach", "acid", "gas", "bloat", "indigestion", "heartburn", "nausea", "sour",
            "vomit", "belly", "abdomen", "abdominal",
            "కడుపు", "ఎసిడిటీ", "గ్యాస్", "ఉబ్బరం", "అజీర్ణం", "మంట", "వాంతులు",
            "पेट", "एसिडिटी", "गैस", "अपच", "जलन", "उल्टी", "मरोड़",
            "ପେଟ", "ଏସିଡିଟି", "ଗ୍ୟାସ", "ଅଜୀର୍ଣ୍ଣ", "ଜ୍ୱଳନ", "ବାନ୍ତି"
        ],
        "bowel": [
            "constipat", "hard stool", "loose stool", "motion", "diarrhea", "stool", "bowel",
            "మలబద్ధకం", "విరేచనాలు", "మోషన్స్", "మలం", "సాఫీగా",
            "कब्ज", "दस्त", "शौच", "मल",
            "କୋଷ୍ଠକାଠିନ୍ୟ", "ଝାଡ଼ା", "ମଳ"
        ],
        "musculoskeletal": [
            "joint", "knee", "back", "neck", "muscle", "stiff", "ache", "shoulder", "waist",
            "leg pain", "arm pain", "body pain", "body ache", "spine",
            "కీళ్ళ", "కీళ్ళు", "మోకాళ్ళ", "మోకాలు", "వీపు", "నడుము", "కండరాల", "నొప్పులు", "నొప్పి", "కాళ్ళ",
            "जोड़ों", "घुटने", "पीठ", "कमर", "मांसपेशियों", "जकड़न", "दर्द", "जोड़", "टांगों",
            "ଗଣ୍ଠି", "ଆଣ୍ଠୁ", "ପିଠି", "ଅଣ୍ଟା", "ମାଂସପେଶୀ", "ଯନ୍ତ୍ରଣା", "ବିନ୍ଧା"
        ],
        "respiratory": [
            "cough", "breath", "wheez", "phlegm", "cold", "throat", "congestion", "sputum",
            "దగ్గు", "ఆయాసం", "జలుబు", "కఫం", "గొంతు", "శ్వాస",
            "खांसी", "सांस", "जुकाम", "बलगम", "कफ", "गले", "खराश",
            "କାଶ", "ନିଶ୍ୱାସ", "ଥଣ୍ଡା", "କଫ", "ଗଳା"
        ],
        "headache": [
            "headache", "head pain", "migraine", "heaviness in head", "temple",
            "తలనొప్పి", "తల",
            "सिरदर्द", "सिर", "माइग्रेन",
            "ମୁଣ୍ଡବିନ୍ଧା", "ମୁଣ୍ଡ"
        ],
        "skin": [
            "rash", "itch", "skin", "boil", "redness", "allergy", "pimple", "dry skin",
            "దురద", "చర్మ", "దద్దుర్లు", "మచ్చలు", "అలర్జీ",
            "खुजली", "त्वचा", "चकत्ते", "दाने", "फुंसी", "एलर्जी",
            "କୁଣ୍ଡିଆ", "ଚର୍ମ", "ଦାଗ", "ଆଲର୍ଜି"
        ],
        "sleep": [
            "sleep", "insomnia", "cannot sleep", "poor sleep", "waking at night", "awake",
            "నిద్ర", "నిద్రలేమి", "మేల్కొనడం",
            "नींद", "अनिद्रा", "सोने",
            "ନିଦ", "ଅନିଦ୍ରା"
        ],
        "fever": [
            "fever", "temperature", "chills", "shivering", "warmth",
            "జ్వరం", "చలి జ్వరం",
            "बुखार", "ताप", "कंपकंपी",
            "ଜ୍ୱର", "ଥଣ୍ଡା ଲାଗିବା"
        ],
        "general": [
            "weakness", "fatigue", "tired", "energy", "dizziness", "exhaustion",
            "నీరసం", "అలసట", "శక్తి", "కళ్ళు తిరగడం",
            "कमजोरी", "थकान", "सुस्ती", "चक्कर",
            "ଦୁର୍ବଳତା", "ଥକାପଣ", "ଚକ୍କର"
        ]
    }

    for dom, kws in domain_keywords.items():
        if any(kw in txt for kw in kws):
            detected.append(dom)

    # If multiple complaints detected, remove 'general' if more specific domains exist
    if len(detected) > 1 and "general" in detected:
        detected.remove("general")

    if not detected:
        detected = ["general"]

    return detected


class AyushQuestionEngine:
    """
    Deterministic, multilingual adaptive question engine for AYUSH / Ayurvedic intake.
    Two-layer architecture:
    - Layer B: Complaint-specific adaptive history dynamically selected from detected symptom domain.
    - Layer A: Common Ayurvedic baseline capturing Dashavidha Pariksha, Ahara, Vihara, Sleep, and Bowel habits.
    Includes smart question skipping to avoid duplicate questions, and zero Sanskrit patient-facing UX.
    Integrates continuously with RedFlagRuleEngine to halt immediately if acute emergencies occur.
    """

    # Comprehensive registry of question definitions across complaint flows and baseline
    QUESTIONS: List[Dict[str, Any]] = [
        {
            "field_name": "ayush_chief_complaint",
            "section": "concern",
            "input_type": "single_choice",
            "question": {
                "en": "What health problem is bothering you today?",
                "te": "ఈరోజు మీకు ఇబ్బంది కలిగిస్తున్న ఆరోగ్య సమస్య ఏమిటి?",
                "hi": "आज आपको कौन सी स्वास्थ्य समस्या परेशान कर रही है?",
                "or": "ଆଜି ଆପଣଙ୍କୁ କେଉଁ ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା କଷ୍ଟ ଦେଉଛି?"
            },
            "options": [
                {
                    "value": "Stomach pain, acidity, gas or digestion discomfort",
                    "label": {
                        "en": "Stomach pain, acidity, gas or digestion discomfort",
                        "te": "కడుపు నొప్పి, ఎసిడిటీ, గ్యాస్ లేదా అజీర్ణం",
                        "hi": "पेट दर्द, एसिडिटी, गैस या अपच की परेशानी",
                        "or": "ପେଟ ଯନ୍ତ୍ରଣା, ଏସିଡିଟି, ଗ୍ୟାସ ବା ହଜମ ସମସ୍ୟା"
                    }
                },
                {
                    "value": "Constipation or irregular bowel habits",
                    "label": {
                        "en": "Constipation or irregular bowel habits",
                        "te": "మలబద్ధకం లేదా కడుపు సాఫీగా లేకపోవడం",
                        "hi": "कब्ज या पेट साफ न होने की समस्या",
                        "or": "କୋଷ୍ଠକାଠିନ୍ୟ ବା ଅନିୟମିତ ପେଟ ସଫା"
                    }
                },
                {
                    "value": "Joint, knee, back or muscle pain / stiffness",
                    "label": {
                        "en": "Joint, knee, back or muscle pain / stiffness",
                        "te": "కీళ్ళు, మోకాళ్ళు, వీపు లేదా కండరాల నొప్పులు",
                        "hi": "जोड़ों, घुटनों, पीठ या मांसपेशियों में दर्द / जकड़न",
                        "or": "ଗଣ୍ଠି, ଆଣ୍ଠୁ, ପିଠି ବା ମାଂସପେଶୀ ଯନ୍ତ୍ରଣା"
                    }
                },
                {
                    "value": "Cough, cold or breathing discomfort",
                    "label": {
                        "en": "Cough, cold or breathing discomfort",
                        "te": "దగ్గు, జలుబు లేదా శ్వాసలో ఇబ్బంది",
                        "hi": "खांसी, जुकाम या सांस लेने में परेशानी",
                        "or": "କାଶ, ଥଣ୍ଡା ବା ନିଶ୍ୱାସ ନେବାରେ କଷ୍ଟ"
                    }
                },
                {
                    "value": "Headache or heaviness in head",
                    "label": {
                        "en": "Headache or heaviness in head",
                        "te": "తలనొప్పి లేదా తల బరువుగా ఉండటం",
                        "hi": "सिरदर्द या सिर में भारीपन",
                        "or": "ମୁଣ୍ଡବିନ୍ଧା ବା ମୁଣ୍ଡ ଭାରି ଲାଗିବା"
                    }
                },
                {
                    "value": "Skin rash, itching or allergy",
                    "label": {
                        "en": "Skin rash, itching or allergy",
                        "te": "చర్మంపై దురద, దద్దుర్లు లేదా అలర్జీ",
                        "hi": "त्वचा पर खुजली, दाने या एलर्जी",
                        "or": "ଚର୍ମ କୁଣ୍ଡିଆ, ଦାଗ ବା ଆଲର୍ଜି"
                    }
                },
                {
                    "value": "Poor sleep, difficulty falling asleep or disturbed night",
                    "label": {
                        "en": "Poor sleep or difficulty falling asleep",
                        "te": "నిద్ర సరిగా పట్టకపోవడం లేదా రాత్రి నిద్రలేమి",
                        "hi": "नींद न आना या रात में बार-बार नींद खुलना",
                        "or": "ଅନିଦ୍ରା ବା ନିଦ ନହେବା"
                    }
                },
                {
                    "value": "Fever, body chills or high temperature",
                    "label": {
                        "en": "Fever, body chills or warmth",
                        "te": "జ్వరం, చలి లేదా ఒళ్ళు వెచ్చదనం",
                        "hi": "बुखार, ठंड लगना या शरीर गर्म रहना",
                        "or": "ଜ୍ୱର ବା ଥଣ୍ଡା ଲାଗିବା"
                    }
                },
                {
                    "value": "Fatigue, low energy & general weakness",
                    "label": {
                        "en": "Fatigue, low energy & general weakness",
                        "te": "అలసట, నీరసం మరియు శక్తి లేకపోవడం",
                        "hi": "थकान, कमजोरी और ऊर्जा की कमी",
                        "or": "ଥକାପଣ, ଦୁର୍ବଳତା ଏବଂ କମ୍ ଶକ୍ତି"
                    }
                },
                {
                    "value": "Multiple health complaints",
                    "label": {
                        "en": "Multiple health complaints",
                        "te": "ఒకటి కంటే ఎక్కువ ఆరోగ్య సమస్యలు",
                        "hi": "एक से अधिक स्वास्थ्य समस्याएं",
                        "or": "ଏକାଧିକ ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା"
                    }
                },
                {
                    "value": "Not sure / Other health concern",
                    "label": {
                        "en": "Not sure / Other health concern",
                        "te": "ఖచ్చితంగా తెలియదు / ఇతర సమస్య",
                        "hi": "पक्का नहीं पता / अन्य समस्या",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ / ଅନ୍ୟାନ୍ୟ ସମସ୍ୟା"
                    }
                }
            ]
        },
        # Common Baseline Questions
        {
            "field_name": "prakriti_tendencies",
            "section": "body_characteristics",
            "input_type": "single_choice",
            "question": {
                "en": "Tell us about your usual body and natural physical tendencies (e.g. body temperature, skin feel):",
                "te": "మీ సహజ శరీర లక్షణాలు (ఉష్ణోగ్రత, చర్మ స్వభావం) ఎలా ఉంటాయి?",
                "hi": "आपकी स्वाभाविक शारीरिक प्रवृत्तियां (जैसे शरीर का तापमान, त्वचा का स्वभाव) कैसी हैं?",
                "or": "ଆପଣଙ୍କ ପ୍ରାକୃତିକ ଶାରୀରିକ ଲକ୍ଷଣ (ତାପମାତ୍ରା, ତ୍ୱଚା) କିପରି?"
            },
            "options": [
                {
                    "value": "Tend to feel cold easily, dry skin, light body frame",
                    "label": {
                        "en": "Feel cold easily, dry skin, lighter build",
                        "te": "చలి త్వరగా వేస్తుంది, పొడి చర్మం, తేలికపాటి శరీరం",
                        "hi": "जल्दी ठंड लगना, रूखी त्वचा, हल्का शरीर",
                        "or": "ଶୀଘ୍ର ଥଣ୍ଡା ଲାଗିବା, ଶୁଖିଲା ତ୍ୱଚା, ହାଲୁକା ଶରୀର"
                    }
                },
                {
                    "value": "Tend to feel warm/hot easily, sensitive skin, medium frame",
                    "label": {
                        "en": "Feel warm easily, sensitive skin, medium build",
                        "te": "వేడి త్వరగా తెలుస్తుంది, సున్నిత చర్మం, మధ్యస్థ శరీరం",
                        "hi": "जल्दी गर्मी लगना, संवेदनशील त्वचा, मध्यम शरीर",
                        "or": "ଶୀଘ୍ର ଗରମ ଲାଗିବା, ସମ୍ବେଦନଶୀଳ ତ୍ୱଚା, ମଧ୍ୟମ ଶରୀର"
                    }
                },
                {
                    "value": "Comfortable in cold, rarely feel too warm, smooth/oily skin, sturdy build",
                    "label": {
                        "en": "Comfortable in cold, smooth skin, sturdy broad build",
                        "te": "చలిని బాగా తట్టుకుంటాను, మృదువైన చర్మం, దృఢమైన శరీరం",
                        "hi": "ठंड आसानी से सहन, चिकनी त्वचा, मजबूत और चौड़ा शरीर",
                        "or": "ଥଣ୍ଡା ସହନଶୀଳ, ଚିକ୍କଣ ତ୍ୱଚା, ଦୃଢ଼ ଶରୀର"
                    }
                },
                {
                    "value": "Balanced, adapt comfortably to most conditions",
                    "label": {
                        "en": "Balanced, adapt comfortably to most conditions",
                        "te": "సమతుల్యంగా ఉంటుంది, అన్నింటికీ సర్దుకుంటాను",
                        "hi": "संतुलित, अधिकांश परिस्थितियों में अनुकूल",
                        "or": "ସନ୍ତୁଳିତ, ଅଧିକାଂଶ ପରିସ୍ଥିତିରେ ଅନୁକୂଳ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "agni",
            "section": "digestion",
            "input_type": "single_choice",
            "question": {
                "en": "How is your digestion and appetite usually?",
                "te": "మీ జీర్ణక్రియ మరియు ఆకలి సాధారణంగా ఎలా ఉంటుంది?",
                "hi": "सामान्यतः आपकी भूख और पाचन क्रिया कैसी रहती है?",
                "or": "ଆପଣଙ୍କ ହଜମ ଏବଂ ଭୋକ ସାଧାରଣତଃ କିପରି ରହିଥାଏ?"
            },
            "options": [
                {
                    "value": "Good & regular appetite, digest meals comfortably",
                    "label": {
                        "en": "Good & regular appetite, digest meals easily",
                        "te": "ఆకలి క్రమంగా ఉంటుంది, ఆహారం బాగా జీర్ణం అవుతుంది",
                        "hi": "अच्छी और नियमित भूख, भोजन आसानी से पच जाता है",
                        "or": "ଭଲ ଏବଂ ନିୟମିତ ଭୋକ, ସହଜରେ ହଜମ"
                    }
                },
                {
                    "value": "Variable - hungry on some days and not on others",
                    "label": {
                        "en": "Variable - appetite changes from day to day",
                        "te": "ఒక్కోసారి ఎక్కువ ఆకలి, ఒక్కోసారి అసలు ఉండదు",
                        "hi": "अनियमित भूख - कभी ज्यादा कभी बिल्कुल नहीं",
                        "or": "ଅନିୟମିତ ଭୋକ - କେବେ ଅଧିକ କେବେ କମ୍"
                    }
                },
                {
                    "value": "Very intense hunger, feel discomfort or burning if meals delayed",
                    "label": {
                        "en": "Very strong hunger, burning sensation if late",
                        "te": "చాలా తీవ్రమైన ఆకలి, సమయానికి తినకపోతే మంట",
                        "hi": "बहुत तेज भूख, समय पर न खाने पर पेट में जलन",
                        "or": "ତୀବ୍ର ଭୋକ, ଡେରି ହେଲେ ଜ୍ୱଳନ"
                    }
                },
                {
                    "value": "Low appetite, feel full or heavy even after small meals",
                    "label": {
                        "en": "Low appetite, feel heavy/bloated after small meals",
                        "te": "తక్కువ ఆకలి, కొద్దిగా తిన్నా కడుపు బరువుగా ఉంటుంది",
                        "hi": "कम भूख, थोड़ा खाने पर भी भारीपन या पेट फूलना",
                        "or": "କମ୍ ଭୋକ, ସାମାନ୍ୟ ଖାଇଲେ ବି ଭାରିପଣ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "koshtha",
            "section": "bowels",
            "input_type": "single_choice",
            "question": {
                "en": "How are your bowel movements usually?",
                "te": "మీ ప్రేగుల కదలికలు మరియు మలవిసర్జన సాధారణంగా ఎలా ఉంటుంది?",
                "hi": "सामान्यतः आपका पेट कैसा साफ होता है?",
                "or": "ଆପଣଙ୍କ ପେଟ ସାଧାରଣତଃ କିପରି ସଫା ହୁଏ?"
            },
            "options": [
                {
                    "value": "Normal & regular once or twice daily, comfortable",
                    "label": {
                        "en": "Normal & regular once/twice daily, comfortable",
                        "te": "రోజూ 1-2 సార్లు సాఫీగా, సులభంగా అవుతుంది",
                        "hi": "प्रतिदिन 1-2 बार सामान्य, नियमित और आरामदायक",
                        "or": "ପ୍ରତିଦିନ ୧-୨ ଥର ସାଧାରଣ ଓ ନିୟମିତ"
                    }
                },
                {
                    "value": "Soft or frequent, moves very easily or multiple times a day",
                    "label": {
                        "en": "Soft / moves very easily or multiple times daily",
                        "te": "చాలా త్వరగా, రోజుకు పలుమార్లు సులభంగా అవుతుంది",
                        "hi": "बहुत आसानी से या दिन में कई बार पेट साफ होना",
                        "or": "ଅତି ସହଜରେ ବା ଦିନରେ ଏକାଧିକ ଥର"
                    }
                },
                {
                    "value": "Hard or infrequent, tends toward constipation or straining",
                    "label": {
                        "en": "Hard stools / constipation prone, requires effort",
                        "te": "కఠినంగా, మలబద్ధకం లేదా ఇబ్బందిగా ఉంటుంది",
                        "hi": "कठिन मल या अक्सर कब्ज की शिकायत",
                        "or": "କଠିନ ମଳ ବା କୋଷ୍ଠକାଠିନ୍ୟ"
                    }
                },
                {
                    "value": "Irregular / changes from day to day",
                    "label": {
                        "en": "Irregular / changes from day to day",
                        "te": "సమయపాలన ఉండదు, రోజురోజుకూ మారుతుంటుంది",
                        "hi": "अनियमित, रोज अलग-अलग स्थिति रहती है",
                        "or": "ଅନିୟମିତ, ପରିବର୍ତ୍ତନଶୀଳ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "ahara_pattern",
            "section": "food_habits",
            "input_type": "single_choice",
            "question": {
                "en": "What describes your usual food habits and meal timings?",
                "te": "మీ ఆహారపు అలవాట్లు మరియు భోజన సమయాలు ఎలా ఉంటాయి?",
                "hi": "आपकी खान-पान की शैली और भोजन का समय कैसा रहता है?",
                "or": "ଆପଣଙ୍କ ଖାଦ୍ୟାଭ୍ୟାସ ଏବଂ ସମୟ କିପରି ରହିଥାଏ?"
            },
            "options": [
                {
                    "value": "Vegetarian, fresh warm meals at regular timings",
                    "label": {
                        "en": "Vegetarian with regular fresh meal timings",
                        "te": "శాకాహారం, సరైన సమయానికి వేడి తాజా భోజనం",
                        "hi": "शाकाहारी, सही समय पर ताजा और गर्म भोजन",
                        "or": "ଶାକାହାରୀ, ନିୟମିତ ସମୟରେ ତାଜା ଖାଦ୍ୟ"
                    }
                },
                {
                    "value": "Mixed diet (includes non-veg) with regular timings",
                    "label": {
                        "en": "Mixed diet (includes non-veg) with regular timings",
                        "te": "మిశ్రమ ఆహారం (మాంసాహారంతో), సరైన వేళల్లో",
                        "hi": "मिश्रित (मांसाहार सहित), नियमित समय पर",
                        "or": "ମିଶ୍ରିତ ଖାଦ୍ୟ, ନିୟମିତ ସମୟରେ"
                    }
                },
                {
                    "value": "Irregular meal timings or frequently skipping meals",
                    "label": {
                        "en": "Irregular meal timings or skipping meals",
                        "te": "సమయపాలన లేని భోజనం లేదా భోజనం మానేయడం",
                        "hi": "अनियमित समय पर भोजन या अक्सर खाना छोड़ना",
                        "or": "ଅନିୟମିତ ସମୟରେ ଖାଇବା ବା ଖାଦ୍ୟ ଛାଡିବା"
                    }
                },
                {
                    "value": "Heavy, oily, spicy or frequent outside food",
                    "label": {
                        "en": "Heavy, oily, spicy or frequent outside food",
                        "te": "ఎక్కువ మసాలాలు, నూనె పదార్థాలు లేదా బయటి ఆహారం",
                        "hi": "तला-भुना, अत्यधिक मसालेदार या बाहर का खाना",
                        "or": "ତେଲ, ମସଲାଯୁକ୍ତ ବା ବାହାର ଖାଦ୍ୟ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "sleep_pattern",
            "section": "sleep",
            "input_type": "single_choice",
            "question": {
                "en": "How is your night sleep duration and sleep quality?",
                "te": "రాత్రి వేళ మీ నిద్ర వ్యవధి మరియు నాణ్యత ఎలా ఉంటుంది?",
                "hi": "रात में आपकी नींद की अवधि और गुणवत्ता कैसी रहती है?",
                "or": "ରାତିରେ ଆପଣଙ୍କ ନିଦ୍ରାର ସମୟ ଏବଂ ଗୁଣବତ୍ତା କିପରି?"
            },
            "options": [
                {
                    "value": "6-8 hours sound and refreshing sleep",
                    "label": {
                        "en": "6 to 8 hours sound, refreshing sleep",
                        "te": "6-8 గంటలు హాయిగా, ఉదయాన్నే ఉల్లాసంగా నిద్రలేస్తాను",
                        "hi": "6 से 8 घंटे की गहरी और ताजगी भरी नींद",
                        "or": "୬-୮ ଘଣ୍ଟା ଭଲ ଏବଂ ଆରାମଦାୟକ ନିଦ"
                    }
                },
                {
                    "value": "Disturbed sleep / wake up multiple times",
                    "label": {
                        "en": "Disturbed sleep / wake up often at night",
                        "te": "చిరాకైన నిద్ర, రాత్రిపూట తరచూ మెలకువ వస్తుంది",
                        "hi": "अशांत नींद, रात में बार-बार आँख खुलना",
                        "or": "ଅଶାନ୍ତ ନିଦ, ବାରମ୍ବାର ଭାଙ୍ଗିଯାଏ"
                    }
                },
                {
                    "value": "Difficulty falling asleep / <5 hours sleep",
                    "label": {
                        "en": "Difficulty falling asleep (<5 hours sleep)",
                        "te": "నిద్రపట్టడం కష్టం / 5 గంటల కంటే తక్కువ",
                        "hi": "देर से नींद आना या 5 घंटे से कम नींद",
                        "or": "ନିଦ ହେବାରେ କଷ୍ଟ / ୫ ଘଣ୍ଟାରୁ କମ୍"
                    }
                },
                {
                    "value": "Excessive sleepiness / >9 hours sleep with lethargy",
                    "label": {
                        "en": "Excessive sleep (>9 hours) with daytime heaviness",
                        "te": "అధిక నిద్ర (9+ గంటలు) మరియు పగటి బద్ధకం",
                        "hi": "अत्यधिक नींद (9+ घंटे) और दिनभर आलस्य",
                        "or": "ଅତ୍ୟଧିକ ନିଦ ଓ ଅଳସୁଆପଣ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "vyayama_shakti",
            "section": "physical_activity",
            "input_type": "single_choice",
            "question": {
                "en": "How much physical activity or walking can you comfortably do?",
                "te": "మీరు ఎంత శారీరక శ్రమ లేదా వ్యాయామం సులభంగా చేయగలరు?",
                "hi": "आप कितनी शारीरिक गतिविधि या व्यायाम आसानी से कर पाते हैं?",
                "or": "ଆପଣ କେତେ ଶାରୀରିକ ପରିଶ୍ରମ ବା ବ୍ୟାୟାମ ସହଜରେ କରିପାରନ୍ତି?"
            },
            "options": [
                {
                    "value": "High / regular physical work or exercise without undue fatigue",
                    "label": {
                        "en": "High endurance / active daily exercise without fatigue",
                        "te": "రోజూ వ్యాయామం లేదా శ్రమ చేసినా త్వరగా అలసిపోను",
                        "hi": "नियमित व्यायाम या मेहनत से जल्दी थकान नहीं होती",
                        "or": "ନିୟମିତ ବ୍ୟାୟାମ ଓ ଶୀଘ୍ର ଥକା ନହେବା"
                    }
                },
                {
                    "value": "Moderate / brisk walking or household activities",
                    "label": {
                        "en": "Moderate / comfortably do walking or household tasks",
                        "te": "సాధారణ వాకింగ్ లేదా ఇంటి పనులతో సర్దుబాటు",
                        "hi": "टहलना या सामान्य घरेलू काम आसानी से कर लेते हैं",
                        "or": "ସାଧାରଣ ଚାଲିବା ବା ଘର କାମ"
                    }
                },
                {
                    "value": "Light activity / tire easily with minimal exertion",
                    "label": {
                        "en": "Light activity / tire easily with minimal exertion",
                        "te": "కొద్దిపాటి శ్రమకే త్వరగా అలసట వస్తుంది",
                        "hi": "थोड़ा सा चलने या काम करने पर भी जल्दी थकान",
                        "or": "ସାମାନ୍ୟ କାମରେ ବହୁତ ଥକାପଣ"
                    }
                },
                {
                    "value": "Very little activity / mostly sitting throughout day",
                    "label": {
                        "en": "Very little activity / mostly sitting",
                        "te": "చాలా తక్కువ శ్రమ / ఎక్కువగా కూర్చునే ఉంటాను",
                        "hi": "बहुत कम गतिविधि / दिनभर अधिकांश समय बैठे रहना",
                        "or": "ଖୁବ୍ କମ୍ ପରିଶ୍ରମ / ଅଧିକାଂଶ ବସିବା"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "satmya",
            "section": "tolerance",
            "input_type": "single_choice",
            "question": {
                "en": "What foods, weather, and routines does your body comfortably tolerate?",
                "te": "ఎలాంటి వాతావరణం మరియు ఆహారాలకు మీ శరీరం సులభంగా సర్దుకుంటుంది?",
                "hi": "कैसा मौसम और खान-पान आपके शरीर को आसानी से अनुकूल रहता है?",
                "or": "କେଉଁ ପାଗ ଏବଂ ଖାଦ୍ୟ ଆପଣଙ୍କ ଶରୀରକୁ ସହଜରେ ସୁହାଇଥାଏ?"
            },
            "options": [
                {
                    "value": "Adapts comfortably to diverse seasons, foods, and water sources",
                    "label": {
                        "en": "Comfortable with most foods and diverse seasons",
                        "te": "అన్ని రకాల ఆహారాలు మరియు వాతావరణాలకు బాగా సర్దుకుంటుంది",
                        "hi": "सभी मौसम और विभिन्न प्रकार के भोजन आसानी से सहन होते हैं",
                        "or": "ସବୁ ଋତୁ ଏବଂ ଖାଦ୍ୟ ସହିତ ଭଲ ଭାବରେ ସହନଶୀଳ"
                    }
                },
                {
                    "value": "Sensitive to cold weather, cold air or cold foods/drinks",
                    "label": {
                        "en": "Sensitive to cold climates or cold food/drinks",
                        "te": "చలిగాలులు, చల్లని వాతావరణం లేదా చల్లని పదార్థాలు పడవు",
                        "hi": "ठंड, ठंडी हवा या ठंडी चीजों से जल्दी परेशानी होती है",
                        "or": "ଥଣ୍ଡା ପବନ ବା ଥଣ୍ଡା ଖାଦ୍ୟ ସହ୍ୟ ହୁଏନାହିଁ"
                    }
                },
                {
                    "value": "Sensitive to hot weather, spicy or sour foods",
                    "label": {
                        "en": "Sensitive to heat, direct sun or spicy food",
                        "te": "ఎండ, వేడిమి మరియు కారమైన మసాలా ఆహారాలు పడవు",
                        "hi": "गर्मी, धूप या अत्यधिक तीखा भोजन सहन नहीं होता",
                        "or": "ଗରମ, ଖରା ବା ରାଗ ଖାଦ୍ୟ ସହ୍ୟ ହୁଏନାହିଁ"
                    }
                },
                {
                    "value": "Prone to seasonal colds, dust sensitivity, or food allergies",
                    "label": {
                        "en": "Prone to seasonal allergies & sensitivities",
                        "te": "వాతావరణం మారితే వెంటనే జలుబు లేదా అలర్జీలు వస్తాయి",
                        "hi": "मौसम बदलते ही जल्दी जुकाम, एलर्जी या चकत्ते हो जाते हैं",
                        "or": "ଋତୁ ବଦଳିଲେ ଆଲର୍ଜି ବା ଥଣ୍ଡା ହୁଏ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "sattva",
            "section": "wellbeing",
            "input_type": "single_choice",
            "question": {
                "en": "How do you naturally handle daily stress, worry, and pressure?",
                "te": "రోజువారీ మానసిక ఒత్తిడి మరియు ఆందోళనలను మీరు ఎలా ఎదుర్కొంటారు?",
                "hi": "दैनिक तनाव, चिंता और दबाव को आप स्वाभाविक रूप से कैसे संभालते हैं?",
                "or": "ଦୈନନ୍ଦିନ ଚାପ ଓ ଚିନ୍ତାକୁ ଆପଣ କିପରି ସମ୍ଭାଳନ୍ତି?"
            },
            "options": [
                {
                    "value": "Calm, composed, and resilient under pressure",
                    "label": {
                        "en": "Calm & steady under pressure",
                        "te": "ప్రశాంతంగా, ధైర్యంగా ఆలోచించి ఎదుర్కొంటాను",
                        "hi": "शांत, स्थिर और कठिन समय में धैर्यवान",
                        "or": "ଶାନ୍ତ, ଧୈର୍ଯ୍ୟବାନ ଓ ଦୃଢ଼"
                    }
                },
                {
                    "value": "Manage with some worry, feel better with support",
                    "label": {
                        "en": "Manage with support and discussion",
                        "te": "కొంత ఆందోళన కలిగినా ఇతరుల మద్దతుతో సర్దుకుంటాను",
                        "hi": "थोड़ा तनाव होता है पर दूसरों की मदद से संभाल लेते हैं",
                        "or": "ସାମାନ୍ୟ ଚିନ୍ତା ସହ ସମ୍ଭାଳିବା"
                    }
                },
                {
                    "value": "Easily overwhelmed, anxious, restless or irritable",
                    "label": {
                        "en": "Easily anxious, restless, or overwhelmed",
                        "te": "చిన్న విషయాలకే కంగారు, భయం లేదా చిరాకు వస్తుంది",
                        "hi": "छोटी बातों पर बहुत जल्दी घबराहट या बेचैनी",
                        "or": "ଶୀଘ୍ର ଭୟଭୀତ ବା ବିଚଳିତ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "samhanana_build",
            "section": "body_build",
            "input_type": "single_choice",
            "question": {
                "en": "How would you describe your overall body build?",
                "te": "మీ శరీర ఆకృతి మరియు నిర్మాణం ఎలా ఉంటుంది?",
                "hi": "आपकी स्वाभाविक शारीरिक बनावट और गठन कैसा है?",
                "or": "ଆପଣଙ୍କ ଶାରୀରିକ ଗଠନ କିପରି?"
            },
            "options": [
                {
                    "value": "Thin / light frame, tends to lighter weight",
                    "label": {
                        "en": "Thin / light frame",
                        "te": "సన్నని శరీరం, తేలికపాటి నిర్మాణం",
                        "hi": "दुबला-पतला, हल्का शरीर",
                        "or": "ପତଳା ଶରୀର, କମ୍ ଓଜନ"
                    }
                },
                {
                    "value": "Medium, proportionate, well-defined frame",
                    "label": {
                        "en": "Medium, well-proportioned frame",
                        "te": "మధ్యస్థం, సమతుల్యమైన నిర్మాణం",
                        "hi": "मध्यम, सुडौल और संतुलित शरीर",
                        "or": "ମଧ୍ୟମ, ସୁଡ଼ୌଳ ଏବଂ ସନ୍ତୁଳିତ"
                    }
                },
                {
                    "value": "Broad, heavy, dense frame, solid bone structure",
                    "label": {
                        "en": "Broad / heavy frame, sturdy build",
                        "te": "బలమైన, వెడల్పాటి నిర్మాణం",
                        "hi": "चौड़ा, भारी ढांचा और मजबूत शरीर",
                        "or": "ଚଉଡ଼ା, ମଜବୁତ ଏବଂ ଭାରୀ ଗଠନ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "sara_vitality",
            "section": "vitality",
            "input_type": "single_choice",
            "question": {
                "en": "How is your general physical stamina, muscle strength, and energy?",
                "te": "మీ సాధారణ శారీరక శక్తి, కండరాల బలం మరియు ఉత్సాహం ఎలా ఉంటాయి?",
                "hi": "आपकी सामान्य शारीरिक सहनशक्ति, मांसपेशियों की ताकत और ऊर्जा कैसी है?",
                "or": "ଆପଣଙ୍କ ଶାରୀରିକ ଶକ୍ତି ଏବଂ ମାଂସପେଶୀର ବଳ କିପରି?"
            },
            "options": [
                {
                    "value": "Strong and energetic throughout the day",
                    "label": {
                        "en": "Strong and energetic throughout the day",
                        "te": "రోజంతా ఉత్సాహంగా మరియు బలంగా ఉంటాను",
                        "hi": "दिनभर ऊर्जावान और मजबूत महसूस करते हैं",
                        "or": "ଦିନସାରା ଉତ୍ସାହୀ ଓ ବଳବାନ"
                    }
                },
                {
                    "value": "Moderate energy, comfortably manage daily routine",
                    "label": {
                        "en": "Moderate energy, manage daily tasks comfortably",
                        "te": "మధ్యస్థ శక్తి, రోజువారీ పనులు సులభంగా చేసుకుంటాను",
                        "hi": "मध्यम ऊर्जा, दैनिक कार्य आसानी से हो जाते हैं",
                        "or": "ମଧ୍ୟମ ଶକ୍ତି, ଦୈନନ୍ଦିନ କାମ ସହଜ"
                    }
                },
                {
                    "value": "Low stamina, tire very quickly with minor activity",
                    "label": {
                        "en": "Low stamina, tire quickly with minor activity",
                        "te": "తక్కువ శక్తి, చిన్న పనులకే త్వరగా అలసట వస్తుంది",
                        "hi": "कमजोरी, थोड़ा काम करने पर भी जल्दी थकान",
                        "or": "କମ୍ ଶକ୍ତି, ଶୀଘ୍ର ଥକିପଡ଼ିବା"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        },
        {
            "field_name": "nidana_factors",
            "section": "lifestyle_triggers",
            "input_type": "single_choice",
            "question": {
                "en": "Do you notice any daily routine habits that seem to affect your symptoms?",
                "te": "మీ సమస్యను పెంచే రోజువారీ అలవాట్లు ఏమైనా గమనించారా?",
                "hi": "क्या आपको कोई ऐसी दैनिक आदत लगती है जो आपकी परेशानी को बढ़ाती है?",
                "or": "ଆପଣଙ୍କ ସମସ୍ୟା ବଢ଼ାଉଥିବା କୌଣସି ଦୈନନ୍ଦିନ ଅଭ୍ୟାସ ଅଛି କି?"
            },
            "options": [
                {
                    "value": "Late night sleep / irregular sleep hours",
                    "label": {
                        "en": "Late night sleep / irregular sleep hours",
                        "te": "రాత్రి పూట ఆలస్యంగా నిద్రపోవడం లేదా నిద్రలేమి",
                        "hi": "देर रात तक जागना या अनियमित सोने का समय",
                        "or": "ରାତି ଉଜାଗର ରହିବା ବା ଅନିୟମିତ ନିଦ"
                    }
                },
                {
                    "value": "High mental worry, hurry, or emotional tension",
                    "label": {
                        "en": "High mental worry, hurry, or stress",
                        "te": "విపరీతమైన ఆలోచనలు, మానసిక ఆందోళన లేదా టెన్షన్",
                        "hi": "अत्यधिक चिंता, तनाव या मानसिक दबाव",
                        "or": "ଅତ୍ୟଧିକ ଚିନ୍ତା ବା ମାନସିକ ଚାପ"
                    }
                },
                {
                    "value": "Eating late at night or eating without feeling hungry",
                    "label": {
                        "en": "Eating late at night or eating without hunger",
                        "te": "ఆకలి లేకపోయినా తినడం లేదా ఆలస్యంగా తినడం",
                        "hi": "भूख न होने पर खाना या देर रात को खाना",
                        "or": "ଭୋକ ନହୋଇ ଖାଇବା ବା ଡେରିରେ ଖାଇବା"
                    }
                },
                {
                    "value": "Sitting for long hours with little physical movement",
                    "label": {
                        "en": "Sitting long hours with little physical movement",
                        "te": "రోజంతా కదలకుండా కూర్చుని ఉండడం",
                        "hi": "दिनभर अधिकांश समय बैठे रहना, कम चलना-फिरना",
                        "or": "ଦିନସାରା ବସିରହିବା ବା କମ୍ ଚଳପ୍ରଚଳ"
                    }
                },
                {
                    "value": "No specific routine triggers noticed",
                    "label": {
                        "en": "No specific routine triggers noticed",
                        "te": "ప్రత్యేకంగా ఎలాంటి అలవాటు గమనించలేదు",
                        "hi": "कोई विशेष आदत ध्यान में नहीं आई",
                        "or": "କୌଣସି ନିର୍ଦ୍ଦିଷ୍ଟ କାରଣ ଜଣାପଡ଼ିନାହିଁ"
                    }
                },
                {
                    "value": "Not sure",
                    "label": {
                        "en": "Not sure",
                        "te": "ఖచ్చితంగా తెలియదు",
                        "hi": "पक्का नहीं पता",
                        "or": "ନିଶ୍ଚିତ ନୁହେଁ"
                    }
                }
            ]
        }
    ]

    @classmethod
    def _get_question_by_field(cls, field_name: str) -> Optional[Dict[str, Any]]:
        for q in cls.QUESTIONS:
            if q["field_name"] == field_name:
                return q
        # Look in YAML flows
        for flow_data in AyushFlowLoader.get_all_flows().values():
            for q in flow_data.get("questions", []):
                if q["field_name"] == field_name:
                    return q
        return None

    @classmethod
    def _build_prompt(
        cls,
        q_def: Dict[str, Any],
        lang: str,
        current_idx: int,
        total_count: int
    ) -> QuestionPrompt:
        q_text_dict = q_def.get("question", {})
        prompt_text = q_text_dict.get(lang) or q_text_dict.get("en", "")

        raw_opts = q_def.get("options", [])
        opts = []
        for o in raw_opts:
            val = o.get("value", "")
            lbl_dict = o.get("label", {})
            lbl = lbl_dict.get(lang) or lbl_dict.get("en", val)
            opts.append({"value": val, "label": lbl})

        return QuestionPrompt(
            field_name=q_def["field_name"],
            prompt_text=prompt_text,
            input_type=q_def.get("input_type", "single_choice"),
            options=opts,
            progress_current=current_idx,
            progress_total=max(1, total_count),
            section=q_def.get("section", "ayush")
        )

    @classmethod
    def _build_dynamic_sequence(cls, history: ClinicalHistoryJSON) -> List[Dict[str, Any]]:
        """
        Builds the adaptive sequence:
        1. Chief complaint (first question)
        2. Domain-specific complaint questions (Layer B) with cross-domain deduplication
        3. Common Ayurvedic baseline questions (Layer A) with smart skipping
        """
        ay = history.ayush
        domains = ay.complaint_domains or ["general"]
        seq: List[Dict[str, Any]] = []

        cc_q = cls._get_question_by_field("ayush_chief_complaint")
        if cc_q:
            seq.append(cc_q)

        # Layer B: Add domain-specific questions with cross-domain deduplication
        has_duration_q = False
        has_trigger_q = False
        for dom in domains:
            flow_data = AyushFlowLoader.load_flow(dom)
            if flow_data and "questions" in flow_data:
                for q in flow_data["questions"]:
                    f_name = q["field_name"]
                    if f_name in [x["field_name"] for x in seq]:
                        continue
                    # Cross-domain deduplication: avoid asking repetitive generic duration questions
                    if "duration" in f_name:
                        if has_duration_q:
                            continue
                        has_duration_q = True
                    # Cross-domain deduplication: avoid asking repetitive trigger questions
                    if "trigger" in f_name or "aggravating" in f_name:
                        if has_trigger_q:
                            continue
                        has_trigger_q = True
                    seq.append(q)

        # Layer A: Baseline questions from common.yaml (with smart skipping)
        common_data = AyushFlowLoader.load_flow("common")
        common_questions = common_data.get("questions", []) if common_data else []
        if not common_questions:
            common_questions = [
                q for q in cls.QUESTIONS if q["field_name"] != "ayush_chief_complaint"
            ]

        # Smart skipping based on complaint answers and YAML declarations
        skip_fields = set()
        for dom in domains:
            flow_data = AyushFlowLoader.load_flow(dom)
            if flow_data:
                for sf in flow_data.get("skips_baseline_fields", []):
                    skip_fields.add(sf)

        # Built-in clinical deductions
        if "digestive" in domains:
            skip_fields.add("agni")
        if "bowel" in domains:
            skip_fields.add("koshtha")
        if "sleep" in domains:
            skip_fields.add("sleep_pattern")
        if any(d in domains for d in ("musculoskeletal", "respiratory", "headache")):
            skip_fields.add("nidana_factors")
        if "general" in domains and any(d != "general" for d in domains):
            skip_fields.add("sara_vitality")

        for cq in common_questions:
            f_name = cq["field_name"]
            if f_name not in skip_fields and f_name not in [x["field_name"] for x in seq]:
                seq.append(cq)

        return seq

    @classmethod
    def get_interview_sequence(cls, history: ClinicalHistoryJSON) -> List[Dict[str, Any]]:
        """Returns the full dynamic question sequence for the given history."""
        return cls._build_dynamic_sequence(history)

    @classmethod
    def check_emergency(cls, text: str, history: ClinicalHistoryJSON) -> Tuple[bool, TriageResult]:
        """
        Deterministic safety check. If the patient mentions acute life-threatening emergency
        symptoms during AYUSH intake, immediately halt AYUSH questioning and trigger emergency triage.
        """
        txt = (text or "").lower().strip()
        emergency_tokens = [
            "chest pain", "heart", "left arm", "radiating to arm", "crushing chest",
            "breathlessness", "difficulty breathing", "shortness of breath", "unable to breathe",
            "cold sweat", "profuse sweating", "sudden weakness", "face drooping",
            "slurred speech", "paralysis", "sudden numbness", "stroke", "unconscious",
            "fainting", "syncope", "vomiting blood", "blood in stool", "black stool", "hematemesis",
            "గుండె నొప్పి", "ఆయాసం", "శ్వాస తీసుకోవడంలో ఇబ్బంది", "చల్లని చెమట", "పక్షవాతం", "మాట తడబడటం",
            "రక్తం వాంతి", "మలంలో రక్తం", "స్పృహ తప్పడం",
            "सीने में दर्द", "सांस फूलना", "दम घुटना", "पसीना आना", "लकवा", "मुंह टेढ़ा", "बोलने में दिक्कत",
            "खून की उल्टी", "मल में खून", "बेहोश",
            "ଛାତି ଯନ୍ତ୍ରଣା", "ନିଶ୍ୱାସ କଷ୍ଟ", "ପକ୍ଷାଘାତ", "ରକ୍ତ ବାନ୍ତି", "ଅଚେତ"
        ]
        if any(tok in txt for tok in emergency_tokens):
            complaint = "chest_pain" if any(t in txt for t in ["chest", "heart", "గుండె", "सीने", "ଛାତି"]) else "stroke_symptoms"
            triage = RedFlagRuleEngine.evaluate(chief_complaint=complaint, hpi=history.hpi, past_history=history.past_history)
            triage.flag = "RED"
            triage.priority = True
            triage.reason_codes.append("EMERGENCY_SYMPTOM_DURING_AYUSH")
            triage.recommendation = "EMERGENCY: Acute symptoms detected during intake. Immediate physician emergency care required."
            return True, triage
        return False, history.triage

    @classmethod
    def get_next_question(cls, history: ClinicalHistoryJSON) -> Tuple[Optional[QuestionPrompt], bool, bool]:
        """
        Returns (QuestionPrompt, is_completed, is_review_ready).
        Uses dynamic complaint-specific sequence followed by common baseline.
        """
        lang = history.language or "en"
        answered = set(history.metadata.answered_fields or [])

        if not history.ayush:
            history.ayush = AyushHistory()

        ay = history.ayush

        # 1. Chief Complaint question
        if "ayush_chief_complaint" not in answered:
            cc_def = cls._get_question_by_field("ayush_chief_complaint")
            if cc_def:
                est_seq = cls._build_dynamic_sequence(history)
                return cls._build_prompt(cc_def, lang, current_idx=1, total_count=len(est_seq)), False, False

        # 2. Derive domains if not already stored
        if not ay.complaint_domains:
            ay.complaint_domains = detect_symptom_domains(ay.chief_complaint)

        # 3. Dynamic sequence
        dynamic_seq = cls._build_dynamic_sequence(history)

        # 4. Find first unanswered question
        unanswered = [q for q in dynamic_seq if q["field_name"] not in answered]

        if unanswered:
            next_q = unanswered[0]
            answered_count = len(dynamic_seq) - len(unanswered)
            prompt = cls._build_prompt(
                next_q,
                lang,
                current_idx=min(len(dynamic_seq), answered_count + 1),
                total_count=len(dynamic_seq)
            )
            return prompt, False, False

        # All questions in sequence answered
        is_confirmed = ay.confirmed_by_patient
        return None, is_confirmed, True

    @classmethod
    def apply_ayush_answer(cls, history: ClinicalHistoryJSON, field_name: str, answer_val: str, raw_text: str = ""):
        """Map user answer into structured AyushHistory adhering to safety and patient-reported standards."""
        if not history.ayush:
            history.ayush = AyushHistory()

        ay = history.ayush
        dp = ay.dashavidha_pariksha

        def set_provenance(target_pv: Any, patient_text: str) -> ProvenanceValue:
            existing_clinician = getattr(target_pv, "clinician_assessed", None) if isinstance(target_pv, ProvenanceValue) else None
            return ProvenanceValue(
                patient_reported=patient_text,
                clinician_assessed=existing_clinician,
                ai_summarized=None
            )

        if field_name == "ayush_chief_complaint":
            ay.chief_complaint = answer_val
            history.chief_complaint.text = answer_val
            history.chief_complaint.canonical = answer_val.lower()
            ay.complaint_domains = detect_symptom_domains(answer_val)
            dp.vikriti = set_provenance(
                dp.vikriti,
                f"Current symptoms / changes reported by patient: {answer_val}"
            )

        # ── Complaint-Specific Adaptive Answers (Layer B) ───────────────────
        elif field_name.startswith("digestive_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "digestive_location":
                history.hpi.location = answer_val
            elif field_name == "digestive_duration":
                ay.complaint_history["duration"] = answer_val
            elif field_name == "digestive_sensation":
                ay.complaint_history["character"] = answer_val
                history.hpi.character = answer_val
                ay.agni = set_provenance(ay.agni, f"Patient reports: {answer_val}")
                ay.ahara.appetite = answer_val
                dp.ahara_shakti = set_provenance(dp.ahara_shakti, f"Patient-reported meal intake & digestion: {answer_val}")
            elif field_name == "digestive_food_relation":
                ay.complaint_history["food_relationship"] = answer_val
                ay.ahara.diet_type = f"Food relationship reported: {answer_val}"
                ay.nidana["patient_reported_triggers"] = f"Food trigger: {answer_val}"

        elif field_name.startswith("bowel_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "bowel_nature":
                ay.koshtha = set_provenance(ay.koshtha, f"Patient reports: {answer_val}")
                ay.bowel_habits.consistency = answer_val
                ay.bowel_habits.regularity = "Regular" if "regular" in answer_val.lower() else "Irregular / variable"
            elif field_name == "bowel_duration":
                ay.bowel_habits.frequency = answer_val

        elif field_name.startswith("msk_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "msk_location":
                history.hpi.location = answer_val
            elif field_name == "msk_character":
                history.hpi.character = answer_val
            elif field_name == "msk_aggravating":
                ay.nidana["patient_reported_triggers"] = answer_val
                ay.vihara.daily_routine = f"Routine triggers: {answer_val}"

        elif field_name.startswith("respiratory_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "respiratory_cough_type":
                history.hpi.character = answer_val
            elif field_name == "respiratory_triggers":
                ay.nidana["patient_reported_triggers"] = answer_val
                ay.vihara.daily_routine = f"Triggers: {answer_val}"
                dp.satmya = set_provenance(dp.satmya, f"Patient-reported trigger tolerance: {answer_val}")

        elif field_name.startswith("headache_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "headache_location":
                history.hpi.location = answer_val
            elif field_name == "headache_triggers":
                ay.nidana["patient_reported_triggers"] = answer_val
                ay.vihara.daily_routine = f"Routine factors: {answer_val}"

        elif field_name.startswith("skin_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "skin_location":
                history.hpi.location = answer_val
            elif field_name == "skin_sensation":
                history.hpi.character = answer_val

        elif field_name in ("sleep_issue_type", "sleep_daytime_impact"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "sleep_issue_type":
                ay.sleep.duration_hours = answer_val
                ay.sleep.quality = answer_val
            elif field_name == "sleep_daytime_impact":
                ay.complaint_history["daytime_impact"] = answer_val

        elif field_name.startswith("fever_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "fever_pattern":
                history.hpi.character = answer_val

        elif field_name.startswith("general_"):
            ay.complaint_history[field_name] = answer_val
            if field_name == "general_impact":
                dp.sara = set_provenance(dp.sara, f"Patient reports daily impact: {answer_val}")

        # ── Common Baseline Fields (Layer A) ─────────────────────────────────
        elif field_name == "prakriti_tendencies":
            dp.prakriti = set_provenance(
                dp.prakriti,
                f"Patient reports physical tendencies: {answer_val} (Comprehensive assessment not performed)"
            )

        elif field_name == "agni":
            ay.agni = set_provenance(ay.agni, f"Patient reports: {answer_val}")
            ay.ahara.appetite = answer_val
            dp.ahara_shakti = set_provenance(
                dp.ahara_shakti,
                f"Patient-reported meal intake & digestion: {answer_val}"
            )

        elif field_name == "koshtha":
            ay.koshtha = set_provenance(ay.koshtha, f"Patient reports: {answer_val}")
            ay.bowel_habits.consistency = answer_val
            ay.bowel_habits.regularity = "Regular" if "regular" in answer_val.lower() else "Irregular / variable"

        elif field_name == "ahara_pattern":
            ay.ahara.diet_type = answer_val
            ay.ahara.meal_regularity = "Regular" if "regular" in answer_val.lower() else "Irregular"

        elif field_name == "sleep_pattern":
            ay.sleep.duration_hours = answer_val
            ay.sleep.quality = "Sound" if "sound" in answer_val.lower() else "Disturbed / Poor"

        elif field_name == "vyayama_shakti":
            ay.vihara.physical_activity = answer_val
            dp.vyayama_shakti = set_provenance(
                dp.vyayama_shakti,
                f"Patient-reported physical capacity: {answer_val}"
            )

        elif field_name == "satmya":
            dp.satmya = set_provenance(
                dp.satmya,
                f"Patient-reported tolerance: {answer_val}"
            )

        elif field_name == "sattva":
            dp.sattva = set_provenance(
                dp.sattva,
                f"Patient-reported emotional wellbeing & stress response: {answer_val}"
            )

        elif field_name == "samhanana_build":
            dp.samhanana = set_provenance(
                dp.samhanana,
                f"Patient-reported body build: {answer_val}"
            )
            dp.pramana = set_provenance(
                dp.pramana,
                "Normal proportionate build" if "medium" in answer_val.lower() else f"Body frame reported as: {answer_val}"
            )

        elif field_name == "sara_vitality":
            dp.sara = set_provenance(
                dp.sara,
                f"Patient-reported physical vitality & energy: {answer_val}"
            )

        elif field_name == "nidana_factors":
            ay.nidana["patient_reported_triggers"] = answer_val
            ay.vihara.daily_routine = answer_val

        # Profile-derived parameters
        if not dp.vaya.patient_reported or dp.vaya.patient_reported == "Not reported":
            dp.vaya = set_provenance(dp.vaya, "Adult (profile-derived)")

        if field_name not in history.metadata.answered_fields:
            history.metadata.answered_fields.append(field_name)

        # Track actual question ID presented and answered (not DB fields)
        if field_name not in history.metadata.answered_questions:
            history.metadata.answered_questions.append(field_name)
        history.metadata.completed_questions = len(history.metadata.answered_questions)

    @classmethod
    def get_review_summary(cls, history: ClinicalHistoryJSON, lang: str = "en") -> Dict[str, Any]:
        """Prepares a patient-friendly summary list for the review confirmation screen."""
        if not history.ayush:
            return {"items": [], "confirmed": False}

        ay = history.ayush
        dp = ay.dashavidha_pariksha

        field_labels = {
            "en": {
                "concern": "Main Health Concern",
                "location": "Symptom Location",
                "duration": "Duration",
                "character": "Symptom Character",
                "food_relation": "Food Relationship",
                "prakriti": "Usual Body Characteristics",
                "agni": "Digestion & Appetite",
                "koshtha": "Bowel Habits",
                "ahara": "Food Habits",
                "sleep": "Night Sleep",
                "vyayama": "Physical Activity",
                "satmya": "Weather & Food Tolerance",
                "sattva": "Stress & Wellbeing",
                "samhanana": "Body Build",
                "sara": "Physical Stamina",
                "nidana": "Contributing Daily Habits"
            },
            "te": {
                "concern": "ప్రధాన ఆరోగ్య సమస్య",
                "location": "నొప్పి / సమస్య ఉన్న భాగం",
                "duration": "సమస్య వ్యవధి",
                "character": "నొప్పి / అసౌకర్య స్వభావం",
                "food_relation": "ఆహార సంబంధం",
                "prakriti": "సహజ శరీర లక్షణాలు",
                "agni": "ఆకలి మరియు జీర్ణశక్తి",
                "koshtha": "మలవిసర్జన స్వభావం",
                "ahara": "ఆహారపు అలవాటు",
                "sleep": "రాత్రి నిద్ర",
                "vyayama": "శారీరక శ్రమ / వ్యాయామం",
                "satmya": "వాతావరణ / ఆహార సర్దుబాటు",
                "sattva": "మానసిక స్థైర్యం & ఒత్తిడి",
                "samhanana": "శరీర నిర్మాణం",
                "sara": "శారీరక బలం & ఉత్సాహం",
                "nidana": "సమస్యను పెంచే అలవాట్లు"
            },
            "hi": {
                "concern": "मुख्य स्वास्थ्य समस्या",
                "location": "तकलीफ की जगह",
                "duration": "अवधि",
                "character": "तकलीफ का प्रकार",
                "food_relation": "भोजन से संबंध",
                "prakriti": "स्वाभाविक शारीरिक प्रवृत्तियां",
                "agni": "भूख और पाचन शक्ति",
                "koshtha": "पेट साफ होने की प्रकृति",
                "ahara": "खान-पान की शैली",
                "sleep": "रात की नींद",
                "vyayama": "शारीरिक व्यायाम क्षमता",
                "satmya": "मौसम / भोजन सहनशीलता",
                "sattva": "मानसिक सहनशक्ति व तनाव",
                "samhanana": "शारीरिक बनावट",
                "sara": "शारीरिक शक्ति व ऊर्जा",
                "nidana": "समस्या बढ़ाने वाले कारण"
            },
            "or": {
                "concern": "ମୁଖ୍ୟ ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା",
                "location": "ଅସୁବିଧାର ସ୍ଥାନ",
                "duration": "ସମୟ",
                "character": "ଲକ୍ଷଣର ପ୍ରକାର",
                "food_relation": "ଖାଦ୍ୟ ସମ୍ପର୍କ",
                "prakriti": "ପ୍ରାକୃତିକ ଶାରୀରିକ ଲକ୍ଷଣ",
                "agni": "ଭୋକ ଏବଂ ହଜମ ଶକ୍ତି",
                "koshtha": "ପେଟ ସଫା ହେବାର ପ୍ରବୃତ୍ତି",
                "ahara": "ଖାଦ୍ୟାଭ୍ୟାସ",
                "sleep": "ରାତିର ନିଦ",
                "vyayama": "ଶାରୀରିକ ପରିଶ୍ରମ ଶକ୍ତି",
                "satmya": "ପାଗ ଓ ଖାଦ୍ୟ ସହନଶୀଳତା",
                "sattva": "ମାନସିକ ଧୈର୍ଯ୍ୟ",
                "samhanana": "ଶରୀର ଗଠନ",
                "sara": "ଶାରୀରିକ ଶକ୍ତି",
                "nidana": "ସମସ୍ୟା ବଢ଼ାଉଥିବା ଅଭ୍ୟାସ"
            }
        }
        labels = field_labels.get(lang, field_labels["en"])

        def val_str(v: Any) -> str:
            if isinstance(v, ProvenanceValue):
                return v.patient_reported or v.get_effective_value()
            return str(v or "Not reported")

        items = [
            {"label": labels["concern"], "value": ay.chief_complaint},
        ]

        # Add complaint-specific items if reported
        ch = ay.complaint_history
        for k, v in ch.items():
            if "location" in k and v:
                items.append({"label": labels["location"], "value": v})
            elif "duration" in k and v:
                items.append({"label": labels["duration"], "value": v})
            elif ("sensation" in k or "character" in k or "nature" in k or "cough_type" in k) and v:
                items.append({"label": labels["character"], "value": v})
            elif "food" in k and v:
                items.append({"label": labels["food_relation"], "value": v})

        # Baseline items
        baseline_items = [
            {"label": labels["prakriti"], "value": val_str(dp.prakriti).replace("Patient reports physical tendencies: ", "").replace(" (Comprehensive assessment not performed)", "").replace("Patient-reported characteristics — comprehensive assessment not performed", "Usual physical tendencies reported")},
            {"label": labels["agni"], "value": val_str(ay.agni).replace("Patient reports: ", "").replace("Patient reports digestion: ", "")},
            {"label": labels["koshtha"], "value": val_str(ay.koshtha).replace("Patient reports: ", "").replace("Patient reports bowel habits: ", "")},
            {"label": labels["ahara"], "value": ay.ahara.diet_type},
            {"label": labels["sleep"], "value": ay.sleep.duration_hours},
            {"label": labels["vyayama"], "value": ay.vihara.physical_activity},
            {"label": labels["satmya"], "value": val_str(dp.satmya).replace("Patient-reported tolerance: ", "")},
            {"label": labels["sattva"], "value": val_str(dp.sattva).replace("Patient-reported emotional wellbeing & stress response: ", "")},
            {"label": labels["samhanana"], "value": val_str(dp.samhanana).replace("Patient-reported body build: ", "")},
            {"label": labels["sara"], "value": val_str(dp.sara).replace("Patient-reported physical vitality & energy: ", "").replace("Normal everyday physical vitality reported", "Everyday normal vitality reported")},
            {"label": labels["nidana"], "value": ay.nidana.get("patient_reported_triggers", "Not reported")}
        ]
        items.extend(baseline_items)

        return {
            "items": [it for it in items if it["value"] and it["value"] != "Not reported"],
            "confirmed": ay.confirmed_by_patient,
            "system": ay.system,
            "patient_id": history.patient_id,
            "visit_id": history.visit_id
        }

    @classmethod
    def confirm_history(cls, history: ClinicalHistoryJSON) -> ClinicalHistoryJSON:
        """Finalizes AYUSH history after patient verification."""
        if not history.ayush:
            history.ayush = AyushHistory()

        history.ayush.confirmed_by_patient = True
        history.ayush.confirmed_at = datetime.utcnow().isoformat()
        history.metadata.completed = True
        history.metadata.interview_status = "COMPLETED"
        return history
