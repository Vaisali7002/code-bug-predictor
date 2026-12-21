let rawFunctions = [];
let activeFilename = "snippet.py";
let activeFilter = "All";
let riskChartInstance = null;
let fiChartInstance = null;

const $ = (id) => document.getElementById(id);

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// ── View Switching (Landing <-> Workspace) ──
function openWorkspace(tab = "analyzer") {
  $("landingView").classList.add("hidden");
  $("workspaceView").classList.remove("hidden");
  switchTab(tab);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function openLanding() {
  $("workspaceView").classList.add("hidden");
  $("landingView").classList.remove("hidden");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
  if (tabName === "evaluation") loadEvaluation();
}

$("enterAppBtn").addEventListener("click", () => openWorkspace("analyzer"));
$("enterEvalBtn").addEventListener("click", () => openWorkspace("evaluation"));
$("backHomeBtn").addEventListener("click", openLanding);

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

// Check model health for both pills
async function checkHealth() {
  const pills = [$("modelStatus"), $("landingModelStatus")];
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    pills.forEach((pill) => {
      if (data.model_ready) {
        pill.classList.add("ready");
        pill.innerHTML = `<span class="dot"></span><span>RandomForest Active</span>`;
      } else {
        pill.innerHTML = `<span class="dot"></span><span>Rule-Only Mode</span>`;
      }
    });
  } catch {
    pills.forEach((pill) => {
      pill.innerHTML = `<span class="dot"></span><span>API Offline</span>`;
    });
  }
}

// Drag & Drop Upload
const dropzone = $("dropzone");
const fileInput = $("fileInput");

$("browseBtn").addEventListener("click", (e) => {
  e.stopPropagation();
  fileInput.click();
});
dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
});
fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) handleFile(fileInput.files[0]);
});

async function handleFile(file) {
  const text = await file.text();
  activeFilename = file.name;
  $("activeFilename").textContent = activeFilename;
  $("codeInput").value = text;
  runAnalyze();
}

// Demo sample buttons
document.querySelectorAll("[data-sample]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const res = await fetch(`/api/sample/${btn.dataset.sample}`);
    if (!res.ok) return showError("Could not load sample file.");
    const data = await res.json();
    activeFilename = data.filename;
    $("activeFilename").textContent = activeFilename;
    $("codeInput").value = data.source;
    runAnalyze();
  });
});

// Live ML weight slider
$("mlWeightSlider").addEventListener("input", () => {
  const w = Number($("mlWeightSlider").value);
  $("weightLabel").textContent = `${w}% ML / ${100 - w}% Rules`;
  if (rawFunctions.length) renderResults();
});

// Filter buttons
document.querySelectorAll(".filter-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    activeFilter = btn.dataset.filter;
    if (rawFunctions.length) renderFindings(computeScored());
  });
});

$("analyzeBtn").addEventListener("click", runAnalyze);

function showError(msg) {
  const el = $("errorBanner");
  el.textContent = msg;
  el.classList.remove("hidden");
}
function clearError() {
  $("errorBanner").classList.add("hidden");
}

async function runAnalyze() {
  clearError();
  const source = $("codeInput").value;
  if (!source.trim()) return showError("Paste Python code or upload a .py file first.");

  const btn = $("analyzeBtn");
  btn.textContent = "Analyzing...";
  btn.disabled = true;

  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source,
        filename: activeFilename,
        ml_weight: Number($("mlWeightSlider").value),
      }),
    });
    const data = await res.json();
    if (!res.ok) return showError(data.detail || "Analysis failed.");
    if (!data.functions.length) return showError("No Python functions found in this snippet.");

    rawFunctions = data.functions;
    $("resultsSection").classList.remove("hidden");
    renderResults();
  } catch {
    showError("Cannot reach FastAPI backend. Is uvicorn running?");
  } finally {
    btn.textContent = "Analyze Code";
    btn.disabled = false;
  }
}

