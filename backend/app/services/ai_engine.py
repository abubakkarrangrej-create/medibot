import json
import os
import urllib.request
from typing import Optional

MEDICAL_DISCLAIMER = (
    "MediBot provides AI-powered health education and triage guidance, not a formal medical diagnosis "
    "or prescription. Consult a licensed clinician for personalized medical care."
)

URGENT_PATTERNS = [
    {
        "keywords": ["chest pain", "chest tightness", "pressure in chest", "pain radiating to arm", "heart attack"],
        "reason": "Chest pain or pressure can indicate an acute cardiac event.",
        "specialty": "Cardiology",
    },
    {
        "keywords": ["shortness of breath", "can't breathe", "difficulty breathing", "trouble breathing", "gasping"],
        "reason": "Sudden or severe breathing difficulty requires urgent respiratory evaluation.",
        "specialty": "Pulmonology",
    },
    {
        "keywords": ["slurred speech", "face drooping", "one side weak", "sudden numbness", "stroke"],
        "reason": "Sudden facial droop, limb weakness, or speech difficulty are warning signs of stroke.",
        "specialty": "Neurology",
    },
    {
        "keywords": ["suicidal", "hurt myself", "end my life", "self harm"],
        "reason": "Immediate crisis support is essential for your safety.",
        "specialty": "Psychiatry",
    },
    {
        "keywords": ["severe bleeding", "uncontrolled bleeding", "anaphylaxis", "throat swelling", "unconscious"],
        "reason": "Severe bleeding, airway swelling, or loss of consciousness requires emergency intervention.",
        "specialty": "General Medicine",
    },
]

