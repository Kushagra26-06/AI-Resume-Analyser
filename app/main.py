from pathlib import Path
from dotenv import load_dotenv
from fastapi import Body, Cookie, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.database import (
    authenticate_user,
    create_session_token,
    create_user,
    get_user_analyses,
    init_db,
    save_analysis,
    verify_session_token,
)
from app.llm_service import generate_llm_insights
from app.nlp_matcher import analyze_keywords
from app.parser import extract_resume_text
from app.pdf_report import generate_pdf_report
from app.scoring import compute_overall_score
from app.semantic_engine import compute_semantic_similarity

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg", ".webp"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

app = FastAPI(title="AI Resume Analyser", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
init_db()


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/auth/register")
async def register(payload: dict = Body(...)) -> JSONResponse:
    try:
        user = create_user(payload.get("email", ""), payload.get("password", ""))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    token = create_session_token(user["id"], user["email"])
    resp = JSONResponse({"user": user})
    resp.set_cookie("session_token", token, httponly=True, samesite="lax")
    return resp


@app.post("/api/auth/login")
async def login(payload: dict = Body(...)) -> JSONResponse:
    try:
        user = authenticate_user(payload.get("email", ""), payload.get("password", ""))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    token = create_session_token(user["id"], user["email"])
    resp = JSONResponse({"user": user})
    resp.set_cookie("session_token", token, httponly=True, samesite="lax")
    return resp


@app.post("/api/auth/logout")
async def logout() -> JSONResponse:
    resp = JSONResponse({"status": "logged_out"})
    resp.delete_cookie("session_token")
    return resp


@app.get("/api/auth/me")
async def get_me(session_token: str | None = Cookie(default=None)) -> dict:
    user = verify_session_token(session_token)
    return {"user": user}


@app.get("/api/history")
async def get_history(session_token: str | None = Cookie(default=None)) -> dict:
    user = verify_session_token(session_token)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return {"items": get_user_analyses(user["id"])}


@app.post("/api/upload")
async def upload_resume(
    resume: UploadFile = File(...),
    job_description: str = Form(...),
    session_token: str | None = Cookie(default=None),
) -> dict:
    if not resume.filename:
        raise HTTPException(status_code=400, detail="No resume file provided.")

    ext = Path(resume.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, DOCX, TXT.",
        )

    content = await resume.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 5 MB limit.")

    jd_clean = job_description.strip()
    if len(jd_clean) < 20:
        raise HTTPException(
            status_code=400,
            detail="Please provide a job description (at least 20 characters).",
        )

    try:
        resume_text = await extract_resume_text(resume.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    nlp_result = analyze_keywords(resume_text, jd_clean)
    semantic_result = await compute_semantic_similarity(resume_text, jd_clean)
    llm_result = await generate_llm_insights(
        resume_text=resume_text,
        jd_text=jd_clean,
        matched_skills=nlp_result["matched_skills"],
        missing_skills=nlp_result["missing_skills"],
        keyword_score=nlp_result["keyword_score"],
    )

    scoring_result = compute_overall_score(
        keyword_score=nlp_result["keyword_score"],
        semantic_score=semantic_result["semantic_score"],
        skill_coverage=nlp_result["skill_coverage"],
    )

    result = {
        "status": "analyzed",
        "filename": resume.filename,
        "file_type": ext,
        "file_size_bytes": len(content),
        "resume_char_count": len(resume_text),
        "resume_word_count": len(resume_text.split()),
        "job_description_length": len(jd_clean),
        "scoring": scoring_result,
        "nlp": nlp_result,
        "semantic": semantic_result,
        "llm": llm_result,
        "extracted_preview": resume_text[:400] + ("..." if len(resume_text) > 400 else ""),
        "message": "Analysis complete.",
    }

    user = verify_session_token(session_token)
    if user:
        result["saved_id"] = save_analysis(user["id"], result)

    return result


@app.post("/api/report/pdf")
async def download_pdf_report(analysis: dict = Body(...)) -> Response:
    pdf_bytes = generate_pdf_report(analysis)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="resume_compatibility_report.pdf"'
        },
    )
