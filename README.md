<div align="center">

# AI Resume Analyser

**AI-powered resume-to-job compatibility engine with NLP keyword matching, semantic similarity, Gemini AI gap analysis, and downloadable ReportLab PDF reports.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-ML%20%2F%20NLP-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-AI%20%26%20Vision-4285F4?logo=google&logoColor=white)](https://ai.google.dev/)
[![ReportLab](https://img.shields.io/badge/ReportLab-PDF%20Reports-0F172A)](https://www.reportlab.com/)

</div>

---

## Problem Statement

Job seekers often struggle to understand whether their resumes meet the requirements of a particular job opportunity. Manually identifying missing skills, experience gaps, and relevant keywords is time-consuming and error-prone.

## Proposed Solution

**AI Resume Analyser** is a full-stack web application that:
1. Extracts text from uploaded resumes (`.pdf`, `.docx`, `.txt`, and images).
2. Performs **NLP keyword matching** (TF-IDF + skill taxonomy) and **semantic similarity** (Gemini Embeddings / local LSA).
3. Computes a weighted **Job Compatibility Score** and **Fit Verdict**.
4. Uses **Google Gemini (`gemini-3.5-flash-lite`)** to identify experience gaps and generate personalized improvement recommendations.
5. Exports a clean, downloadable **PDF Compatibility Report** via **ReportLab**.

---

## Architecture

```mermaid
flowchart LR
    A["Resume (PDF / DOCX / TXT / Image) + Job Description"] --> B["Parser (pypdf / python-docx / Gemini Vision)"]
    B --> C["NLP Keyword Matcher (TF-IDF + Skills)"]
    B --> D["Semantic Engine (Gemini Embeddings / LSA)"]
    C --> E["Scoring & Gap Analysis"]
    D --> E
    E --> F["Gemini LLM Recommendations"]
    F --> G["Web UI + ReportLab PDF Report"]
    E --> H["SQLite History (Optional Auth)"]
```

---

## Key Features

| Feature | Description |
| :--- | :--- |
| **Multi-Format Parsing** | Supports `.pdf`, `.docx`, `.txt`, and image resumes (`.png`, `.jpg`, `.jpeg`, `.webp`). |
| **Hybrid NLP + ML** | Combines TF-IDF cosine similarity, boundary-aware skill extraction, and LSA (`TruncatedSVD`). |
| **Gemini AI Integration** | Uses `gemini-3.5-flash-lite` for executive summaries, experience gaps, and tailored tips (with local fallback). |
| **Compatibility Scoring** | Weighted overall score with verdict (`Strong Match`, `Good Fit`, `Moderate Fit`, `Needs Improvement`). |
| **PDF Report Export** | One-click downloadable PDF report built with **ReportLab**. |
| **Accounts & History** | Guest mode works out of the box; optional Sign Up / Log In saves analysis history in **SQLite**. |

---

## Quick Start

### 1. Clone & Install
```bash
git clone <your-repo-url>
cd "AI Resume Analyser"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment (Optional)
Copy `.env.example` to `.env` and add your Google AI Studio key for Gemini AI & Image OCR:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Launch the App
- **Windows (One-Click)**: Double-click `start_app.bat` — starts FastAPI and opens `http://127.0.0.1:8000`.
- **Manual**:
  ```bash
  uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
  ```

### 4. Run Tests
```bash
pytest -v
```

---

## Project Structure

```text
AI Resume Analyser/
├── app/
│   ├── main.py             # FastAPI routes & static serving
│   ├── parser.py           # PDF, DOCX, TXT & Image text extraction
│   ├── nlp_matcher.py      # TF-IDF & skill taxonomy matching
│   ├── semantic_engine.py  # Gemini embeddings & local LSA
│   ├── llm_service.py      # Gemini LLM gap analysis & recommendations
│   ├── scoring.py          # Weighted compatibility score & verdict
│   ├── pdf_report.py       # ReportLab PDF generator
│   └── database.py         # SQLite user auth & analysis history
├── static/                 # Frontend (HTML, CSS, JS)
├── tests/                  # Pytest suite
├── start_app.bat           # Windows one-click launcher
├── requirements.txt
└── .env.example
```