CLINICAL_TOPICS = [
    {
        "id": "cardiovascular",
        "specialty": "Cardiology",
        "triage": "moderate",
        "keywords": ["blood pressure", "hypertension", "bp", "palpitation", "racing heart", "heart rate", "pulse", "cholesterol"],
        "summary": (
            "Cardiovascular symptoms and blood pressure fluctuations benefit from consistent home tracking "
            "and a structured clinical review."
        ),
        "guidance": [
            "Measure resting blood pressure twice daily after sitting quietly for 5 minutes with feet flat.",
            "Limit sodium intake (<2,300 mg/day), stay hydrated, and avoid sudden spikes in caffeine or nicotine.",
            "Bring a 7-day log of your systolic/diastolic readings and resting heart rate to your physician.",
        ],
        "red_flags": ["Chest pain or pressure", "Dizziness or fainting", "Systolic BP >= 180 or Diastolic BP >= 120 mmHg"],
        "follow_ups": ["Check my blood pressure trends", "Book a Cardiology consultation", "What lifestyle steps lower BP?"],
    },
    {
        "id": "endocrine",
        "specialty": "Endocrinology",
        "triage": "routine",
        "keywords": ["diabetes", "blood sugar", "glucose", "a1c", "insulin", "thyroid", "excessive thirst", "frequent urination"],
        "summary": (
            "Blood glucose and metabolic patterns are best managed by pairing meal timing, steady physical activity, "
            "and periodic lab reviews (such as HbA1c)."
        ),
        "guidance": [
            "Log fasting glucose (target typically 70-99 mg/dL for non-diabetic adults) and 2-hour post-meal readings.",
            "Pair complex carbohydrates with lean protein and fiber to smooth post-meal glucose spikes.",
            "Schedule routine HbA1c and thyroid panels if you notice persistent fatigue or unexplained weight shifts.",
        ],
        "red_flags": ["Blood glucose > 300 mg/dL with nausea", "Confusion or fruity breath odor", "Severe hypoglycemia (< 54 mg/dL)"],
        "follow_ups": ["Analyze my glucose readings", "Find an Endocrinologist", "Healthy low-glycemic meal tips"],
    },
    {
        "id": "respiratory",
        "specialty": "Pulmonology",
        "triage": "moderate",
        "keywords": ["cough", "wheezing", "asthma", "spo2", "oxygen", "bronchitis", "phlegm", "sinus"],
        "summary": (
            "Persistent cough, wheezing, or lowered oxygen saturation can stem from airway inflammation, allergies, "
            "or viral/bacterial respiratory infections."
        ),
        "guidance": [
            "Monitor blood oxygen (SpO2); typical healthy resting values are 95%-100%.",
            "Stay well hydrated with warm fluids and use cool-mist humidification to soothe irritated airways.",
            "Avoid smoke, dust, and known allergens, and review any inhaler technique with a clinician.",
        ],
        "red_flags": ["SpO2 dropping below 92%", "Bluish lips or nail beds", "Worsening shortness of breath at rest"],
        "follow_ups": ["Review my SpO2 history", "Find a Pulmonologist", "When does a cough need antibiotics?"],
    },
    {
        "id": "neurology",
        "specialty": "Neurology",
        "triage": "routine",
        "keywords": ["headache", "migraine", "dizzy", "vertigo", "insomnia", "sleep", "tingling", "memory"],
        "summary": (
            "Headaches, migraines, and sleep disturbances often respond to trigger tracking, hydration, and targeted "
            "preventive therapy when frequent."
        ),
        "guidance": [
            "Keep a brief headache & sleep diary noting duration, light/sound sensitivity, and potential triggers.",
            "Maintain consistent sleep/wake windows (7-9 hours) and limit screens 45 minutes before bed.",
            "Avoid overusing acute pain relievers (>10 days/month) to prevent medication-overuse headaches.",
        ],
        "red_flags": ["Sudden 'thunderclap' worst headache", "Fever with neck stiffness", "Vision loss or weakness"],
        "follow_ups": ["Check my sleep metrics", "Book a Neurology visit", "How can I prevent migraines?"],
    },
    {
        "id": "dermatology",
        "specialty": "Dermatology",
        "triage": "routine",
        "keywords": ["rash", "skin", "itch", "eczema", "acne", "hives", "mole", "psoriasis"],
        "summary": (
            "Skin rashes, hives, and chronic irritation are frequently linked to contact allergens, barrier dryness, "
            "or inflammatory dermatologic conditions."
        ),
        "guidance": [
            "Switch temporarily to fragrance-free cleansers and ceramide-rich moisturizers.",
            "Avoid scratching or applying unprescribed potent topical steroids on sensitive areas.",
            "Take clear, well-lit photos over several days so a dermatologist can observe progression.",
        ],
        "red_flags": ["Rapidly spreading hives with lip/tongue swelling", "Blistering skin with fever", "Asymmetric changing mole"],
        "follow_ups": ["Book a Dermatologist", "Is telehealth good for skin rashes?", "Gentle skincare routine tips"],
    },
    {
        "id": "gastro",
        "specialty": "Gastroenterology",
        "triage": "routine",
        "keywords": ["stomach", "acid reflux", "heartburn", "nausea", "bloating", "diarrhea", "constipation", "abdomen"],
        "summary": (
            "Digestive discomfort such as reflux, bloating, or altered bowel habits often improves with dietary timing "
            "adjustments and targeted medical evaluation if persistent."
        ),
        "guidance": [
            "Eat smaller, balanced meals and avoid lying flat within 2-3 hours after eating if reflux is present.",
            "Rehydrate with water and oral electrolyte solutions if experiencing loose stools.",
            "Track trigger foods (spicy, high-fat, dairy, or carbonated drinks) for one week.",
        ],
        "red_flags": ["Severe localized abdominal pain", "Black or bloody stools", "Persistent vomiting preventing fluids"],
        "follow_ups": ["Find a Gastroenterologist", "Reflux lifestyle checklist", "When should I get a GI checkup?"],
    },
    {
        "id": "mental_health",
        "specialty": "Psychiatry",
        "triage": "routine",
        "keywords": ["anxiety", "stress", "depressed", "panic", "burnout", "overwhelmed", "mood", "sad"],
        "summary": (
            "Persistent stress, anxiety, or low mood deserves compassionate, evidence-based care combining behavioral "
            "strategies and professional mental health support."
        ),
        "guidance": [
            "Practice paced breathing (4-second inhale, 6-second exhale) during acute stress spikes.",
            "Protect daily anchors: morning daylight exposure, gentle movement, and regular meals.",
            "Consider scheduling a confidential telehealth session with a licensed therapist or psychiatrist.",
        ],
        "red_flags": ["Thoughts of self-harm", "Inability to care for basic needs", "Severe panic with chest pain"],
        "follow_ups": ["Find a Psychiatrist", "Guided stress-reduction plan", "How does telehealth therapy work?"],
    },
    {
        "id": "orthopedics",
        "specialty": "Orthopedics",
        "triage": "routine",
        "keywords": ["joint", "knee", "back pain", "shoulder", "sprain", "muscle", "arthritis", "neck pain"],
        "summary": (
            "Musculoskeletal aches and joint stiffness benefit from ergonomic posture adjustments, graded mobility work, "
            "and orthopedic assessment if pain persists beyond 2 weeks."
        ),
        "guidance": [
            "Use brief cold packs (15 mins) for acute swelling or gentle heat for chronic muscular stiffness.",
            "Avoid high-impact loading while painful, while maintaining gentle range-of-motion movement.",
            "Evaluate workstation ergonomics if neck or lower-back pain worsens after sitting.",
        ],
        "red_flags": ["Inability to bear weight", "Numbness/tingling down legs or arms", "Visible joint deformity"],
        "follow_ups": ["Find an Orthopedic specialist", "Desk ergonomics checklist", "Safe stretching guidelines"],
    },
    {
        "id": "general_med",
        "specialty": "General Medicine",
        "triage": "routine",
        "keywords": ["fever", "cold", "flu", "fatigue", "tired", "vitamin", "checkup", "preventive", "vaccine", "health"],
        "summary": (
            "General systemic symptoms like mild fever, fatigue, or preventive wellness questions are ideal to review "
            "with a Primary Care / General Medicine physician."
        ),
        "guidance": [
            "Prioritize rest, steady fluid intake, and temperature monitoring if you have a mild viral illness.",
            "Annual wellness labs (CBC, lipid panel, metabolic panel, vitamin D/B12) give a clear baseline.",
            "Review your MediBot Health Data tab regularly to spot gradual changes in vitals or sleep.",
        ],
        "red_flags": ["Fever >= 103°F (39.4°C) or lasting > 3 days", "Severe confusion", "Signs of dehydration"],
        "follow_ups": ["Summarize my latest health metrics", "Book a Primary Care checkup", "Preventive screening checklist"],
    },
]


