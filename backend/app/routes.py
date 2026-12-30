import json
from datetime import date, datetime, timezone
from flask import Blueprint, current_app, jsonify, request
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from sqlalchemy import or_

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
from app.services.ai_engine import (
    generate_health_response,
    generate_ai_recommendations,
    explain_health_record,
)

api = Blueprint("api", __name__, url_prefix="/api")


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


def _issue_token(user_id: int) -> str:
    return _serializer().dumps({"user_id": user_id})


def _get_current_user() -> User:
    """Resolve authenticated user from Bearer token, or default to demo patient."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = _serializer().loads(token, max_age=60 * 60 * 24 * 7)
            user = db.session.get(User, payload.get("user_id"))
            if user:
                return user
        except (BadSignature, SignatureExpired):
            pass

    demo = User.query.filter_by(email="alex.morgan@medibot.health").first()
    if demo:
        return demo
    return User.query.first()


@api.route("/health", methods=["GET"])
def health_check():
    return jsonify(
        {
            "status": "ok",
            "service": "medibot-api",
            "db_engine": current_app.config.get("DB_ENGINE_MODE", "unknown"),
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
    )


def _create_notification(
    user_id: int,
    title: str,
    message: str,
    category: str = "system",
    link_tab: str | None = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link_tab=link_tab,
    )
    db.session.add(notif)
    return notif


def _get_doctor_for_user(user: User, explicit_doctor_id: int | None = None) -> Doctor | None:
    if user.doctor_id:
        return db.session.get(Doctor, user.doctor_id)
    if user.role == "admin" and explicit_doctor_id:
        return db.session.get(Doctor, explicit_doctor_id)
    if user.role == "doctor":
        return Doctor.query.first()
    return None


@api.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = (data.get("role") or "patient").strip().lower()
    phone = (data.get("phone") or "").strip() or None

    if role not in ("patient", "doctor"):
        role = "patient"

    if not full_name or not email or len(password) < 6:
        return jsonify({"error": "Full name, valid email, and password (6+ chars) are required."}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    doctor_id = None
    if role == "doctor":
        specialty = (data.get("specialty") or "General Medicine").strip()
        clinic_name = (data.get("clinic_name") or "MediBot Partner Clinic").strip()
        city = (data.get("city") or "San Francisco").strip()
        doc = Doctor(
            name=full_name if full_name.lower().startswith("dr.") else f"Dr. {full_name}",
            specialty=specialty,
            clinic_name=clinic_name,
            city=city,
            address=(data.get("address") or "Medical Plaza Suite 200").strip(),
            consultation_fee=int(data.get("consultation_fee") or 90),
            telehealth_available=bool(data.get("telehealth_available", True)),
            verification_status="pending",
            bio=(data.get("bio") or f"Specialist in {specialty}.").strip(),
            available_slots_json=json.dumps(["09:00 AM", "11:00 AM", "02:00 PM", "04:00 PM"]),
        )
        db.session.add(doc)
        db.session.flush()
        doctor_id = doc.id

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        role=role,
        status="active",
        doctor_id=doctor_id,
        age=data.get("age"),
        blood_group=data.get("blood_group"),
        allergies=data.get("allergies"),
        chronic_conditions=data.get("chronic_conditions"),
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    _create_notification(
        user.id,
        "Welcome to MediBot",
        "Your account is ready. Complete your health profile or explore available specialists."
        if role == "patient"
        else "Your doctor profile has been submitted for admin verification.",
        category="system",
        link_tab="doctor" if role == "doctor" else "insights",
    )
    db.session.commit()

    return jsonify({"token": _issue_token(user.id), "user": user.to_dict()}), 201


@api.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401
    if user.status == "suspended":
        return jsonify({"error": "This account has been suspended by an administrator."}), 403

    return jsonify({"token": _issue_token(user.id), "user": user.to_dict()})


@api.route("/auth/me", methods=["GET"])
def auth_me():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "No user available."}), 404
    doctor = db.session.get(Doctor, user.doctor_id) if user.doctor_id else None
    return jsonify({"user": user.to_dict(), "doctor": doctor.to_dict() if doctor else None})


@api.route("/auth/demo-accounts", methods=["GET"])
def demo_accounts():
    return jsonify(
        {
            "accounts": [
                {"role": "patient", "label": "Demo Patient (Alex Morgan)", "email": "alex.morgan@medibot.health"},
                {"role": "doctor", "label": "Demo Doctor (Dr. Elena Vance)", "email": "elena.vance@medibot.health"},
                {"role": "admin", "label": "Demo Admin (System Admin)", "email": "admin@medibot.health"},
            ]
        }
    )


@api.route("/profile", methods=["GET", "PUT"])
def profile():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "No patient profile available."}), 404

    if request.method == "GET":
        return jsonify({"user": user.to_dict()})

    data = request.get_json(silent=True) or {}
    for field in ("full_name", "phone", "blood_group", "allergies", "chronic_conditions"):
        if field in data:
            setattr(user, field, (data.get(field) or "").strip() or None)
    if "age" in data:
        user.age = int(data["age"]) if data["age"] not in (None, "") else None
    db.session.commit()
    return jsonify({"user": user.to_dict()})

@api.route("/specialties", methods=["GET"])
def list_specialties():
    try:
        doctor_rows = (
            db.session.query(Doctor.specialty, Doctor.city)
            .filter(Doctor.verification_status == "approved")
            .distinct()
            .all()
        )
        specialties = sorted({
            (r[0] if isinstance(r, (tuple, list)) else getattr(r, "specialty", r[0]))
            for r in doctor_rows
            if (r[0] if isinstance(r, (tuple, list)) else getattr(r, "specialty", r[0]))
        })
        cities = sorted({
            (r[1] if isinstance(r, (tuple, list)) else getattr(r, "city", r[1]))
            for r in doctor_rows
            if (r[1] if isinstance(r, (tuple, list)) else getattr(r, "city", r[1]))
        })
        return jsonify({"specialties": specialties, "cities": cities})
    except Exception:
        db.session.rollback()
        raise

@api.route("/doctors", methods=["GET"])
def list_doctors():
    query = Doctor.query.filter(Doctor.verification_status == "approved")
    specialty = (request.args.get("specialty") or "").strip()
    city = (request.args.get("city") or "").strip()
    telehealth = request.args.get("telehealth")
    q = (request.args.get("q") or "").strip()
    sort_by = request.args.get("sort", "rating")

    if specialty and specialty.lower() != "all":
        query = query.filter(Doctor.specialty.ilike(f"%{specialty}%"))
    if city and city.lower() != "all":
        query = query.filter(Doctor.city.ilike(f"%{city}%"))
    if telehealth in ("true", "1"):
        query = query.filter(Doctor.telehealth_available.is_(True))
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Doctor.name.ilike(pattern),
                Doctor.specialty.ilike(pattern),
                Doctor.clinic_name.ilike(pattern),
                Doctor.bio.ilike(pattern),
            )
        )

    if sort_by == "fee_asc":
        query = query.order_by(Doctor.consultation_fee.asc())
    elif sort_by == "experience":
        query = query.order_by(Doctor.experience_years.desc())
    else:
        query = query.order_by(Doctor.rating.desc())

    doctors = [d.to_dict() for d in query.all()]
    return jsonify({"doctors": doctors, "count": len(doctors)})


@api.route("/appointments", methods=["GET", "POST"])
def appointments():
    user = _get_current_user()
    if request.method == "GET":
        items = (
            Appointment.query.filter_by(user_id=user.id)
            .order_by(Appointment.appointment_date.asc(), Appointment.id.desc())
            .all()
        )
        return jsonify({"appointments": [a.to_dict() for a in items]})

    data = request.get_json(silent=True) or {}
    doctor_id = data.get("doctor_id")
    date_str = (data.get("appointment_date") or "").strip()
    time_slot = (data.get("time_slot") or "").strip()
    visit_type = (data.get("visit_type") or "in-person").strip().lower()
    reason = (data.get("reason") or "").strip()

    if not doctor_id or not date_str or not time_slot or not reason:
        return jsonify({"error": "doctor_id, appointment_date, time_slot, and reason are required."}), 400

    doctor = db.session.get(Doctor, int(doctor_id))
    if not doctor:
        return jsonify({"error": "Selected doctor was not found."}), 404

    if visit_type not in ("in-person", "telehealth"):
        return jsonify({"error": "visit_type must be 'in-person' or 'telehealth'."}), 400
    if visit_type == "telehealth" and not doctor.telehealth_available:
        return jsonify({"error": f"{doctor.name} only offers in-person visits."}), 400

    try:
        parsed_date = date.fromisoformat(date_str)
    except ValueError:
        return jsonify({"error": "appointment_date must be YYYY-MM-DD."}), 400

    conflict = Appointment.query.filter_by(
        doctor_id=doctor.id,
        appointment_date=parsed_date,
        time_slot=time_slot,
        status="confirmed",
    ).first()
    if conflict:
        return jsonify({"error": "That time slot is already booked for this doctor."}), 409

    appt = Appointment(
        user_id=user.id,
        doctor_id=doctor.id,
        appointment_date=parsed_date,
        time_slot=time_slot,
        visit_type=visit_type,
        reason=reason,
        status="confirmed",
    )
    db.session.add(appt)
    _create_notification(
        user.id,
        "Appointment Booked",
        f"Your {visit_type} visit with {doctor.name} is scheduled for {parsed_date.isoformat()} at {time_slot}.",
        category="appointment",
        link_tab="appointments",
    )
    linked_doc_user = User.query.filter_by(doctor_id=doctor.id).first()
    if linked_doc_user:
        _create_notification(
            linked_doc_user.id,
            "New Patient Appointment",
            f"{user.full_name} booked a {visit_type} slot on {parsed_date.isoformat()} at {time_slot}.",
            category="appointment",
            link_tab="doctor",
        )
    db.session.commit()
    return jsonify({"appointment": appt.to_dict()}), 201


@api.route("/appointments/<int:appointment_id>", methods=["PATCH"])
def update_appointment(appointment_id: int):
    user = _get_current_user()
    appt = Appointment.query.filter_by(id=appointment_id, user_id=user.id).first()
    if not appt:
        return jsonify({"error": "Appointment not found."}), 404

    data = request.get_json(silent=True) or {}
    if "status" in data:
        new_status = data["status"].strip().lower()
        if new_status not in ("confirmed", "completed", "cancelled"):
            return jsonify({"error": "Invalid status."}), 400
        appt.status = new_status
        _create_notification(
            user.id,
            f"Appointment {new_status.title()}",
            f"Appointment with {appt.doctor.name if appt.doctor else 'specialist'} on {appt.appointment_date.isoformat()} was marked {new_status}.",
            category="appointment",
            link_tab="appointments",
        )
    if "time_slot" in data and data["time_slot"]:
        appt.time_slot = data["time_slot"].strip()
    if "appointment_date" in data and data["appointment_date"]:
        try:
            appt.appointment_date = date.fromisoformat(data["appointment_date"].strip())
        except ValueError:
            return jsonify({"error": "Invalid appointment_date format."}), 400

    db.session.commit()
    return jsonify({"appointment": appt.to_dict()})


def _compute_metric_summary(metrics: list[HealthMetric]) -> dict:
    if not metrics:
        return {"count": 0, "latest": None, "averages": {}, "alerts": []}

    latest = metrics[-1].to_dict()

    def avg(attr: str):
        vals = [getattr(m, attr) for m in metrics if getattr(m, attr) is not None]
        return round(sum(vals) / len(vals), 1) if vals else None

    averages = {
        "heart_rate": avg("heart_rate"),
        "systolic_bp": avg("systolic_bp"),
        "diastolic_bp": avg("diastolic_bp"),
        "blood_glucose": avg("blood_glucose"),
        "spo2": avg("spo2"),
        "sleep_hours": avg("sleep_hours"),
        "steps": avg("steps"),
    }

    alerts = []
    if latest.get("systolic_bp") and latest["systolic_bp"] >= 135:
        alerts.append({"level": "moderate", "message": f"Systolic BP ({latest['systolic_bp']} mmHg) is mildly elevated."})
    if latest.get("blood_glucose") and latest["blood_glucose"] >= 126:
        alerts.append({"level": "moderate", "message": f"Blood glucose ({latest['blood_glucose']} mg/dL) is above fasting target."})
    if latest.get("spo2") and latest["spo2"] < 95:
        alerts.append({"level": "urgent", "message": f"SpO2 ({latest['spo2']}%) is below 95%."})

    return {
        "count": len(metrics),
        "latest": latest,
        "averages": averages,
        "alerts": alerts,
    }


@api.route("/metrics", methods=["GET", "POST"])
def health_metrics():
    user = _get_current_user()
    if request.method == "GET":
        days = request.args.get("days", type=int)
        query = HealthMetric.query.filter_by(user_id=user.id).order_by(HealthMetric.recorded_at.asc(), HealthMetric.id.asc())
        rows = query.all()
        if days and days > 0:
            rows = rows[-days:]
        return jsonify(
            {
                "metrics": [m.to_dict() for m in rows],
                "summary": _compute_metric_summary(rows),
            }
        )

    data = request.get_json(silent=True) or {}
    rec_str = (data.get("recorded_at") or date.today().isoformat()).strip()
    try:
        recorded_at = date.fromisoformat(rec_str)
    except ValueError:
        return jsonify({"error": "recorded_at must be YYYY-MM-DD."}), 400

    def opt_int(key: str):
        v = data.get(key)
        return int(v) if v not in (None, "") else None

    def opt_float(key: str):
        v = data.get(key)
        return float(v) if v not in (None, "") else None

    metric = HealthMetric(
        user_id=user.id,
        recorded_at=recorded_at,
        heart_rate=opt_int("heart_rate"),
        systolic_bp=opt_int("systolic_bp"),
        diastolic_bp=opt_int("diastolic_bp"),
        blood_glucose=opt_float("blood_glucose"),
        spo2=opt_int("spo2"),
        weight_kg=opt_float("weight_kg"),
        sleep_hours=opt_float("sleep_hours"),
        steps=opt_int("steps"),
        notes=(data.get("notes") or "").strip() or None,
    )
    db.session.add(metric)
    if (metric.systolic_bp and metric.systolic_bp >= 140) or (metric.blood_glucose and metric.blood_glucose >= 126) or (metric.spo2 and metric.spo2 < 95):
        _create_notification(
            user.id,
            "Vitals Alert Detected",
            f"Your reading on {recorded_at.isoformat()} flagged an out-of-target vital. Review Health Analytics or consult MediBot.",
            category="health",
            link_tab="health",
        )
    db.session.commit()
    return jsonify({"metric": metric.to_dict()}), 201


@api.route("/metrics/<int:metric_id>", methods=["DELETE"])
def delete_metric(metric_id: int):
    user = _get_current_user()
    metric = HealthMetric.query.filter_by(id=metric_id, user_id=user.id).first()
    if not metric:
        return jsonify({"error": "Health metric entry not found."}), 404
    db.session.delete(metric)
    db.session.commit()
    return jsonify({"deleted": True, "id": metric_id})


@api.route("/records", methods=["GET", "POST"])
def health_records():
    user = _get_current_user()
    if request.method == "GET":
        rec_type = (request.args.get("type") or "").strip().lower()
        query = HealthRecord.query.filter_by(user_id=user.id)
        if rec_type and rec_type != "all":
            query = query.filter_by(record_type=rec_type)
        records = query.order_by(HealthRecord.recorded_date.desc(), HealthRecord.id.desc()).all()
        return jsonify({"records": [r.to_dict() for r in records]})

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Record title is required."}), 400

    rec_type = (data.get("record_type") or "lab_report").strip().lower()
    if rec_type not in ("lab_report", "prescription", "diagnosis", "imaging", "vaccination", "note"):
        rec_type = "note"

    rec_date_str = (data.get("recorded_date") or date.today().isoformat()).strip()
    try:
        recorded_date = date.fromisoformat(rec_date_str)
    except ValueError:
        return jsonify({"error": "recorded_date must be YYYY-MM-DD."}), 400

    record = HealthRecord(
        user_id=user.id,
        doctor_id=data.get("doctor_id"),
        record_type=rec_type,
        title=title,
        summary=(data.get("summary") or "").strip() or None,
        diagnosis=(data.get("diagnosis") or "").strip() or None,
        prescribed_medications=(data.get("prescribed_medications") or "").strip() or None,
        lab_values=(data.get("lab_values") or "").strip() or None,
        recorded_date=recorded_date,
    )
    db.session.add(record)
    _create_notification(
        user.id,
        "Health Record Added",
        f"Saved '{title}' ({rec_type.replace('_', ' ')}) to your health records.",
        category="health",
        link_tab="records",
    )
    db.session.commit()
    return jsonify({"record": record.to_dict()}), 201


@api.route("/records/<int:record_id>", methods=["DELETE"])
def delete_health_record(record_id: int):
    user = _get_current_user()
    record = HealthRecord.query.filter_by(id=record_id, user_id=user.id).first()
    if not record:
        return jsonify({"error": "Health record not found."}), 404
    db.session.delete(record)
    db.session.commit()
    return jsonify({"deleted": True, "id": record_id})


@api.route("/records/<int:record_id>/explain", methods=["POST"])
def explain_record(record_id: int):
    user = _get_current_user()
    record = HealthRecord.query.filter_by(id=record_id, user_id=user.id).first()
    if not record:
        return jsonify({"error": "Health record not found."}), 404
    explanation = explain_health_record(record.to_dict(), user_profile=user.to_dict())
    record.ai_explanation = explanation
    db.session.commit()
    return jsonify({"record": record.to_dict()})


@api.route("/insights", methods=["GET"])
def ai_insights():
    """Return AI-synthesized preventive health recommendations & analytics from vitals and records."""
    user = _get_current_user()
    rows = (
        HealthMetric.query.filter_by(user_id=user.id)
        .order_by(HealthMetric.recorded_at.asc(), HealthMetric.id.asc())
        .all()
    )
    records = (
        HealthRecord.query.filter_by(user_id=user.id)
        .order_by(HealthRecord.recorded_date.desc(), HealthRecord.id.desc())
        .all()
    )
    summary = _compute_metric_summary(rows)
    use_external = request.args.get("refresh") in ("1", "true")
    recommendations = generate_ai_recommendations(
        user.to_dict(),
        summary,
        [r.to_dict() for r in records],
        use_external_ai=use_external,
    )

    analytics = {
        "bp_delta": None,
        "sleep_target_pct": None,
        "steps_goal_pct": None,
        "records_count": len(records),
    }
    avgs = summary.get("averages") or {}
    latest = summary.get("latest") or {}
    if len(rows) >= 2:
        first_sbp = next((r.systolic_bp for r in rows if r.systolic_bp is not None), None)
        last_sbp = latest.get("systolic_bp")
        if first_sbp and last_sbp:
            analytics["bp_delta"] = last_sbp - first_sbp
    if avgs.get("sleep_hours") is not None:
        analytics["sleep_target_pct"] = min(100, round((avgs["sleep_hours"] / 8.0) * 100))
    if avgs.get("steps") is not None:
        analytics["steps_goal_pct"] = min(100, round((avgs["steps"] / 10000.0) * 100))

    return jsonify({"insights": recommendations, "summary": summary, "analytics": analytics})


@api.route("/notifications", methods=["GET"])
def list_notifications():
    user = _get_current_user()
    items = (
        Notification.query.filter_by(user_id=user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(40)
        .all()
    )
    unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return jsonify({"notifications": [n.to_dict() for n in items], "unread_count": unread_count})


@api.route("/notifications/<int:notif_id>/read", methods=["PATCH"])
def mark_notification_read(notif_id: int):
    user = _get_current_user()
    notif = Notification.query.filter_by(id=notif_id, user_id=user.id).first()
    if not notif:
        return jsonify({"error": "Notification not found."}), 404
    notif.is_read = True
    db.session.commit()
    return jsonify({"notification": notif.to_dict()})


@api.route("/notifications/read-all", methods=["POST"])
def mark_all_notifications_read():
    user = _get_current_user()
    Notification.query.filter_by(user_id=user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"updated": True})


@api.route("/notifications/<int:notif_id>", methods=["DELETE"])
def delete_notification(notif_id: int):
    user = _get_current_user()
    notif = Notification.query.filter_by(id=notif_id, user_id=user.id).first()
    if not notif:
        return jsonify({"error": "Notification not found."}), 404
    db.session.delete(notif)
    db.session.commit()
    return jsonify({"deleted": True, "id": notif_id})


@api.route("/chat/sessions", methods=["GET", "POST"])
def chat_sessions():
    user = _get_current_user()
    if request.method == "GET":
        try:
            sessions = (
                ChatSession.query.filter_by(user_id=user.id)
                .order_by(ChatSession.updated_at.desc(), ChatSession.id.desc())
                .all()
            )
            return jsonify({"sessions": [s.to_dict(include_messages=False) for s in sessions]})
        except Exception:
            db.session.rollback()
            raise

    try:
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "New Health Consultation").strip()[:160]
        session = ChatSession(user_id=user.id, title=title)
        db.session.add(session)
        db.session.commit()
        return jsonify({"session": session.to_dict(include_messages=True)}), 201
    except Exception:
        db.session.rollback()
        raise


@api.route("/chat/sessions/<int:session_id>", methods=["GET"])
def get_chat_session(session_id: int):
    user = _get_current_user()
    session = ChatSession.query.filter_by(id=session_id, user_id=user.id).first()
    if not session:
        return jsonify({"error": "Chat session not found."}), 404
    return jsonify({"session": session.to_dict(include_messages=True)})


@api.route("/chat/message", methods=["POST"])
def send_chat_message():
    user = _get_current_user()
    data = request.get_json(silent=True) or {}
    message_text = (data.get("message") or "").strip()
    session_id = data.get("session_id")

    if not message_text:
        return jsonify({"error": "Message cannot be empty."}), 400

    session = None
    if session_id:
        session = ChatSession.query.filter_by(id=int(session_id), user_id=user.id).first()
    if not session:
        title = message_text[:55] + ("..." if len(message_text) > 55 else "")
        session = ChatSession(user_id=user.id, title=title)
        db.session.add(session)
        db.session.flush()

    recent_rows = (
        ChatMessage.query.filter_by(session_id=session.id)
        .order_by(ChatMessage.id.desc())
        .limit(6)
        .all()
    )
    chat_history = [
        {"role": row.sender, "content": row.content}
        for row in reversed(recent_rows)
    ]

    user_msg = ChatMessage(
        session_id=session.id,
        sender="user",
        content=message_text,
        triage_level="info",
    )
    db.session.add(user_msg)

    latest_metric_row = (
        HealthMetric.query.filter_by(user_id=user.id)
        .order_by(HealthMetric.recorded_at.desc(), HealthMetric.id.desc())
        .first()
    )
    latest_metric = latest_metric_row.to_dict() if latest_metric_row else None

    ai_result = generate_health_response(
        message_text,
        latest_metric=latest_metric,
        user_profile=user.to_dict(),
        history=chat_history,
    )

    assistant_msg = ChatMessage(
        session_id=session.id,
        sender="assistant",
        content=ai_result["reply"],
        triage_level=ai_result["triage_level"],
        recommended_specialty=ai_result["recommended_specialty"],
        metadata_json=json.dumps(ai_result["metadata"]),
    )
    db.session.add(assistant_msg)
    session.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()

    return jsonify(
        {
            "session": session.to_dict(include_messages=False),
            "user_message": user_msg.to_dict(),
            "assistant_message": assistant_msg.to_dict(),
        }
    ), 201


# -------------------- Doctor Dashboard Routes --------------------


@api.route("/doctor/dashboard", methods=["GET"])
def doctor_dashboard():
    user = _get_current_user()
    if user.role not in ("doctor", "admin"):
        return jsonify({"error": "Doctor or Admin access required."}), 403

    explicit_doc_id = request.args.get("doctor_id", type=int)
    doctor = _get_doctor_for_user(user, explicit_doctor_id=explicit_doc_id)
    if not doctor:
        return jsonify({"error": "No doctor profile linked to this account."}), 404

    appts = (
        Appointment.query.filter_by(doctor_id=doctor.id)
        .order_by(Appointment.appointment_date.asc(), Appointment.id.desc())
        .all()
    )

    patient_ids = sorted({a.user_id for a in appts})
    patients = []
    for pid in patient_ids:
        p = db.session.get(User, pid)
        if not p:
            continue
        latest_m = (
            HealthMetric.query.filter_by(user_id=p.id)
            .order_by(HealthMetric.recorded_at.desc(), HealthMetric.id.desc())
            .first()
        )
        rec_count = HealthRecord.query.filter_by(user_id=p.id).count()
        recent_records = (
            HealthRecord.query.filter_by(user_id=p.id)
            .order_by(HealthRecord.recorded_date.desc(), HealthRecord.id.desc())
            .limit(5)
            .all()
        )
        patients.append(
            {
                "id": p.id,
                "full_name": p.full_name,
                "email": p.email,
                "age": p.age,
                "blood_group": p.blood_group,
                "allergies": p.allergies or "",
                "chronic_conditions": p.chronic_conditions or "",
                "latest_metric": latest_m.to_dict() if latest_m else None,
                "records_count": rec_count,
                "recent_records": [r.to_dict() for r in recent_records],
            }
        )

    confirmed_cnt = sum(1 for a in appts if a.status == "confirmed")
    completed_cnt = sum(1 for a in appts if a.status == "completed")
    telehealth_cnt = sum(1 for a in appts if a.visit_type == "telehealth")

    return jsonify(
        {
            "doctor": doctor.to_dict(),
            "stats": {
                "total_appointments": len(appts),
                "confirmed": confirmed_cnt,
                "completed": completed_cnt,
                "telehealth": telehealth_cnt,
                "patients_count": len(patients),
            },
            "appointments": [a.to_dict() for a in appts],
            "patients": patients,
        }
    )


@api.route("/doctor/appointments/<int:appointment_id>", methods=["PATCH"])
def doctor_update_appointment(appointment_id: int):
    user = _get_current_user()
    if user.role not in ("doctor", "admin"):
        return jsonify({"error": "Doctor or Admin access required."}), 403

    doctor = _get_doctor_for_user(user)
    appt = db.session.get(Appointment, appointment_id)
    if not appt or (user.role == "doctor" and doctor and appt.doctor_id != doctor.id):
        return jsonify({"error": "Appointment not found for this doctor."}), 404

    data = request.get_json(silent=True) or {}
    if "status" in data:
        new_status = (data["status"] or "").strip().lower()
        if new_status not in ("confirmed", "completed", "cancelled"):
            return jsonify({"error": "Invalid appointment status."}), 400
        appt.status = new_status
    if "doctor_notes" in data:
        appt.doctor_notes = (data.get("doctor_notes") or "").strip() or None

    _create_notification(
        appt.user_id,
        f"Doctor Update: {appt.status.title()}",
        f"{appt.doctor.name if appt.doctor else 'Your doctor'} updated your {appt.appointment_date.isoformat()} appointment to {appt.status}."
        + (f" Note: {appt.doctor_notes}" if appt.doctor_notes else ""),
        category="appointment",
        link_tab="appointments",
    )
    db.session.commit()
    return jsonify({"appointment": appt.to_dict()})


@api.route("/doctor/profile", methods=["PATCH"])
def doctor_update_profile():
    user = _get_current_user()
    if user.role not in ("doctor", "admin"):
        return jsonify({"error": "Doctor or Admin access required."}), 403

    data = request.get_json(silent=True) or {}
    doctor = _get_doctor_for_user(user, explicit_doctor_id=data.get("doctor_id"))
    if not doctor:
        return jsonify({"error": "No doctor profile found."}), 404

    if "consultation_fee" in data and data["consultation_fee"] not in (None, ""):
        doctor.consultation_fee = max(0, int(data["consultation_fee"]))
    if "telehealth_available" in data:
        doctor.telehealth_available = bool(data["telehealth_available"])
    if "bio" in data:
        doctor.bio = (data.get("bio") or "").strip()
    if "available_slots" in data and isinstance(data["available_slots"], list):
        slots = [str(s).strip() for s in data["available_slots"] if str(s).strip()]
        doctor.available_slots_json = json.dumps(slots)

    db.session.commit()
    return jsonify({"doctor": doctor.to_dict()})


@api.route("/doctor/records", methods=["POST"])
def doctor_add_patient_record():
    user = _get_current_user()
    if user.role not in ("doctor", "admin"):
        return jsonify({"error": "Doctor or Admin access required."}), 403

    doctor = _get_doctor_for_user(user)
    data = request.get_json(silent=True) or {}
    patient_id = data.get("patient_id")
    title = (data.get("title") or "").strip()
    if not patient_id or not title:
        return jsonify({"error": "patient_id and title are required."}), 400

    patient = db.session.get(User, int(patient_id))
    if not patient:
        return jsonify({"error": "Patient not found."}), 404

    rec_date_str = (data.get("recorded_date") or date.today().isoformat()).strip()
    try:
        recorded_date = date.fromisoformat(rec_date_str)
    except ValueError:
        return jsonify({"error": "recorded_date must be YYYY-MM-DD."}), 400

    record = HealthRecord(
        user_id=patient.id,
        doctor_id=doctor.id if doctor else None,
        record_type=(data.get("record_type") or "prescription").strip().lower(),
        title=title,
        summary=(data.get("summary") or "").strip() or None,
        diagnosis=(data.get("diagnosis") or "").strip() or None,
        prescribed_medications=(data.get("prescribed_medications") or "").strip() or None,
        lab_values=(data.get("lab_values") or "").strip() or None,
        recorded_date=recorded_date,
    )
    db.session.add(record)
    _create_notification(
        patient.id,
        "New Clinical Record from Doctor",
        f"{doctor.name if doctor else 'Your clinician'} added '{title}' to your Health Records.",
        category="health",
        link_tab="records",
    )
    db.session.commit()
    return jsonify({"record": record.to_dict()}), 201


# -------------------- Admin Dashboard Routes --------------------


@api.route("/admin/overview", methods=["GET"])
def admin_overview():
    user = _get_current_user()
    if user.role != "admin":
        return jsonify({"error": "Admin access required."}), 403

    total_users = User.query.count()
    patients_count = User.query.filter_by(role="patient").count()
    doctors_users_count = User.query.filter_by(role="doctor").count()
    total_doctors = Doctor.query.count()
    approved_doctors = Doctor.query.filter_by(verification_status="approved").count()
    pending_doctors = Doctor.query.filter_by(verification_status="pending").count()
    total_appointments = Appointment.query.count()
    confirmed_appointments = Appointment.query.filter_by(status="confirmed").count()
    completed_appointments = Appointment.query.filter_by(status="completed").count()
    cancelled_appointments = Appointment.query.filter_by(status="cancelled").count()
    total_records = HealthRecord.query.count()
    total_metrics = HealthMetric.query.count()
    total_chats = ChatSession.query.count()
    total_messages = ChatMessage.query.count()

    return jsonify(
        {
            "kpis": {
                "total_users": total_users,
                "patients_count": patients_count,
                "doctors_users_count": doctors_users_count,
                "total_doctors": total_doctors,
                "approved_doctors": approved_doctors,
                "pending_doctors": pending_doctors,
                "total_appointments": total_appointments,
                "confirmed_appointments": confirmed_appointments,
                "completed_appointments": completed_appointments,
                "cancelled_appointments": cancelled_appointments,
                "total_records": total_records,
                "total_metrics": total_metrics,
                "total_chats": total_chats,
                "total_messages": total_messages,
            }
        }
    )


@api.route("/admin/users", methods=["GET"])
def admin_list_users():
    user = _get_current_user()
    if user.role != "admin":
        return jsonify({"error": "Admin access required."}), 403

    role_filter = (request.args.get("role") or "").strip().lower()
    q = (request.args.get("q") or "").strip()
    query = User.query
    if role_filter and role_filter != "all":
        query = query.filter_by(role=role_filter)
    if q:
        pattern = f"%{q}%"
        query = query.filter(or_(User.full_name.ilike(pattern), User.email.ilike(pattern)))
    users = query.order_by(User.id.asc()).all()
    return jsonify({"users": [u.to_dict() for u in users]})


@api.route("/admin/users/<int:target_user_id>", methods=["PATCH"])
def admin_update_user(target_user_id: int):
    user = _get_current_user()
    if user.role != "admin":
        return jsonify({"error": "Admin access required."}), 403

    target = db.session.get(User, target_user_id)
    if not target:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    if "status" in data:
        new_status = (data["status"] or "").strip().lower()
        if new_status not in ("active", "suspended"):
            return jsonify({"error": "Invalid user status."}), 400
        if target.id == user.id and new_status == "suspended":
            return jsonify({"error": "You cannot suspend your own admin account."}), 400
        target.status = new_status
    if "role" in data:
        new_role = (data["role"] or "").strip().lower()
        if new_role not in ("patient", "doctor", "admin"):
            return jsonify({"error": "Invalid role."}), 400
        target.role = new_role

    db.session.commit()
    return jsonify({"user": target.to_dict()})


@api.route("/admin/doctors", methods=["GET", "POST"])
def admin_doctors():
    user = _get_current_user()
    if user.role != "admin":
        return jsonify({"error": "Admin access required."}), 403

    if request.method == "GET":
        docs = Doctor.query.order_by(Doctor.id.asc()).all()
        return jsonify({"doctors": [d.to_dict() for d in docs]})

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    specialty = (data.get("specialty") or "").strip()
    clinic_name = (data.get("clinic_name") or "").strip()
    city = (data.get("city") or "").strip()
    if not name or not specialty or not clinic_name or not city:
        return jsonify({"error": "name, specialty, clinic_name, and city are required."}), 400

    slots = data.get("available_slots") or ["09:00 AM", "11:00 AM", "02:00 PM", "04:00 PM"]
    if isinstance(slots, str):
        slots = [s.strip() for s in slots.split(",") if s.strip()]

    doc = Doctor(
        name=name,
        specialty=specialty,
        clinic_name=clinic_name,
        city=city,
        address=(data.get("address") or "Medical Center Suite 100").strip(),
        rating=float(data.get("rating") or 4.85),
        experience_years=int(data.get("experience_years") or 8),
        consultation_fee=int(data.get("consultation_fee") or 100),
        telehealth_available=bool(data.get("telehealth_available", True)),
        verification_status=(data.get("verification_status") or "approved").strip().lower(),
        bio=(data.get("bio") or "").strip(),
        available_slots_json=json.dumps(slots),
    )
    db.session.add(doc)
    db.session.commit()
    return jsonify({"doctor": doc.to_dict()}), 201


@api.route("/admin/doctors/<int:doctor_id>", methods=["PATCH"])
def admin_update_doctor(doctor_id: int):
    user = _get_current_user()
    if user.role != "admin":
        return jsonify({"error": "Admin access required."}), 403

    doc = db.session.get(Doctor, doctor_id)
    if not doc:
        return jsonify({"error": "Doctor not found."}), 404

    data = request.get_json(silent=True) or {}
    if "verification_status" in data:
        vs = (data["verification_status"] or "").strip().lower()
        if vs not in ("approved", "pending", "suspended"):
            return jsonify({"error": "Invalid verification_status."}), 400
        doc.verification_status = vs
        linked_doc_user = User.query.filter_by(doctor_id=doc.id).first()
        if linked_doc_user:
            _create_notification(
                linked_doc_user.id,
                f"Doctor Profile {vs.title()}",
                f"Administrator updated your verification status to '{vs}'.",
                category="system",
                link_tab="doctor",
            )
    if "consultation_fee" in data and data["consultation_fee"] not in (None, ""):
        doc.consultation_fee = int(data["consultation_fee"])
    if "telehealth_available" in data:
        doc.telehealth_available = bool(data["telehealth_available"])

    db.session.commit()
    return jsonify({"doctor": doc.to_dict()})


@api.route("/admin/appointments", methods=["GET"])
def admin_list_appointments():
    user = _get_current_user()
    if user.role != "admin":
        return jsonify({"error": "Admin access required."}), 403

    appts = Appointment.query.order_by(Appointment.appointment_date.desc(), Appointment.id.desc()).all()
    return jsonify({"appointments": [a.to_dict() for a in appts]})


@api.route("/admin/notifications/broadcast", methods=["POST"])
def admin_broadcast_notification():
    user = _get_current_user()
    if user.role != "admin":
        return jsonify({"error": "Admin access required."}), 403

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    message = (data.get("message") or "").strip()
    target_role = (data.get("target_role") or "all").strip().lower()
    if not title or not message:
        return jsonify({"error": "title and message are required."}), 400

    query = User.query.filter_by(status="active")
    if target_role in ("patient", "doctor", "admin"):
        query = query.filter_by(role=target_role)
    recipients = query.all()
    for recipient in recipients:
        _create_notification(recipient.id, title, message, category="system", link_tab=None)
    db.session.commit()
    return jsonify({"sent_count": len(recipients)}), 201
