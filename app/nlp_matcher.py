import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILL_TAXONOMY = [
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "sql", "r", "scala", "php", "ruby", "swift", "kotlin",
    # Web & Backend
    "fastapi", "django", "flask", "node.js", "express", "react", "next.js",
    "angular", "vue", "html", "css", "rest api", "graphql", "microservices",
    # Data, ML & AI
    "machine learning", "deep learning", "nlp", "natural language processing",
    "scikit-learn", "pandas", "numpy", "tensorflow", "pytorch", "keras",
    "llm", "gemini", "openai", "langchain", "rag", "computer vision",
    "data analysis", "statistics", "feature engineering",
    # Databases
    "postgresql", "mysql", "mongodb", "redis", "sqlite", "elasticsearch",
    "snowflake", "bigquery",
    # Cloud & DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "ci/cd",
    "github actions", "terraform", "linux", "git",
    # Tools & Soft Skills
    "agile", "scrum", "jira", "unit testing", "pytest", "reportlab",
    "problem solving", "communication", "leadership", "teamwork",
]


def extract_skills(text: str) -> list[str]:
    """Extract known skills from text using boundary-aware regex matching."""
    lowered = text.lower()
    found: list[str] = []
    for skill in SKILL_TAXONOMY:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lowered):
            found.append(skill)
    return sorted(set(found))


def compute_tfidf_score(resume_text: str, jd_text: str) -> float:
    """Compute TF-IDF cosine similarity between resume and job description (0-100)."""
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([resume_text, jd_text])
    sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    return round(sim * 100, 1)


def analyze_keywords(resume_text: str, jd_text: str) -> dict:
    """Perform Phase 3 NLP keyword matching and TF-IDF scoring."""
    resume_skills = set(extract_skills(resume_text))
    jd_skills = set(extract_skills(jd_text))

    matched_skills = sorted(resume_skills & jd_skills)
    missing_skills = sorted(jd_skills - resume_skills)
    extra_skills = sorted(resume_skills - jd_skills)

    tfidf_score = compute_tfidf_score(resume_text, jd_text)
    skill_coverage = (
        round((len(matched_skills) / len(jd_skills)) * 100, 1)
        if jd_skills
        else tfidf_score
    )

    return {
        "keyword_score": round(0.4 * tfidf_score + 0.6 * skill_coverage, 1),
        "tfidf_similarity": tfidf_score,
        "skill_coverage": skill_coverage,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "extra_resume_skills": extra_skills[:12],
    }