def _build_vitals_context(latest_metric: Optional[dict], user_profile: Optional[dict]) -> tuple[list[str], list[str]]:
    """Inspect latest patient vitals and profile for personalized clinical context."""
    observations = []
    alerts = []

    if user_profile:
        if user_profile.get("chronic_conditions"):
            observations.append(f"Recorded conditions: {user_profile['chronic_conditions']}")
        if user_profile.get("allergies"):
            observations.append(f"Known allergies: {user_profile['allergies']}")

    if latest_metric:
        sys_bp = latest_metric.get("systolic_bp")
        dia_bp = latest_metric.get("diastolic_bp")
        hr = latest_metric.get("heart_rate")
        glucose = latest_metric.get("blood_glucose")
        spo2 = latest_metric.get("spo2")
        sleep = latest_metric.get("sleep_hours")

        if sys_bp and dia_bp:
            observations.append(f"Latest BP: {sys_bp}/{dia_bp} mmHg")
            if sys_bp >= 140 or dia_bp >= 90:
                alerts.append(f"Your latest blood pressure ({sys_bp}/{dia_bp} mmHg) is above the typical 120/80 target range.")
        if hr:
            observations.append(f"Resting HR: {hr} bpm")
            if hr > 100 or hr < 50:
                alerts.append(f"Resting heart rate ({hr} bpm) is outside the standard 60-100 bpm adult resting range.")
        if glucose:
            observations.append(f"Blood glucose: {glucose} mg/dL")
            if glucose >= 126:
                alerts.append(f"Latest blood glucose ({glucose} mg/dL) is elevated if measured while fasting.")
        if spo2:
            observations.append(f"SpO2: {spo2}%")
            if spo2 < 95:
                alerts.append(f"Latest SpO2 ({spo2}%) is slightly below the usual 95-100% baseline.")
        if sleep is not None:
            observations.append(f"Sleep: {sleep} hrs")
            if sleep < 6.0:
                alerts.append(f"Recent sleep ({sleep} hrs) is below the 7-9 hour adult recommendation.")

    return observations, alerts


