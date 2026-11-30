import asyncio
import os
import re
import edge_tts

TELUGU_TEST_PHRASES = [
    # Normal Clinical Questions
    ("Q1_Chief_Complaint", "నమస్కారం! ఈరోజు మీకు ఉన్న ప్రధాన ఆరోగ్య సమస్య ఏమిటి?"),
    ("Q2_Duration", "ఈ సమస్య మీకు ఎన్ని రోజులుగా ఉంది?"),
    ("Q3_Pain_Location", "మీకు నొప్పి శరీరంలో ఎక్కడ ఉంది?"),
    ("Q4_Severity_Scale", "మీ అసౌకర్యం లేదా నొప్పి తీవ్రత సున్నా నుండి పది వరకు ఎంత ఉంది?"),
    ("Q5_Fever", "మీకు జ్వరం లేదా ఒళ్ళు వెచ్చగా అనిపిస్తుందా?"),
    ("Q6_Cough", "మీకు దగ్గు లేదా జలుబు ఉందా?"),
    ("Q7_Breathing", "మీకు శ్వాస తీసుకోవడంలో ఇబ్బంది లేదా ఆయాసం ఉందా?"),
    ("Q8_Aggravating", "ఏ పనులు చేసినప్పుడు లేదా ఏ ఆహారం తీసుకున్నప్పుడు ఈ సమస్య ఎక్కువవుతుంది?"),
    ("Q9_Relieving", "ఏమి చేసినప్పుడు మీకు ఉపశమనం లేదా నయం అనిపిస్తుంది?"),
    ("Q10_Vomiting", "మీకు వాంతులు లేదా వికారం వంటి ఇబ్బందులు ఏమైనా ఉన్నాయా?"),
    
    # Medical History Questions
    ("H1_Past_Medical", "మీకు ఇంతకు ముందు బీపీ, షుగర్ లేదా గుండె సంబంధిత వ్యాధులు ఏమైనా ఉన్నాయా?"),
    ("H2_Medications", "మీరు ప్రస్తుతం ప్రతిరోజూ ఏవైనా మందులు లేదా టాబ్లెట్లు వాడుతున్నారా?"),
    ("H3_Allergies", "మీకు ఏవైనా నిర్దిష్ట మందులు లేదా ఆహార పదార్థాలకు అలర్జీ ఉందా?"),
    ("H4_Surgeries", "గతంలో మీకు ఏమైనా ఆపరేషన్లు లేదా సర్జరీలు జరిగాయా?"),
    ("H5_Family_History", "మీ కుటుంబంలో ఎవరికైనా ఇలాంటి దీర్ఘకాలిక ఆరోగ్య సమస్యలు ఉన్నాయా?"),
    
    # AYUSH Questions
    ("A1_Prakriti", "మీ సహజ శరీర లక్షణాలు ఎలా ఉంటాయి? చలి త్వరగా వేస్తుందా లేదా వేడి ఎక్కువగా తెలుస్తుందా?"),
    ("A2_Agni", "మీ జీర్ణక్రియ మరియు ఆకలి ఎలా ఉంటుంది? సమయానికి ఆకలి వేస్తుందా?"),
    ("A3_Koshtha", "మీకు రోజూ మలవిసర్జన సాఫీగా అవుతుందా లేదా మలబద్ధకం ఉందా?"),
    ("A4_Ahara", "మీ ఆహారపు అలవాట్లు ఎలా ఉంటాయి? శాకాహారమా లేక మాంసాహారమా?"),
    ("A5_Vihara", "మీరు రోజూ రాత్రి ఎన్ని గంటలు నిద్రపోతారు? వ్యాయామం చేస్తారా?"),
    
    # Red-Flag Emergency Messages
    ("E1_Emergency_Chest_Pain", "అత్యవసర సమాచారం: మీ లక్షణాలకు వెంటనే వైద్య సహాయం అవసరం. దయచేసి వెంటనే సమీపంలోని వైద్య సిబ్బందిని సంప్రదించండి."),
    ("E2_Emergency_Triage", "అత్యవసర పరిస్థితి గుర్తించబడింది. సాధారణ ప్రశ్నలు నిలిపివేయబడ్డాయి. డాక్టర్ మీకు వెంటనే సహాయం చేస్తారు."),
    
    # Review & Confirmation
    ("R1_Review", "మీరు తెలిపిన సమాచారాన్ని ఒకసారి సరిచూసుకోండి. సరైనదైతే నిర్ధారించి డాక్టర్‌కు సమర్పించండి."),
    ("R2_Confirmed", "ధన్యవాదాలు! మీ ఆరోగ్య వివరాలు విజయవంతంగా డాక్టర్‌కు సమర్పించబడ్డాయి.")
]

def normalize_telugu_tts(text: str) -> str:
    """Normalize Telugu clinical text for natural and clear pronunciation."""
    # 1. Remove emojis and markdown formatting
    cleaned = re.sub(r"[\*\_`#\[\]\(\)\{\}]", " ", text)
    # Remove emojis
    cleaned = re.sub(r"[^\u0C00-\u0C7F\u0020-\u007E\u0900-\u097F\.,\?!:;'\-/\"]+", " ", cleaned)
    
    # 2. Medical Abbreviations & Numbers Normalization in Telugu
    replacements = [
        (r"\bBP\b", "బీపీ"),
        (r"\bSugar\b", "షుగర్"),
        (r"\bECG\b", "ఈసీజీ"),
        (r"\bOPD\b", "ఓపీడీ"),
        (r"\bAI\b", "ఏఐ"),
        (r"\b0\s*-\s*10\b", "సున్నా నుండి పది"),
        (r"\b0\s*నుండి\s*10\b", "సున్నా నుండి పది"),
        (r"\b1\s*-\s*2\b", "ఒకటి నుండి రెండు"),
        (r"\b2\s*-\s*3\b", "రెండు నుండి మూడు"),
        (r"\bmg\b", "మిల్లీగ్రాములు"),
        (r"\bml\b", "మిల్లీలీటర్లు"),
        (r"\s+", " ")
    ]
    for pattern, repl in replacements:
        cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
    
    return cleaned.strip()

async def run_suite():
    os.makedirs("scratch/telugu_audio_test", exist_ok=True)
    print("Testing Telugu TTS Suite with te-IN-ShrutiNeural at rate=+0%...")
    for key, text in TELUGU_TEST_PHRASES:
        norm_text = normalize_telugu_tts(text)
        tts = edge_tts.Communicate(norm_text, voice="te-IN-ShrutiNeural", rate="+0%", pitch="+0Hz")
        out_path = f"scratch/telugu_audio_test/{key}.mp3"
        await tts.save(out_path)
        size = os.path.getsize(out_path)
        print(f"[PASS] {key}: {size} bytes")
    print("\nAll 24 Telugu test phrases synthesized successfully!")

if __name__ == "__main__":
    asyncio.run(run_suite())
