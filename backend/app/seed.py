import json
from datetime import date, timedelta
from app.models import (
    db,
    User,
    Doctor,
    Appointment,
    HealthMetric,
    HealthRecord,
    ChatSession,
    ChatMessage,
    Notification,
)


DOCTORS_SEED = [
    {
        "name": "Dr. Elena Vance, MD",
        "specialty": "Cardiology",
        "clinic_name": "PulseHeart Medical Center",
        "city": "San Francisco",
        "address": "450 Sutter St, Suite 1200",
        "rating": 4.94,
        "experience_years": 14,
        "consultation_fee": 120,
        "telehealth_available": True,
        "bio": "Board-certified preventive cardiologist specializing in hypertension management, lipid optimization, and wearable ECG interpretation.",
        "available_slots": ["09:00 AM", "10:30 AM", "01:30 PM", "03:45 PM"],
    },
    {
        "name": "Dr. Marcus Sterling, MD",
        "specialty": "General Medicine",
        "clinic_name": "Harborview Primary Care",
        "city": "San Francisco",
        "address": "890 Market St, Floor 4",
        "rating": 4.88,
        "experience_years": 11,
        "consultation_fee": 75,
        "telehealth_available": True,
        "bio": "Primary care physician focused on holistic preventive checkups, chronic condition coordination, and acute care triage.",
        "available_slots": ["08:30 AM", "11:00 AM", "02:00 PM", "04:30 PM"],
    },
    {
        "name": "Dr. Priya Nair, MD",
        "specialty": "Endocrinology",
        "clinic_name": "Metabolic & Thyroid Institute",
        "city": "Seattle",
        "address": "1101 Madison St, Suite 610",
        "rating": 4.91,
        "experience_years": 12,
        "consultation_fee": 110,
        "telehealth_available": True,
        "bio": "Endocrinologist dedicated to continuous glucose analytics, diabetes remission strategies, and thyroid wellness.",
        "available_slots": ["09:30 AM", "12:00 PM", "02:30 PM", "05:00 PM"],
    },
    {
        "name": "Dr. Julian Thorne, MD",
        "specialty": "Pulmonology",
        "clinic_name": "ClearAir Respiratory Clinic",
        "city": "Boston",
        "address": "330 Brookline Ave, Wing B",
        "rating": 4.85,
        "experience_years": 15,
        "consultation_fee": 115,
        "telehealth_available": True,
        "bio": "Pulmonary and sleep specialist helping patients manage asthma, chronic cough, and nocturnal oxygen desaturation.",
        "available_slots": ["10:00 AM", "01:00 PM", "03:15 PM"],
    },
    {
        "name": "Dr. Sofia Alvarez, MD",
        "specialty": "Neurology",
        "clinic_name": "Bayfront NeuroCare",
        "city": "San Francisco",
        "address": "1600 Divisadero St, Suite 305",
        "rating": 4.92,
        "experience_years": 13,
        "consultation_fee": 130,
        "telehealth_available": True,
        "bio": "Neurologist specializing in migraine prevention, sleep architecture, and lifestyle-guided headache protocols.",
        "available_slots": ["09:15 AM", "11:30 AM", "03:00 PM"],
    },
    {
        "name": "Dr. Hannah Kim, MD",
        "specialty": "Dermatology",
        "clinic_name": "Lumina Skin & Laser Studio",
        "city": "New York",
        "address": "215 E 68th St, Suite 2A",
        "rating": 4.89,
        "experience_years": 9,
        "consultation_fee": 95,
        "telehealth_available": True,
        "bio": "Clinical dermatologist offering rapid teledermatology rash reviews, eczema care, and annual skin screenings.",
        "available_slots": ["09:00 AM", "10:15 AM", "01:45 PM", "04:00 PM"],
    },
    {
        "name": "Dr. David Okafor, MD",
        "specialty": "Orthopedics",
        "clinic_name": "Summit Sports & Spine",
        "city": "Austin",
        "address": "700 W 15th St, Suite 400",
        "rating": 4.84,
        "experience_years": 16,
        "consultation_fee": 105,
        "telehealth_available": False,
        "bio": "Orthopedic specialist focused on non-surgical joint recovery, ergonomic spine care, and sports injury rehabilitation.",
        "available_slots": ["08:45 AM", "11:15 AM", "02:15 PM"],
    },
    {
        "name": "Dr. Claire Moreau, MD",
        "specialty": "Gastroenterology",
        "clinic_name": "Digestive Health Partners",
        "city": "Chicago",
        "address": "676 N St Clair St, Floor 9",
        "rating": 4.87,
        "experience_years": 10,
        "consultation_fee": 100,
        "telehealth_available": True,
        "bio": "Gastroenterologist focused on microbiome balance, acid reflux management, and nutrition-centered GI wellness.",
        "available_slots": ["09:45 AM", "01:15 PM", "03:30 PM"],
    },
    {
        "name": "Dr. Liam Patel, MD",
        "specialty": "Psychiatry",
        "clinic_name": "MindBridge Behavioral Health",
        "city": "Seattle",
        "address": "1420 Fifth Ave, Suite 800",
        "rating": 4.96,
        "experience_years": 11,
        "consultation_fee": 115,
        "telehealth_available": True,
        "bio": "Integrative psychiatrist supporting stress resilience, anxiety recovery, and evidence-based sleep therapy.",
        "available_slots": ["10:00 AM", "12:30 PM", "03:00 PM", "05:15 PM"],
    },
]


