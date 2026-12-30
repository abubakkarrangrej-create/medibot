import json
from datetime import datetime, date, timezone


def utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    role = db.Column(db.String(20), default="patient", nullable=False)
    status = db.Column(db.String(20), default="active", nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    age = db.Column(db.Integer, nullable=True)
    blood_group = db.Column(db.String(10), nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    chronic_conditions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow_naive, nullable=False)

    appointments = db.relationship("Appointment", backref="user", cascade="all, delete-orphan")
    metrics = db.relationship("HealthMetric", backref="user", cascade="all, delete-orphan")
    health_records = db.relationship("HealthRecord", backref="user", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", backref="user", cascade="all, delete-orphan")
    chat_sessions = db.relationship("ChatSession", backref="user", cascade="all, delete-orphan")

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone or "",
            "role": self.role or "patient",
            "status": self.status or "active",
            "doctor_id": self.doctor_id,
            "age": self.age,
            "blood_group": self.blood_group,
            "allergies": self.allergies or "",
            "chronic_conditions": self.chronic_conditions or "",
            "created_at": self.created_at.isoformat(),
        }


class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    specialty = db.Column(db.String(100), nullable=False)
    clinic_name = db.Column(db.String(160), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    rating = db.Column(db.Float, default=4.8, nullable=False)
    experience_years = db.Column(db.Integer, default=8, nullable=False)
    consultation_fee = db.Column(db.Integer, default=60, nullable=False)
    telehealth_available = db.Column(db.Boolean, default=True, nullable=False)
    verification_status = db.Column(db.String(20), default="approved", nullable=False)
    bio = db.Column(db.Text, nullable=True)
    available_slots_json = db.Column(db.Text, nullable=False)

    appointments = db.relationship("Appointment", backref="doctor", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        try:
            slots = json.loads(self.available_slots_json)
        except Exception:
            slots = []
        return {
            "id": self.id,
            "name": self.name,
            "specialty": self.specialty,
            "clinic_name": self.clinic_name,
            "city": self.city,
            "address": self.address,
            "rating": round(float(self.rating), 2),
            "experience_years": self.experience_years,
            "consultation_fee": self.consultation_fee,
            "telehealth_available": self.telehealth_available,
            "verification_status": self.verification_status or "approved",
            "bio": self.bio or "",
            "available_slots": slots,
        }


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    time_slot = db.Column(db.String(30), nullable=False)
    visit_type = db.Column(db.String(20), default="in-person", nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default="confirmed", nullable=False)
    doctor_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "patient_name": self.user.full_name if self.user else None,
            "patient_email": self.user.email if self.user else None,
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor.name if self.doctor else None,
            "doctor_specialty": self.doctor.specialty if self.doctor else None,
            "clinic_name": self.doctor.clinic_name if self.doctor else None,
            "city": self.doctor.city if self.doctor else None,
            "appointment_date": self.appointment_date.isoformat()
            if isinstance(self.appointment_date, date)
            else str(self.appointment_date),
            "time_slot": self.time_slot,
            "visit_type": self.visit_type,
            "reason": self.reason,
            "status": self.status,
            "doctor_notes": self.doctor_notes or "",
            "created_at": self.created_at.isoformat(),
        }


class HealthMetric(db.Model):
    __tablename__ = "health_metrics"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    recorded_at = db.Column(db.Date, nullable=False)
    heart_rate = db.Column(db.Integer, nullable=True)
    systolic_bp = db.Column(db.Integer, nullable=True)
    diastolic_bp = db.Column(db.Integer, nullable=True)
    blood_glucose = db.Column(db.Float, nullable=True)
    spo2 = db.Column(db.Integer, nullable=True)
    weight_kg = db.Column(db.Float, nullable=True)
    sleep_hours = db.Column(db.Float, nullable=True)
    steps = db.Column(db.Integer, nullable=True)
    notes = db.Column(db.String(255), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "recorded_at": self.recorded_at.isoformat()
            if isinstance(self.recorded_at, date)
            else str(self.recorded_at),
            "heart_rate": self.heart_rate,
            "systolic_bp": self.systolic_bp,
            "diastolic_bp": self.diastolic_bp,
            "blood_glucose": self.blood_glucose,
            "spo2": self.spo2,
            "weight_kg": self.weight_kg,
            "sleep_hours": self.sleep_hours,
            "steps": self.steps,
            "notes": self.notes or "",
        }


class ChatSession(db.Model):
    __tablename__ = "chat_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow_naive, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow_naive, onupdate=utcnow_naive, nullable=False)

    messages = db.relationship(
        "ChatMessage",
        backref="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at.asc(), ChatMessage.id.asc()",
    )

    def to_dict(self, include_messages: bool = False) -> dict:
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "message_count": len(self.messages),
        }
        if include_messages:
            data["messages"] = [m.to_dict() for m in self.messages]
        return data


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    sender = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    triage_level = db.Column(db.String(20), default="info", nullable=False)
    recommended_specialty = db.Column(db.String(100), nullable=True)
    metadata_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        meta = {}
        if self.metadata_json:
            try:
                meta = json.loads(self.metadata_json)
            except Exception:
                meta = {}
        return {
            "id": self.id,
            "session_id": self.session_id,
            "sender": self.sender,
            "content": self.content,
            "triage_level": self.triage_level,
            "recommended_specialty": self.recommended_specialty,
            "metadata": meta,
            "created_at": self.created_at.isoformat(),
        }


class HealthRecord(db.Model):
    __tablename__ = "health_records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    record_type = db.Column(db.String(40), default="lab_report", nullable=False)
    title = db.Column(db.String(200), nullable=False)
    summary = db.Column(db.Text, nullable=True)
    diagnosis = db.Column(db.String(255), nullable=True)
    prescribed_medications = db.Column(db.Text, nullable=True)
    lab_values = db.Column(db.Text, nullable=True)
    recorded_date = db.Column(db.Date, default=date.today, nullable=False)
    ai_explanation = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow_naive, nullable=False)

    doctor = db.relationship("Doctor", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor.name if self.doctor else None,
            "record_type": self.record_type,
            "title": self.title,
            "summary": self.summary or "",
            "diagnosis": self.diagnosis or "",
            "prescribed_medications": self.prescribed_medications or "",
            "lab_values": self.lab_values or "",
            "recorded_date": self.recorded_date.isoformat()
            if isinstance(self.recorded_date, date)
            else str(self.recorded_date),
            "ai_explanation": self.ai_explanation or "",
            "created_at": self.created_at.isoformat(),
        }


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), default="system", nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    link_tab = db.Column(db.String(40), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "message": self.message,
            "category": self.category,
            "is_read": bool(self.is_read),
            "link_tab": self.link_tab or "",
            "created_at": self.created_at.isoformat(),
        }