VALID_SPECIALTIES = (
    "Cardiology",
    "Endocrinology",
    "Pulmonology",
    "Neurology",
    "Dermatology",
    "Gastroenterology",
    "Psychiatry",
    "Orthopedics",
    "General Medicine",
)
_SPECIALTY_MAP = {s.lower(): s for s in VALID_SPECIALTIES}
_TRIAGE_MAP = {
    "info": "info",
    "low": "routine",
    "routine": "routine",
    "moderate": "moderate",
    "medium": "moderate",
    "high": "urgent",
    "urgent": "urgent",
    "emergency": "urgent",
}


def _coerce_string_list(value, limit: int = 3) -> list[str]:
    """Normalize an LLM field into a bounded list of non-empty strings."""
    if isinstance(value, list):
        items = [str(item).strip() for item in value if str(item).strip()]
    elif isinstance(value, str) and value.strip():
        items = [line.lstrip("-• ").strip() for line in value.splitlines() if line.strip()]
    else:
        items = []
    return items[:limit]


def _normalize_llm_payload(parsed: object, engine_name: str) -> Optional[dict]:
    """Validate and normalize structured JSON returned by an external LLM."""
    if not isinstance(parsed, dict):
        return None
    reply = str(parsed.get("reply") or "").strip()
    if not reply:
        return None

    raw_triage = str(parsed.get("triage_level") or "routine").strip().lower()
    triage_level = _TRIAGE_MAP.get(raw_triage, "routine")

    raw_spec = str(parsed.get("recommended_specialty") or "General Medicine").strip().lower()
    recommended_specialty = _SPECIALTY_MAP.get(raw_spec, "General Medicine")

    return {
        "reply": reply,
        "triage_level": triage_level,
        "recommended_specialty": recommended_specialty,
        "guidance": _coerce_string_list(parsed.get("guidance"), limit=3),
        "red_flags": _coerce_string_list(parsed.get("red_flags"), limit=3),
        "follow_ups": _coerce_string_list(parsed.get("follow_ups"), limit=3),
        "engine": engine_name,
    }


