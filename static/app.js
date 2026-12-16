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
const loginPage = document.getElementById("login-page");
const analyserApp = document.getElementById("analyser-app");
const authErrorEl = document.getElementById("auth-error");
const authEmailInput = document.getElementById("auth-email");
const authPasswordInput = document.getElementById("auth-password");
const userEmailEl = document.getElementById("user-email");
const historyCard = document.getElementById("history-card");
const historyList = document.getElementById("history-list");

function showAuthError(message) {
  authErrorEl.textContent = message;
  authErrorEl.classList.remove("hidden");
}

function clearAuthError() {
  authErrorEl.textContent = "";
  authErrorEl.classList.add("hidden");
}

async function checkAuth() {
  try {
    const res = await fetch("/api/auth/me");
    const data = await res.json();
    if (data.user) {
      loginPage.classList.add("hidden");
      analyserApp.classList.remove("hidden");
      if (userEmailEl) userEmailEl.textContent = data.user.email;
      clearAuthError();
      loadHistory();
    } else {
      loginPage.classList.remove("hidden");
      analyserApp.classList.add("hidden");
      resultCard.classList.add("hidden");
      errorCard.classList.add("hidden");
      historyCard.classList.add("hidden");
    }
  } catch {
    // Ignore auth check errors on initial load
  }
}

async function handleAuth(endpoint) {
  clearAuthError();
  const email = authEmailInput.value.trim();
  const password = authPasswordInput.value;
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
    showAuthError(err.message);
  }
}

document.getElementById("login-btn").addEventListener("click", () => handleAuth("/api/auth/login"));
document.getElementById("register-btn").addEventListener("click", () => handleAuth("/api/auth/register"));
const togglePasswordBtn = document.getElementById("toggle-password");
if (togglePasswordBtn) {
  togglePasswordBtn.addEventListener("click", () => {
    const isHidden = authPasswordInput.type === "password";
    authPasswordInput.type = isHidden ? "text" : "password";
    togglePasswordBtn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
    togglePasswordBtn.setAttribute("title", isHidden ? "Hide password" : "Show password");
  });
}
[authEmailInput, authPasswordInput].forEach((input) => {
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleAuth("/api/auth/login");
    }
  });
});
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

// --- Light Blue & Green Tail Sparkle Cursor ---
(function initSparkleCursor() {
  const canvas = document.getElementById("cursor-canvas");
  if (!canvas || !window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    return;
  }

  const ctx = canvas.getContext("2d");
  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  window.addEventListener("resize", () => {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  });

  const trail = [];
  const sparkles = [];
  const maxTrail = 22;
  const colors = ["#0284c7", "#0369a1", "#059669", "#047857"];

  let mouseX = -100;
  let mouseY = -100;
  let isInside = false;

  window.addEventListener("mousemove", (e) => {
    const prevX = mouseX;
    const prevY = mouseY;
    mouseX = e.clientX;
    mouseY = e.clientY;
    isInside = true;

    trail.push({ x: mouseX, y: mouseY, life: 1 });
    if (trail.length > maxTrail) trail.shift();

    const dist = Math.hypot(mouseX - prevX, mouseY - prevY);
    const spawnCount = Math.min(4, Math.max(1, Math.floor(dist / 8)));
    for (let i = 0; i < spawnCount; i++) {
      sparkles.push({
        x: mouseX + (Math.random() - 0.5) * 8,
        y: mouseY + (Math.random() - 0.5) * 8,
        vx: (Math.random() - 0.5) * 1.4,
        vy: (Math.random() - 0.5) * 1.4,
        size: Math.random() * 2.2 + 0.8,
        life: 1,
        decay: Math.random() * 0.03 + 0.025,
        color: colors[Math.floor(Math.random() * colors.length)],
      });
    }
  });

  document.addEventListener("mouseleave", () => {
    isInside = false;
  });

  function render() {
    ctx.clearRect(0, 0, width, height);

    // Draw tapering glowing tail
    if (trail.length > 1) {
      for (let i = 1; i < trail.length; i++) {
        const p0 = trail[i - 1];
        const p1 = trail[i];
        const progress = i / trail.length;

        const grad = ctx.createLinearGradient(p0.x, p0.y, p1.x, p1.y);
        grad.addColorStop(0, `rgba(4, 120, 87, ${progress * 0.62})`);
        grad.addColorStop(1, `rgba(3, 105, 161, ${progress * 0.78})`);

        ctx.beginPath();
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
        ctx.strokeStyle = grad;
        ctx.lineWidth = progress * 8.5;
        ctx.lineCap = "round";
        ctx.shadowColor = "#0369a1";
        ctx.shadowBlur = 10;
        ctx.stroke();
      }
    }

    // Age trail points
    for (let i = trail.length - 1; i >= 0; i--) {
      trail[i].life -= 0.06;
      if (trail[i].life <= 0) trail.splice(i, 1);
    }

    // Draw & update sparkles
    for (let i = sparkles.length - 1; i >= 0; i--) {
      const s = sparkles[i];
      s.x += s.vx;
      s.y += s.vy;
      s.life -= s.decay;
      if (s.life <= 0) {
        sparkles.splice(i, 1);
        continue;
      }
      ctx.save();
      ctx.globalAlpha = s.life;
      ctx.fillStyle = s.color;
      ctx.shadowColor = s.color;
      ctx.shadowBlur = 8;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Draw bright glowing triangle cursor head
    if (isInside) {
      ctx.save();
      ctx.translate(mouseX, mouseY);
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(18, 9);
      ctx.lineTo(8, 11);
      ctx.lineTo(5, 20);
      ctx.closePath();
      ctx.fillStyle = "#7dd3fc";
      ctx.strokeStyle = "#0369a1";
      ctx.lineWidth = 1.4;
      ctx.shadowColor = "#047857";
      ctx.shadowBlur = 12;
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    requestAnimationFrame(render);
  }

  requestAnimationFrame(render);
})();
