import pytest
from app import create_app
from app.models import db


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_medibot.db"
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "DB_ENGINE_MODE": "sqlite-test",
            "SKIP_SEED": False,
        }
    )
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["db_engine"] == "sqlite-test"


def test_chatbot_triage_and_specialty_recommendation(client, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    # Urgent cardiac prompt
    urgent_res = client.post(
        "/api/chat/message",
        json={"message": "I am having sudden chest pain and shortness of breath"},
    )
    assert urgent_res.status_code == 201
    urgent_data = urgent_res.get_json()
    assert urgent_data["assistant_message"]["triage_level"] == "urgent"
    assert urgent_data["assistant_message"]["recommended_specialty"] == "Cardiology"

    # Routine endocrine follow-up in same session
    session_id = urgent_data["session"]["id"]
    routine_res = client.post(
        "/api/chat/message",
        json={"session_id": session_id, "message": "How do I keep my blood glucose steady?"},
    )
    assert routine_res.status_code == 201
    routine_data = routine_res.get_json()
    assert routine_data["assistant_message"]["recommended_specialty"] == "Endocrinology"

    session_res = client.get(f"/api/chat/sessions/{session_id}")
    assert session_res.status_code == 200
    assert len(session_res.get_json()["session"]["messages"]) == 4


def test_doctor_discovery_and_appointment_booking(client):
    docs_res = client.get("/api/doctors?specialty=Cardiology&telehealth=true")
    assert docs_res.status_code == 200
    doctors = docs_res.get_json()["doctors"]
    assert len(doctors) >= 1
    doctor_id = doctors[0]["id"]

    book_res = client.post(
        "/api/appointments",
        json={
            "doctor_id": doctor_id,
            "appointment_date": "2026-12-28",
            "time_slot": "01:30 PM",
            "visit_type": "telehealth",
            "reason": "Blood pressure follow-up",
        },
    )
    assert book_res.status_code == 201
    appt_id = book_res.get_json()["appointment"]["id"]

    # Double-booking same slot should return 409
    conflict_res = client.post(
        "/api/appointments",
        json={
            "doctor_id": doctor_id,
            "appointment_date": "2026-12-28",
            "time_slot": "01:30 PM",
            "visit_type": "telehealth",
            "reason": "Duplicate slot test",
        },
    )
    assert conflict_res.status_code == 409

    cancel_res = client.patch(f"/api/appointments/{appt_id}", json={"status": "cancelled"})
    assert cancel_res.status_code == 200
    assert cancel_res.get_json()["appointment"]["status"] == "cancelled"


def test_health_metrics_logging_and_insights(client):
    create_res = client.post(
        "/api/metrics",
        json={
            "recorded_at": "2026-12-15",
            "heart_rate": 72,
            "systolic_bp": 142,
            "diastolic_bp": 88,
            "blood_glucose": 105,
            "spo2": 98,
            "sleep_hours": 7.5,
            "steps": 8400,
            "notes": "Test check",
        },
    )
    assert create_res.status_code == 201
    metric_id = create_res.get_json()["metric"]["id"]

    metrics_res = client.get("/api/metrics")
    assert metrics_res.status_code == 200
    summary = metrics_res.get_json()["summary"]
    assert summary["latest"]["systolic_bp"] == 142
    assert any("Systolic BP" in a["message"] for a in summary["alerts"])

    insights_res = client.get("/api/insights")
    assert insights_res.status_code == 200
    assert len(insights_res.get_json()["insights"]) >= 1

    del_res = client.delete(f"/api/metrics/{metric_id}")
    assert del_res.status_code == 200


def test_chatbot_uses_groq_when_configured(client, monkeypatch):
    import io
    import json
    import urllib.request

    captured = {}

    class FakeResp:
        def __init__(self, payload: dict):
            self._data = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(req, timeout=0):
        captured["url"] = req.full_url
        captured["auth"] = req.headers.get("Authorization")
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return FakeResp(
            {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "reply": "Stay hydrated and monitor your temperature.",
                                    "triage_level": "routine",
                                    "recommended_specialty": "General Medicine",
                                    "guidance": ["Rest well", "Drink fluids", "Monitor fever"],
                                    "red_flags": ["High fever > 103F", "Confusion"],
                                    "follow_ups": ["Check hydration tips", "Book General Medicine", "When to see a doctor"],
                                }
                            )
                        }
                    }
                ]
            }
        )

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy_key")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    res = client.post(
        "/api/chat/message",
        json={"message": "I have a mild fever and body aches since this morning"},
    )
    assert res.status_code == 201
    assistant = res.get_json()["assistant_message"]
    assert captured["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert captured["auth"] == "Bearer gsk_test_dummy_key"
    assert captured["body"]["model"] == "openai/gpt-oss-120b"
    assert assistant["metadata"]["engine"] == "groq-api"
    assert assistant["recommended_specialty"] == "General Medicine"


def test_health_records_and_notifications(client, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    list_res = client.get("/api/records")
    assert list_res.status_code == 200
    assert len(list_res.get_json()["records"]) >= 1

    create_res = client.post(
        "/api/records",
        json={
            "record_type": "lab_report",
            "title": "Vitamin D & Iron Panel",
            "diagnosis": "Mild Vitamin D insufficiency",
            "lab_values": "25-OH Vitamin D: 22 ng/mL | Ferritin: 65 ng/mL",
            "recorded_date": "2026-12-16",
        },
    )
    assert create_res.status_code == 201
    rec_id = create_res.get_json()["record"]["id"]

    explain_res = client.post(f"/api/records/{rec_id}/explain")
    assert explain_res.status_code == 200
    assert "Vitamin D" in explain_res.get_json()["record"]["ai_explanation"]

    notif_res = client.get("/api/notifications")
    assert notif_res.status_code == 200
    assert notif_res.get_json()["unread_count"] >= 1

    read_all = client.post("/api/notifications/read-all")
    assert read_all.status_code == 200
    assert client.get("/api/notifications").get_json()["unread_count"] == 0

    del_res = client.delete(f"/api/records/{rec_id}")
    assert del_res.status_code == 200


def test_doctor_and_admin_dashboards(client):
    # Patient cannot access doctor or admin endpoints
    assert client.get("/api/doctor/dashboard").status_code == 403
    assert client.get("/api/admin/overview").status_code == 403

    # Doctor login and workflow
    doc_login = client.post(
        "/api/auth/login",
        json={"email": "elena.vance@medibot.health", "password": "doctor123"},
    )
    assert doc_login.status_code == 200
    doc_headers = {"Authorization": f"Bearer {doc_login.get_json()['token']}"}

    dash_res = client.get("/api/doctor/dashboard", headers=doc_headers)
    assert dash_res.status_code == 200
    dash_data = dash_res.get_json()
    assert dash_data["doctor"]["specialty"] == "Cardiology"
    assert len(dash_data["appointments"]) >= 1
    appt_id = dash_data["appointments"][0]["id"]
    patient_id = dash_data["patients"][0]["id"]

    upd_appt = client.patch(
        f"/api/doctor/appointments/{appt_id}",
        headers=doc_headers,
        json={"status": "completed", "doctor_notes": "Continue home BP monitoring."},
    )
    assert upd_appt.status_code == 200
    assert upd_appt.get_json()["appointment"]["status"] == "completed"

    add_rx = client.post(
        "/api/doctor/records",
        headers=doc_headers,
        json={
            "patient_id": patient_id,
            "record_type": "prescription",
            "title": "Follow-up Lifestyle Plan",
            "prescribed_medications": "Daily 30 min brisk walk",
        },
    )
    assert add_rx.status_code == 201

    # Admin login and workflow
    admin_login = client.post(
        "/api/auth/login",
        json={"email": "admin@medibot.health", "password": "admin123"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.get_json()['token']}"}

    ov_res = client.get("/api/admin/overview", headers=admin_headers)
    assert ov_res.status_code == 200
    assert ov_res.get_json()["kpis"]["total_users"] >= 3

    add_doc = client.post(
        "/api/admin/doctors",
        headers=admin_headers,
        json={
            "name": "Dr. Aarav Mehta, MD",
            "specialty": "Cardiology",
            "clinic_name": "CarePlus Clinic",
            "city": "Seattle",
        },
    )
    assert add_doc.status_code == 201

    bcast = client.post(
        "/api/admin/notifications/broadcast",
        headers=admin_headers,
        json={"title": "System Check", "message": "Platform operational.", "target_role": "all"},
    )
    assert bcast.status_code == 201
    assert bcast.get_json()["sent_count"] >= 3