def _call_openai_compatible_chat(
    url: str,
    api_key: str,
    model: str,
    messages: list[dict],
    engine_name: str,
    timeout: int = 15,
) -> Optional[dict]:
    """Query an OpenAI-compatible chat completions endpoint (Groq or OpenAI)."""
    try:
        payload = {
            "model": model,
            "response_format": {"type": "json_object"},
            "messages": messages,
            "temperature": 0.3,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": "MediBot/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(body["choices"][0]["message"]["content"])
            return _normalize_llm_payload(parsed, engine_name)
    except Exception:
        return None


def _try_external_llm(
    message: str,
    context_summary: str,
    history: Optional[list[dict]] = None,
) -> Optional[dict]:
    """Optionally query Groq, Gemini, or OpenAI if API keys are configured in environment."""
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    system_prompt = (
        "You are MediBot, an AI healthcare information assistant. Provide empathetic, accurate, structured "
        "educational health information. Never prescribe controlled treatments or claim certainty. "
        "Always return valid JSON with keys: reply (markdown string), triage_level ('info'|'routine'|'moderate'|'urgent'), "
        "recommended_specialty (one of: Cardiology, Endocrinology, Pulmonology, Neurology, Dermatology, "
        "Gastroenterology, Psychiatry, Orthopedics, General Medicine), guidance (list of 3 short strings), "
        "red_flags (list of 2-3 strings), follow_ups (list of 3 short strings)."
    )
    user_prompt = f"Patient context: {context_summary}\n\nUser question: {message}"

    chat_messages = [{"role": "system", "content": system_prompt}]
    if history:
        for turn in history[-6:]:
            role = "assistant" if turn.get("role") == "assistant" else "user"
            content = str(turn.get("content") or "").strip()
            if content:
                chat_messages.append({"role": role, "content": content})
    chat_messages.append({"role": "user", "content": user_prompt})

    if groq_key:
        result = _call_openai_compatible_chat(
            "https://api.groq.com/openai/v1/chat/completions",
            groq_key,
            groq_model,
            chat_messages,
            "groq-api",
        )
        if result:
            return result

    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            history_text = ""
            if history:
                turns = [
                    f"{'Assistant' if t.get('role') == 'assistant' else 'User'}: {t.get('content', '')}"
                    for t in history[-6:]
                    if str(t.get("content") or "").strip()
                ]
                if turns:
                    history_text = "Recent conversation:\n" + "\n".join(turns) + "\n\n"
            payload = {
                "contents": [{"parts": [{"text": f"{system_prompt}\n\n{history_text}{user_prompt}"}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "MediBot/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(raw_text)
                result = _normalize_llm_payload(parsed, "gemini-api")
                if result:
                    return result
        except Exception:
            pass

    if openai_key:
        result = _call_openai_compatible_chat(
            "https://api.openai.com/v1/chat/completions",
            openai_key,
            "gpt-4o-mini",
            chat_messages,
            "openai-api",
        )
        if result:
            return result

    return None


def generate_health_response(
    user_message: str,
    latest_metric: Optional[dict] = None,
    user_profile: Optional[dict] = None,
    history: Optional[list[dict]] = None,
) -> dict:
    """Analyze user query with vitals context and return structured AI healthcare assistance."""
    text_lower = user_message.lower().strip()
    observations, vitals_alerts = _build_vitals_context(latest_metric, user_profile)

    # 1. Immediate emergency red-flag screening always takes priority
    for urgent in URGENT_PATTERNS:
        if any(kw in text_lower for kw in urgent["keywords"]):
            content = (
                f"**Urgent Safety Notice:** {urgent['reason']}\n\n"
                "Please seek **immediate emergency medical care** (call local emergency services such as **911** "
                "or go to the nearest Emergency Department). If you are experiencing severe crisis distress, "
                "you can also call or text **988** (US/Canada) or your local crisis hotline immediately.\n\n"
                f"_{MEDICAL_DISCLAIMER}_"
            )
            return {
                "reply": content,
                "triage_level": "urgent",
                "recommended_specialty": urgent["specialty"],
                "metadata": {
                    "engine": "clinical-triage-guard",
                    "guidance": [
                        "Do not drive yourself if experiencing dizziness, chest pressure, or severe breathing trouble.",
                        "Keep your current medication list and allergy info ready for emergency responders.",
                    ],
                    "red_flags": [urgent["reason"]],
                    "vitals_observations": observations,
                    "follow_ups": ["Find nearest emergency-affiliated specialists", "View my allergy & blood type card"],
                    "disclaimer": MEDICAL_DISCLAIMER,
                },
            }

    # 2. Optional live external LLM if API key is configured
    context_summary = "; ".join(observations) if observations else "No recent vitals recorded"
    external = _try_external_llm(user_message, context_summary, history=history)
    if external:
        return {
            "reply": f"{external['reply']}\n\n_{MEDICAL_DISCLAIMER}_",
            "triage_level": external.get("triage_level", "routine"),
            "recommended_specialty": external.get("recommended_specialty", "General Medicine"),
            "metadata": {
                "engine": external.get("engine", "external-llm"),
                "guidance": external.get("guidance", []),
                "red_flags": external.get("red_flags", []),
                "vitals_observations": observations,
                "vitals_alerts": vitals_alerts,
                "follow_ups": external.get("follow_ups", []),
                "disclaimer": MEDICAL_DISCLAIMER,
            },
        }

    # 3. Special handling when user explicitly asks to review their metrics / vitals
    if any(phrase in text_lower for phrase in ["my metric", "my vitals", "my health data", "my trend", "my reading", "analyze my"]):
        if latest_metric:
            alerts_block = (
                "\n\n**Notable Patterns:**\n" + "\n".join(f"- {a}" for a in vitals_alerts)
                if vitals_alerts
                else "\n\nYour most recent recorded vitals fall within typical resting reference ranges."
            )
            spec = "Cardiology" if any("blood pressure" in a.lower() or "heart rate" in a.lower() for a in vitals_alerts) else "General Medicine"
            reply = (
                f"**Personalized Health Metrics Snapshot** (as of {latest_metric.get('recorded_at', 'latest entry')}):\n"
                + "\n".join(f"- {obs}" for obs in observations)
                + alerts_block
                + f"\n\n_{MEDICAL_DISCLAIMER}_"
            )
            return {
                "reply": reply,
                "triage_level": "moderate" if vitals_alerts else "info",
                "recommended_specialty": spec,
                "metadata": {
                    "engine": "medibot-clinical-nlp",
                    "guidance": [
                        "Continue logging vitals consistently at the same time each morning for accurate trend lines.",
                        "Share your 14-day trend export during your next medical appointment.",
                    ],
                    "red_flags": ["Sudden BP >= 180/120 mmHg", "SpO2 < 92%", "Unexplained chest discomfort"],
                    "vitals_observations": observations,
                    "vitals_alerts": vitals_alerts,
                    "follow_ups": [f"Book a {spec} appointment", "What is a healthy resting heart rate?", "Tips for lowering blood pressure"],
                    "disclaimer": MEDICAL_DISCLAIMER,
                },
            }

    # 4. Score clinical topics by keyword match
    best_topic = CLINICAL_TOPICS[-1]  # General Medicine default
    best_score = 0
    for topic in CLINICAL_TOPICS:
        score = sum(2 if " " in kw else 1 for kw in topic["keywords"] if kw in text_lower)
        if score > best_score:
            best_score = score
            best_topic = topic

    vitals_note = ""
    if vitals_alerts:
        vitals_note = "\n\n**From Your Latest Health Data:**\n" + "\n".join(f"- {a}" for a in vitals_alerts)

    guidance_md = "\n".join(f"- {item}" for item in best_topic["guidance"])
    red_flags_md = ", ".join(best_topic["red_flags"])

    reply = (
        f"**{best_topic['specialty']} Information & Guidance**\n\n"
        f"{best_topic['summary']}\n\n"
        f"**Recommended Next Steps:**\n{guidance_md}"
        f"{vitals_note}\n\n"
        f"**When to Seek Prompt Care:** {red_flags_md}.\n\n"
        f"_{MEDICAL_DISCLAIMER}_"
    )

    return {
        "reply": reply,
        "triage_level": best_topic["triage"],
        "recommended_specialty": best_topic["specialty"],
        "metadata": {
            "engine": "medibot-clinical-nlp",
            "guidance": best_topic["guidance"],
            "red_flags": best_topic["red_flags"],
            "vitals_observations": observations,
            "vitals_alerts": vitals_alerts,
            "follow_ups": best_topic["follow_ups"],
            "disclaimer": MEDICAL_DISCLAIMER,
        },
    }


def _call_raw_json_llm(system_prompt: str, user_prompt: str, timeout: int = 15) -> Optional[dict]:
    """Query configured Groq, Gemini, or OpenAI provider for arbitrary structured JSON."""
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    for url, key, model in [
        ("https://api.groq.com/openai/v1/chat/completions", groq_key, groq_model),
        ("https://api.openai.com/v1/chat/completions", openai_key, "gpt-4o-mini"),
    ]:
        if not key:
            continue
        try:
            payload = {
                "model": model,
                "response_format": {"type": "json_object"},
                "messages": messages,
                "temperature": 0.3,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}",
                    "User-Agent": "MediBot/1.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return json.loads(body["choices"][0]["message"]["content"])
        except Exception:
            continue

    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            payload = {
                "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "MediBot/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return json.loads(body["candidates"][0]["content"]["parts"][0]["text"])
        except Exception:
            pass

    return None


def generate_ai_recommendations(
    user_profile: Optional[dict],
    metric_summary: dict,
    health_records: list[dict],
    use_external_ai: bool = False,
) -> list[dict]:
    """Synthesize personalized preventive recommendations from vitals, records, and profile."""
    if use_external_ai:
        system_prompt = (
            "You are MediBot Clinical Insights AI. Generate 4 personalized preventive health recommendations based on "
            "the patient's profile, vitals summary, and medical records. Return valid JSON with key 'recommendations' "
            "containing a list of 4 objects, each with keys: title (string), category (Nutrition|Fitness|Sleep|Cardiometabolic|Preventive), "
            "status ('positive'|'attention'|'info'), detail (1-2 concise sentences), actions (list of 2 short actionable strings), "
            "recommended_specialty (one of: Cardiology, Endocrinology, Pulmonology, Neurology, Dermatology, "
            "Gastroenterology, Psychiatry, Orthopedics, General Medicine)."
        )
        user_prompt = json.dumps(
            {
                "profile": {
                    "age": (user_profile or {}).get("age"),
                    "allergies": (user_profile or {}).get("allergies"),
                    "chronic_conditions": (user_profile or {}).get("chronic_conditions"),
                },
                "vitals_summary": metric_summary,
                "recent_records": [
                    {
                        "type": r.get("record_type"),
                        "title": r.get("title"),
                        "diagnosis": r.get("diagnosis"),
                        "lab_values": r.get("lab_values"),
                    }
                    for r in (health_records or [])[:5]
                ],
            }
        )
        raw = _call_raw_json_llm(system_prompt, user_prompt)
        if isinstance(raw, dict) and isinstance(raw.get("recommendations"), list):
            normalized = []
            for item in raw["recommendations"][:5]:
                if not isinstance(item, dict) or not item.get("title") or not item.get("detail"):
                    continue
                status = str(item.get("status") or "info").lower()
                if status not in ("positive", "attention", "info"):
                    status = "info"
                spec_raw = str(item.get("recommended_specialty") or "General Medicine").strip().lower()
                normalized.append(
                    {
                        "title": str(item["title"]).strip(),
                        "category": str(item.get("category") or "Preventive").strip(),
                        "status": status,
                        "detail": str(item["detail"]).strip(),
                        "actions": _coerce_string_list(item.get("actions"), limit=2),
                        "recommended_specialty": _SPECIALTY_MAP.get(spec_raw, "General Medicine"),
                        "source": "groq-ai",
                    }
                )
            if normalized:
                return normalized

    # Deterministic clinical fallback combining vitals, records, and profile
    recommendations = []
    avgs = metric_summary.get("averages") or {}
    latest = metric_summary.get("latest") or {}

    if latest.get("systolic_bp") is not None:
        sbp = latest["systolic_bp"]
        dbp = latest.get("diastolic_bp") or 80
        status = "attention" if sbp >= 135 or dbp >= 85 else "positive"
        recommendations.append(
            {
                "title": "Cardiovascular & Blood Pressure Care",
                "category": "Cardiometabolic",
                "status": status,
                "detail": (
                    f"Latest BP is {sbp}/{dbp} mmHg (period average {avgs.get('systolic_bp')}/{avgs.get('diastolic_bp')} mmHg). "
                    + ("Continue sodium moderation and 30 min daily aerobic movement." if status == "attention" else "Readings remain well-balanced within target range.")
                ),
                "actions": [
                    "Keep daily sodium below 2,300 mg and log morning resting BP",
                    "Schedule a routine Cardiology check-in if readings stay above 130/80",
                ],
                "recommended_specialty": "Cardiology",
                "source": "clinical-rules",
            }
        )

    if avgs.get("blood_glucose") is not None:
        glu = avgs["blood_glucose"]
        status = "attention" if glu >= 110 else "positive"
        recommendations.append(
            {
                "title": "Glycemic Stability & Nutrition",
                "category": "Nutrition",
                "status": status,
                "detail": f"Average recorded glucose is {glu} mg/dL. Pairing fiber-rich vegetables and lean protein before refined carbs reduces post-meal spikes.",
                "actions": [
                    "Take a 15-minute walk after your largest meal",
                    "Review HbA1c every 3-6 months with your clinician",
                ],
                "recommended_specialty": "Endocrinology",
                "source": "clinical-rules",
            }
        )

    if avgs.get("sleep_hours") is not None:
        slp = avgs["sleep_hours"]
        status = "positive" if slp >= 7.0 else "attention"
        recommendations.append(
            {
                "title": "Sleep & Autonomic Recovery",
                "category": "Sleep",
                "status": status,
                "detail": f"Your average sleep duration is {slp} hrs/night (recommended adult target: 7.0-9.0 hrs).",
                "actions": [
                    "Keep a fixed wake time and dim screens 45 minutes before bed",
                    "Avoid caffeine within 8 hours of bedtime",
                ],
                "recommended_specialty": "Neurology",
                "source": "clinical-rules",
            }
        )

    if health_records:
        latest_rec = health_records[0]
        recommendations.append(
            {
                "title": f"Follow-up on {latest_rec.get('title', 'Medical Record')}",
                "category": "Preventive",
                "status": "info",
                "detail": (
                    f"Latest {latest_rec.get('record_type', 'record').replace('_', ' ')} recorded on {latest_rec.get('recorded_date')}. "
                    + (f"Diagnosis noted: {latest_rec['diagnosis']}." if latest_rec.get("diagnosis") else "Keep this record handy for your next specialist visit.")
                ),
                "actions": [
                    "Review active medications and allergy interactions",
                    "Share updated lab values before your upcoming consultation",
                ],
                "recommended_specialty": "General Medicine",
                "source": "clinical-rules",
            }
        )

    if not recommendations:
        recommendations.append(
            {
                "title": "Establish Your Preventive Baseline",
                "category": "Preventive",
                "status": "info",
                "detail": "Log your daily vitals and upload key lab reports or prescriptions to unlock tailored AI health recommendations.",
                "actions": [
                    "Add today's blood pressure, heart rate, and sleep hours",
                    "Record known allergies and chronic conditions in your profile",
                ],
                "recommended_specialty": "General Medicine",
                "source": "clinical-rules",
            }
        )

    return recommendations


def explain_health_record(record: dict, user_profile: Optional[dict] = None) -> str:
    """Generate a patient-friendly clinical explanation for a health record or lab report."""
    system_prompt = (
        "You are MediBot, explaining a patient's medical record, lab report, or prescription in clear, empathetic, "
        "easy-to-understand language. Return valid JSON with key 'explanation' (a concise 3-5 sentence markdown summary "
        "covering what the values/medications mean and sensible follow-up questions for their doctor)."
    )
    user_prompt = json.dumps({"record": record, "allergies": (user_profile or {}).get("allergies", "")})
    raw = _call_raw_json_llm(system_prompt, user_prompt)
    if isinstance(raw, dict) and str(raw.get("explanation") or "").strip():
        return f"{str(raw['explanation']).strip()}\n\n_{MEDICAL_DISCLAIMER}_"

    parts = [f"**Record Summary: {record.get('title', 'Health Record')}**"]
    if record.get("diagnosis"):
        parts.append(f"- **Clinical Note / Diagnosis:** {record['diagnosis']}")
    if record.get("lab_values"):
        parts.append(f"- **Recorded Values:** {record['lab_values']}")
    if record.get("prescribed_medications"):
        parts.append(f"- **Medications Listed:** {record['prescribed_medications']} — confirm exact dosing and allergy safety with your physician.")
    if record.get("summary"):
        parts.append(f"- **Context:** {record['summary']}")
    parts.append(f"\n_{MEDICAL_DISCLAIMER}_")
    return "\n".join(parts)