function computeScored() {
  const wMl = Number($("mlWeightSlider").value) / 100;
  return rawFunctions
    .map((fn) => {
      const score =
        fn.ml_probability !== null && fn.ml_probability !== undefined
          ? Math.round((wMl * fn.ml_probability + (1 - wMl) * fn.rule_score) * 10) / 10
          : fn.rule_score;
      const level = score >= 60 ? "High" : score >= 30 ? "Medium" : "Low";
      const smells =
        (fn.bare_excepts || 0) +
        (fn.mutable_defaults || 0) +
        (fn.unclosed_opens || 0) +
        (fn.hardcoded_secrets || 0);
      return { ...fn, risk_score: score, risk_level: level, smells };
    })
    .sort((a, b) => b.risk_score - a.risk_score);
}

function renderResults() {
  const items = computeScored();
  const high = items.filter((x) => x.risk_level === "High").length;
  const med = items.filter((x) => x.risk_level === "Medium").length;
  const low = items.filter((x) => x.risk_level === "Low").length;
  const avg = items.reduce((s, x) => s + x.risk_score, 0) / items.length;

  $("kpiTotal").textContent = items.length;
  $("kpiHigh").textContent = high;
  $("kpiMed").textContent = med;
  $("kpiLow").textContent = low;
  const avgEl = $("kpiAvg");
  avgEl.textContent = avg.toFixed(1);
  avgEl.className = "kpi-value " + (avg >= 60 ? "red" : avg >= 30 ? "amber" : "green");

  $("riskTableBody").innerHTML = items
    .map(
      (f) => `
      <tr>
        <td class="mono">${esc(f.function)}</td>
        <td>${f.line}</td>
        <td><strong>${f.risk_score}</strong></td>
        <td><span class="badge badge-${f.risk_level.toLowerCase()}">${f.risk_level}</span></td>
        <td>${f.ml_probability ?? "—"}</td>
        <td>${f.rule_score}</td>
        <td>${f.complexity}</td>
        <td>${f.max_nesting}</td>
        <td>${f.smells}</td>
      </tr>`
    )
    .join("");

  if (riskChartInstance) riskChartInstance.destroy();
  const ctx = $("riskChart").getContext("2d");
  riskChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: items.map((f) => f.function),
      datasets: [
        {
          label: "Risk Score",
          data: items.map((f) => f.risk_score),
          backgroundColor: items.map((f) =>
            f.risk_score >= 60 ? "#f87171" : f.risk_score >= 30 ? "#fbbf24" : "#34d399"
          ),
          borderRadius: 6,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { min: 0, max: 100, ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.12)" } },
        y: { ticks: { color: "#e2e8f0" }, grid: { display: false } },
      },
      plugins: { legend: { display: false } },
    },
  });

  renderFindings(items);
}

function renderFindings(items) {
  const filtered = activeFilter === "All" ? items : items.filter((x) => x.risk_level === activeFilter);
  const container = $("findingsList");

  if (!filtered.length) {
    container.innerHTML = `<div class="glass panel-card muted">No functions match the "${activeFilter}" filter.</div>`;
    return;
  }

  container.innerHTML = filtered
    .map((f, idx) => {
      const scoreColor = f.risk_score >= 60 ? "red" : f.risk_score >= 30 ? "amber" : "green";
      const warningsHtml = f.warnings?.length
        ? `<div class="warn-list">${f.warnings.map((w) => `<div class="warn-item">${esc(w)}</div>`).join("")}</div>`
        : `<div class="ok-item">No major static-analysis or security warnings detected.</div>`;

      const changesHtml = f.changes?.length
        ? `<strong style="font-size:0.82rem;">Refactor Checklist</strong><ul class="change-list">${f.changes
            .map((c) => `<li>${esc(c)}</li>`)
            .join("")}</ul>`
        : "";

      const codePairHtml = `
        <div class="code-pair">
          <div class="code-box"><header>Original Code</header><pre>${esc(f.source)}</pre></div>
          <div class="code-box"><header>Suggested Refactor</header><pre>${esc(f.refactored)}</pre></div>
        </div>
      `;

      const openCls = idx === 0 && f.risk_level === "High" ? "open" : "";
      return `
        <div class="glass finding-card ${openCls}">
          <button class="finding-header" type="button">
            <div class="finding-title">
              <code>${esc(f.function)}()</code>
              <span class="badge badge-${f.risk_level.toLowerCase()}">${f.risk_level}</span>
            </div>
            <div class="finding-meta">
              <span>Line ${f.line}</span>
              <span>CC: ${f.complexity}</span>
              <span>Nest: ${f.max_nesting}</span>
              <span class="finding-score ${scoreColor}">${f.risk_score}/100</span>
            </div>
          </button>
          <div class="finding-body">
            ${warningsHtml}
            ${changesHtml}
            ${codePairHtml}
          </div>
        </div>
      `;
    })
    .join("");

  container.querySelectorAll(".finding-header").forEach((hdr) => {
    hdr.addEventListener("click", () => hdr.parentElement.classList.toggle("open"));
  });
}

