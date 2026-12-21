import json
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.analyzer import analyze_code
from src.refactor import make_unified_diff, suggest_refactor
from src.scorer import score_all

app = FastAPI(title="CodeSentinel API")

os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


class AnalyzeRequest(BaseModel):
    source: str
    filename: str = "snippet.py"
    ml_weight: int = 60


@app.get("/")
def serve_home():
    return FileResponse("static/index.html")


@app.get("/api/health")
def health():
    return {
        "model_ready": os.path.exists("models/bug_model.joblib"),
        "metrics_ready": os.path.exists("models/metrics.json"),
    }


@app.get("/api/metrics")
def get_metrics():
    path = "models/metrics.json"
    if not os.path.exists(path):
        raise HTTPException(
            status_code=404,
            detail="metrics.json not found. Run python src/train_model.py",
        )
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/api/sample/{sample_name}")
def get_sample(sample_name: str):
    allowed = {"messy_sample.py", "security_and_bugs.py"}
    if sample_name not in allowed:
        raise HTTPException(status_code=404, detail="Sample not found")
    path = os.path.join("samples", sample_name)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"{path} does not exist")
    with open(path, "r", encoding="utf-8-sig") as f:
        return {"filename": sample_name, "source": f.read()}


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    cleaned_source = req.source.lstrip("\ufeff")
    if not cleaned_source.strip():
        raise HTTPException(status_code=400, detail="Code input is empty.")
    try:
        raw_metrics = analyze_code(cleaned_source)
    except SyntaxError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Syntax error on line {exc.lineno}: {exc.msg}",
        )

    if not raw_metrics:
        return {"filename": req.filename, "functions": [], "source": cleaned_source}

    scored = score_all(raw_metrics)
    enriched = []
    for item in scored:
        refactored, changes = suggest_refactor(item)
        diff_text = make_unified_diff(
            item.get("source", ""), refactored, item["function"]
        )
        enriched.append({
            **item,
            "refactored": refactored,
            "changes": changes,
            "diff": diff_text,
        })

    return {
        "filename": req.filename,
        "functions": enriched,
        "source": cleaned_source,
    }
