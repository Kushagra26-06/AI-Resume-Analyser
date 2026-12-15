const form = document.getElementById("analyze-form");
const dropZone = document.getElementById("drop-zone");
const resumeInput = document.getElementById("resume-input");
const fileNameEl = document.getElementById("file-name");
const submitBtn = document.getElementById("submit-btn");
const resultCard = document.getElementById("result-card");
const resultOutput = document.getElementById("result-output");
const errorCard = document.getElementById("error-card");
const errorOutput = document.getElementById("error-output");

dropZone.addEventListener("click", () => resumeInput.click());

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  if (e.dataTransfer.files.length > 0) {
    resumeInput.files = e.dataTransfer.files;
    updateFileName();
  }
});

resumeInput.addEventListener("change", updateFileName);

function updateFileName() {
  if (resumeInput.files.length > 0) {
    fileNameEl.textContent = `Selected: ${resumeInput.files[0].name}`;
  } else {
    fileNameEl.textContent = "";
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  resultCard.classList.add("hidden");
  errorCard.classList.add("hidden");

  if (!resumeInput.files.length) {
    showError("Please select a resume file.");
    return;
  }

  const formData = new FormData(form);
  submitBtn.disabled = true;
  submitBtn.textContent = "Uploading...";

  try {
    const res = await fetch("/api/upload", {
      method: "POST",
      body: formData,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Upload failed.");
    }
    renderResults(data);
    resultCard.classList.remove("hidden");
  } catch (err) {
    showError(err.message);
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Upload & Analyse";
  }
});

function showError(msg) {
  errorOutput.textContent = msg;
  errorCard.classList.remove("hidden");
}

let latestAnalysis = null;
const downloadPdfBtn = document.getElementById("download-pdf-btn");

downloadPdfBtn.addEventListener("click", async () => {
  if (!latestAnalysis) return;
  downloadPdfBtn.disabled = true;
  downloadPdfBtn.textContent = "Generating PDF...";
  try {
    const res = await fetch("/api/report/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(latestAnalysis),
    });
    if (!res.ok) throw new Error("Failed to generate PDF report.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "resume_compatibility_report.pdf";
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    showError(err.message);
  } finally {
    downloadPdfBtn.disabled = false;
    downloadPdfBtn.textContent = "Download PDF Report";
  }
});

function renderResults(data) {
  latestAnalysis = data;
  const metaEl = document.getElementById("result-meta");
  metaEl.textContent = `${data.filename} • ${data.resume_word_count} words extracted`;

  const scoring = data.scoring || {};
  document.getElementById("overall-score").textContent = `${scoring.overall_score ?? 0}%`;
  document.getElementById("overall-verdict").textContent = scoring.verdict || "--";

  const nlp = data.nlp || {};
  const semantic = data.semantic || {};
  const llm = data.llm || {};

  document.getElementById("phase-pill").textContent = llm.llm_used
    ? `AI: ${llm.model}`
    : `Engine: ${semantic.engine || "local"}`;
  document.getElementById("ai-summary").textContent = llm.summary || "";

  document.getElementById("keyword-score").textContent = `${nlp.keyword_score ?? 0}%`;
  document.getElementById("semantic-score").textContent = `${semantic.semantic_score ?? 0}%`;
  document.getElementById("skill-coverage").textContent = `${nlp.skill_coverage ?? 0}%`;

  renderSkillBadges("matched-skills", nlp.matched_skills || [], "matched", "No matched skills found");
  renderSkillBadges("missing-skills", nlp.missing_skills || [], "missing", "No missing skills detected");

  renderList("experience-gaps", llm.experience_gaps || [], "No major experience gaps detected.");
  renderList("recommendations-list", llm.recommendations || [], "No recommendations available.");

  resultOutput.textContent = data.extracted_preview || "";
}

function renderList(containerId, items, emptyText) {
  const ul = document.getElementById(containerId);
  ul.innerHTML = "";
  if (!items.length) {
    const li = document.createElement("li");
    li.textContent = emptyText;
    ul.appendChild(li);
    return;
  }
  items.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    ul.appendChild(li);
  });
}

function renderSkillBadges(containerId, skills, type, emptyText) {
  const container = document.getElementById(containerId);
  container.innerHTML = "";
  if (!skills.length) {
    const span = document.createElement("span");
    span.className = "skill-badge empty";
    span.textContent = emptyText;
    container.appendChild(span);
    return;
  }
  skills.forEach((skill) => {
    const span = document.createElement("span");
    span.className = `skill-badge ${type}`;
    span.textContent = skill;
    container.appendChild(span);
  });
}

// --- Phase 8: Auth & History ---
const authGuest = document.getElementById("auth-guest");
const authUser = document.getElementById("auth-user");
const userEmailEl = document.getElementById("user-email");
const historyCard = document.getElementById("history-card");
const historyList = document.getElementById("history-list");

async function checkAuth() {
  try {
    const res = await fetch("/api/auth/me");
    const data = await res.json();
    if (data.user) {
      authGuest.classList.add("hidden");
      authUser.classList.remove("hidden");
      userEmailEl.textContent = data.user.email;
      loadHistory();
    } else {
      authGuest.classList.remove("hidden");
      authUser.classList.add("hidden");
      historyCard.classList.add("hidden");
    }
  } catch {
    // Ignore auth check errors on initial load
  }
}

async function handleAuth(endpoint) {
  errorCard.classList.add("hidden");
  const email = document.getElementById("auth-email").value.trim();
  const password = document.getElementById("auth-password").value;
  try {
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Authentication failed.");
    await checkAuth();
  } catch (err) {
    showError(err.message);
  }
}

document.getElementById("login-btn").addEventListener("click", () => handleAuth("/api/auth/login"));
document.getElementById("register-btn").addEventListener("click", () => handleAuth("/api/auth/register"));
document.getElementById("logout-btn").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  await checkAuth();
});

async function loadHistory() {
  try {
    const res = await fetch("/api/history");
    if (!res.ok) return;
    const data = await res.json();
    historyList.innerHTML = "";
    if (!data.items || !data.items.length) {
      historyCard.classList.add("hidden");
      return;
    }
    historyCard.classList.remove("hidden");
    data.items.forEach((item) => {
      const div = document.createElement("div");
      div.className = "history-item";
      div.innerHTML = `
        <div>
          <strong>${item.filename}</strong>
          <div class="meta-text">${item.created_at}</div>
        </div>
        <span class="verdict-pill">${item.overall_score}% • ${item.verdict}</span>
      `;
      div.addEventListener("click", () => {
        renderResults(item.analysis);
        resultCard.classList.remove("hidden");
        window.scrollTo({ top: resultCard.offsetTop - 20, behavior: "smooth" });
      });
      historyList.appendChild(div);
    });
  } catch {
    // Ignore history load errors
  }
}

checkAuth();