// ── PDF Report Export ───────────────────────
$("exportPdfBtn").addEventListener("click", () => {
  const items = computeScored();
  if (!items.length) return;

  const { jsPDF } = window.jspdf;
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
  const wMl = Number($("mlWeightSlider").value);
  const high = items.filter((x) => x.risk_level === "High").length;
  const med = items.filter((x) => x.risk_level === "Medium").length;
  const low = items.filter((x) => x.risk_level === "Low").length;
  const avg = (items.reduce((s, x) => s + x.risk_score, 0) / items.length).toFixed(1);

  // Header Banner
  doc.setFillColor(15, 23, 42);
  doc.rect(0, 0, 210, 34, "F");
  doc.setTextColor(56, 189, 248);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text("CodeSentinel — Bug-Risk Audit Report", 14, 16);
  doc.setTextColor(203, 213, 225);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9.5);
  doc.text(`File: ${activeFilename}   |   Weight: ${wMl}% ML / ${100 - wMl}% Rules   |   Generated: ${new Date().toLocaleString()}`, 14, 25);

  // KPI Summary Boxes
  const kpis = [
    ["Functions", String(items.length)],
    ["High Risk", String(high)],
    ["Med / Low", `${med} / ${low}`],
    ["Avg Risk", `${avg} / 100`],
  ];
  kpis.forEach(([label, val], i) => {
    const x = 14 + i * 47;
    doc.setFillColor(241, 245, 249);
    doc.roundedRect(x, 42, 43, 18, 2, 2, "F");
    doc.setTextColor(100, 116, 139);
    doc.setFontSize(8);
    doc.text(label.toUpperCase(), x + 4, 48.5);
    doc.setTextColor(15, 23, 42);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(13);
    doc.text(val, x + 4, 56);
  });

  // Risk Ranking Table
  doc.autoTable({
    startY: 68,
    head: [["Function", "Line", "Risk", "Level", "ML %", "Rules", "CC", "Nest", "Smells"]],
    body: items.map((f) => [
      f.function, f.line, f.risk_score, f.risk_level,
      f.ml_probability ?? "—", f.rule_score, f.complexity, f.max_nesting, f.smells,
    ]),
    headStyles: { fillColor: [15, 23, 42], textColor: [248, 250, 252], fontSize: 8.5 },
    bodyStyles: { fontSize: 8.5, textColor: [30, 41, 59] },
    alternateRowStyles: { fillColor: [248, 250, 252] },
    margin: { left: 14, right: 14 },
  });

  // Detailed Warnings & Refactor Notes
  let y = doc.lastAutoTable.finalY + 12;
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.setTextColor(15, 23, 42);
  doc.text("Detailed Findings & Refactor Recommendations", 14, y);
  y += 7;

  items.forEach((f) => {
    if (y > 265) { doc.addPage(); y = 18; }
    doc.setFont("helvetica", "bold");
    doc.setFontSize(10);
    doc.setTextColor(15, 23, 42);
    doc.text(`${f.function}()  [Line ${f.line}] — ${f.risk_score}/100 (${f.risk_level})`, 14, y);
    y += 5;

    doc.setFont("helvetica", "normal");
    doc.setFontSize(8.5);
    const notes = [
      ...(f.warnings || []).map((w) => `• Warning: ${w}`),
      ...(f.changes || []).map((c) => `• Refactor: ${c}`),
    ];
    if (!notes.length) notes.push("• No major warnings or refactor issues detected.");

    notes.forEach((line) => {
      const wrapped = doc.splitTextToSize(line, 178);
      if (y + wrapped.length * 4.2 > 282) { doc.addPage(); y = 18; }
      doc.setTextColor(71, 85, 105);
      doc.text(wrapped, 17, y);
      y += wrapped.length * 4.2;
    });
    y += 4;
  });

  const safeName = activeFilename.replace(/\.[^.]+$/, "");
  doc.save(`${safeName}_risk_report.pdf`);
});