def seed_initial_data() -> None:
    """Populate initial demo patient, doctors, 14-day vitals, appointments, and welcome chat."""
    if Doctor.query.count() == 0:
        for item in DOCTORS_SEED:
            doc = Doctor(
                name=item["name"],
                specialty=item["specialty"],
                clinic_name=item["clinic_name"],
                city=item["city"],
                address=item["address"],
                rating=item["rating"],
                experience_years=item["experience_years"],
                consultation_fee=item["consultation_fee"],
                telehealth_available=item["telehealth_available"],
                bio=item["bio"],
                available_slots_json=json.dumps(item["available_slots"]),
            )
            db.session.add(doc)
        db.session.flush()

    demo_user = User.query.filter_by(email="alex.morgan@medibot.health").first()
    if not demo_user:
        demo_user = User(
            full_name="Alex Morgan",
            email="alex.morgan@medibot.health",
            phone="+1 (415) 555-0142",
            role="patient",
            status="active",
            age=34,
            blood_group="O+",
            allergies="Penicillin (mild rash)",
            chronic_conditions="Mild borderline hypertension",
        )
        demo_user.set_password("medibot123")
        db.session.add(demo_user)
        db.session.flush()
    elif not demo_user.role:
        demo_user.role = "patient"

    cardio_doc = Doctor.query.filter_by(specialty="Cardiology").first()
    demo_doctor_user = User.query.filter_by(email="elena.vance@medibot.health").first()
    if not demo_doctor_user and cardio_doc:
        demo_doctor_user = User(
            full_name="Dr. Elena Vance, MD",
            email="elena.vance@medibot.health",
            phone="+1 (415) 555-0188",
            role="doctor",
            status="active",
            doctor_id=cardio_doc.id,
        )
        demo_doctor_user.set_password("doctor123")
        db.session.add(demo_doctor_user)
        db.session.flush()

    demo_admin = User.query.filter_by(email="admin@medibot.health").first()
    if not demo_admin:
        demo_admin = User(
            full_name="MediBot System Admin",
            email="admin@medibot.health",
            phone="+1 (415) 555-0100",
            role="admin",
            status="active",
        )
        demo_admin.set_password("admin123")
        db.session.add(demo_admin)
        db.session.flush()

    if HealthMetric.query.filter_by(user_id=demo_user.id).count() == 0:
        today = date.today()
        sample_series = [
            (13, 76, 132, 85, 102.0, 97, 74.8, 6.4, 6200, "Morning baseline"),
            (12, 74, 130, 84, 99.0, 98, 74.7, 6.8, 7450, "Evening walk"),
            (11, 78, 134, 86, 106.0, 97, 74.6, 5.9, 5100, "High workload day"),
            (10, 72, 128, 82, 96.0, 98, 74.5, 7.2, 8300, "Good sleep"),
            (9, 71, 126, 81, 95.0, 99, 74.4, 7.5, 9100, "Cardio session"),
            (8, 75, 129, 83, 101.0, 98, 74.3, 6.7, 7200, "Post-lunch check"),
            (7, 73, 127, 82, 98.0, 98, 74.2, 7.1, 8600, "Steady hydration"),
            (6, 70, 124, 80, 94.0, 99, 74.1, 7.8, 9850, "Resting well"),
            (5, 74, 128, 83, 97.0, 98, 74.0, 6.9, 7900, "Normal day"),
            (4, 77, 131, 84, 104.0, 97, 74.1, 6.1, 6400, "Late dinner"),
            (3, 71, 125, 80, 95.0, 98, 73.9, 7.4, 9200, "Morning run"),
            (2, 69, 122, 79, 93.0, 99, 73.8, 7.7, 10400, "Optimal readings"),
            (1, 72, 124, 80, 96.0, 98, 73.7, 7.3, 8800, "Consistent routine"),
            (0, 70, 123, 79, 94.0, 99, 73.6, 7.6, 9450, "Today's morning check"),
        ]
        for days_ago, hr, sbp, dbp, glu, spo2, wt, slp, steps, note in sample_series:
            db.session.add(
                HealthMetric(
                    user_id=demo_user.id,
                    recorded_at=today - timedelta(days=days_ago),
                    heart_rate=hr,
                    systolic_bp=sbp,
                    diastolic_bp=dbp,
                    blood_glucose=glu,
                    spo2=spo2,
                    weight_kg=wt,
                    sleep_hours=slp,
                    steps=steps,
                    notes=note,
                )
            )

    if Appointment.query.filter_by(user_id=demo_user.id).count() == 0:
        cardio = Doctor.query.filter_by(specialty="Cardiology").first()
        primary = Doctor.query.filter_by(specialty="General Medicine").first()
        today = date.today()
        if cardio:
            db.session.add(
                Appointment(
                    user_id=demo_user.id,
                    doctor_id=cardio.id,
                    appointment_date=today + timedelta(days=4),
                    time_slot="10:30 AM",
                    visit_type="telehealth",
                    reason="Review 14-day blood pressure and resting heart rate trends",
                    status="confirmed",
                )
            )
        if primary:
            db.session.add(
                Appointment(
                    user_id=demo_user.id,
                    doctor_id=primary.id,
                    appointment_date=today - timedelta(days=10),
                    time_slot="08:30 AM",
                    visit_type="in-person",
                    reason="Annual preventive wellness panel",
                    status="completed",
                )
            )

    if ChatSession.query.filter_by(user_id=demo_user.id).count() == 0:
        session = ChatSession(user_id=demo_user.id, title="Blood Pressure & Wellness Check")
        db.session.add(session)
        db.session.flush()
        db.session.add(
            ChatMessage(
                session_id=session.id,
                sender="assistant",
                content=(
                    "Hello Alex! I'm **MediBot**, your AI healthcare information assistant.\n\n"
                    "I can help explain symptoms, interpret your logged vitals (like your improving blood pressure trend), "
                    "highlight warning signs, and connect you with matching specialists.\n\n"
                    "_MediBot provides AI-powered health education and triage guidance, not a formal medical diagnosis or prescription._"
                ),
                triage_level="info",
                recommended_specialty="General Medicine",
                metadata_json=json.dumps(
                    {
                        "engine": "medibot-clinical-nlp",
                        "follow_ups": [
                            "Analyze my latest health metrics",
                            "What lifestyle steps lower blood pressure?",
                            "Find a Cardiologist near San Francisco",
                        ],
                    }
                ),
            )
        )

    if HealthRecord.query.filter_by(user_id=demo_user.id).count() == 0:
        today = date.today()
        primary = Doctor.query.filter_by(specialty="General Medicine").first()
        sample_records = [
            HealthRecord(
                user_id=demo_user.id,
                doctor_id=primary.id if primary else None,
                record_type="lab_report",
                title="Comprehensive Metabolic & Lipid Panel",
                summary="Annual fasting blood work reviewing cholesterol, fasting glucose, and kidney function.",
                diagnosis="Borderline elevated LDL; normal fasting glucose",
                lab_values="Total Cholesterol: 194 mg/dL | LDL: 118 mg/dL | HDL: 54 mg/dL | Fasting Glucose: 94 mg/dL | HbA1c: 5.3%",
                recorded_date=today - timedelta(days=10),
            ),
            HealthRecord(
                user_id=demo_user.id,
                doctor_id=cardio_doc.id if cardio_doc else None,
                record_type="prescription",
                title="Lifestyle & Home BP Monitoring Plan",
                summary="Preventive cardiology guidance prior to initiating pharmacotherapy.",
                diagnosis="Stage 1 / Borderline Hypertension (improving trend)",
                prescribed_medications="Home BP log (AM/PM), DASH diet (<2,300mg sodium/day), 150 min/week brisk aerobic exercise",
                recorded_date=today - timedelta(days=5),
            ),
            HealthRecord(
                user_id=demo_user.id,
                doctor_id=primary.id if primary else None,
                record_type="vaccination",
                title="Seasonal Influenza & Tdap Booster",
                summary="Routine adult immunization update completed with no adverse reactions.",
                diagnosis="Up to date on preventive immunizations",
                recorded_date=today - timedelta(days=28),
            ),
        ]
        db.session.add_all(sample_records)

    if Notification.query.filter_by(user_id=demo_user.id).count() == 0:
        db.session.add_all(
            [
                Notification(
                    user_id=demo_user.id,
                    title="Upcoming Telehealth Visit",
                    message="You have a confirmed Cardiology telehealth consultation with Dr. Elena Vance, MD.",
                    category="appointment",
                    is_read=False,
                    link_tab="appointments",
                ),
                Notification(
                    user_id=demo_user.id,
                    title="AI Health Insight Ready",
                    message="Your 14-day blood pressure trend shows steady improvement. Review your AI Health Recommendations.",
                    category="ai_alert",
                    is_read=False,
                    link_tab="insights",
                ),
                Notification(
                    user_id=demo_user.id,
                    title="Lab Panel Uploaded",
                    message="Comprehensive Metabolic & Lipid Panel is available in your Health Records.",
                    category="health",
                    is_read=True,
                    link_tab="records",
                ),
            ]
        )

    if demo_doctor_user and Notification.query.filter_by(user_id=demo_doctor_user.id).count() == 0:
        db.session.add(
            Notification(
                user_id=demo_doctor_user.id,
                title="Upcoming Patient Telehealth",
                message="Alex Morgan has a confirmed Cardiology telehealth consultation scheduled.",
                category="appointment",
                is_read=False,
                link_tab="doctor",
            )
        )

    db.session.commit()
