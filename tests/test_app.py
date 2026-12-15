import os
from fastapi.testclient import TestClient

from app.main import app
from app.nlp_matcher import analyze_keywords
from app.scoring import compute_overall_score

client = TestClient(app)


def test_nlp_keyword_matching():
    res = analyze_keywords(
        "Python FastAPI developer with SQL and Docker",
        "Looking for Python, FastAPI, AWS, and Kubernetes",
    )
    assert "python" in res["matched_skills"]
    assert "fastapi" in res["matched_skills"]
    assert "aws" in res["missing_skills"]
    assert res["keyword_score"] > 0


def test_overall_scoring():
    res = compute_overall_score(80.0, 80.0, 80.0)
    assert res["overall_score"] == 80.0
    assert res["verdict"] == "Strong Match"


def test_upload_and_pdf_report():
    resp = client.post(
        "/api/upload",
        files={"resume": ("resume.txt", b"Python FastAPI Docker SQL developer")},
        data={"job_description": "Seeking Python FastAPI engineer with Docker and AWS."},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "scoring" in data
    assert "nlp" in data

    pdf_resp = client.post("/api/report/pdf", json=data)
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-")


def test_auth_and_history_flow():
    email = f"user_{os.getpid()}@example.com"
    reg = client.post("/api/auth/register", json={"email": email, "password": "secret123"})
    assert reg.status_code == 200

    upload = client.post(
        "/api/upload",
        files={"resume": ("cv.txt", b"Python developer with FastAPI and SQL")},
        data={"job_description": "Python FastAPI engineer needed for backend APIs."},
    )
    assert upload.status_code == 200
    assert "saved_id" in upload.json()

    hist = client.get("/api/history")
    assert hist.status_code == 200
    assert len(hist.json()["items"]) >= 1