// CSV & JSON Exports
$("exportCsvBtn").addEventListener("click", () => {
  const items = computeScored();
  const cols = ["function", "line", "risk_score", "risk_level", "ml_probability", "rule_score", "complexity", "max_nesting", "smells"];
  const csv = [cols.join(","), ...items.map((r) => cols.map((c) => JSON.stringify(r[c] ?? "")).join(","))].join("\n");
  download(`${activeFilename}_risk_report.csv`, csv, "text/csv");
});

$("exportJsonBtn").addEventListener("click", () => {
  const items = computeScored().map(({ source, refactored, diff, ...rest }) => rest);
  download(`${activeFilename}_risk_report.json`, JSON.stringify(items, null, 2), "application/json");
});

function download(name, content, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type }));
  a.download = name;
  a.click();
}

// Model Evaluation Tab
async function loadEvaluation() {
  const res = await fetch("/api/metrics");
  if (!res.ok) return;
  const m = await res.json();

  $("evalAcc").textContent = `${(m.accuracy * 100).toFixed(1)}%`;
  $("evalPrec").textContent = `${(m.precision * 100).toFixed(1)}%`;
  $("evalRec").textContent = `${(m.recall * 100).toFixed(1)}%`;
  $("evalF1").textContent = `${(m.f1 * 100).toFixed(1)}%`;
  $("evalCaption").textContent = `Evaluated on ${m.test_samples} held-out test samples out of ${m.total_samples} total rows in data/dataset.csv.`;

  const [[tn, fp], [fn, tp]] = m.confusion_matrix;
  $("cmContainer").innerHTML = `
    <div></div><div class="cm-label">Pred Clean</div><div class="cm-label">Pred Buggy</div>
    <div class="cm-label">Actual Clean</div>
    <div class="cm-cell cm-good"><strong>${tn}</strong><span>True Negative</span></div>
    <div class="cm-cell cm-bad"><strong>${fp}</strong><span>False Positive</span></div>
    <div class="cm-label">Actual Buggy</div>
    <div class="cm-cell cm-bad"><strong>${fn}</strong><span>False Negative</span></div>
    <div class="cm-cell cm-good"><strong>${tp}</strong><span>True Positive</span></div>
  `;

  const entries = Object.entries(m.feature_importances).sort((a, b) => b[1] - a[1]);
  if (fiChartInstance) fiChartInstance.destroy();
  const ctx = $("fiChart").getContext("2d");
  fiChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: entries.map(([k]) => k),
      datasets: [{ data: entries.map(([, v]) => v), backgroundColor: "#38bdf8", borderRadius: 6 }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.12)" } },
        y: { ticks: { color: "#e2e8f0" }, grid: { display: false } },
      },
      plugins: { legend: { display: false } },
    },
  });
}

checkHealth();
