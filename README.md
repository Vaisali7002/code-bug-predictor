# CodeSentinel — Code Bug-Risk Predictor

A full-stack hybrid static-analysis and machine learning tool that inspects Python source files, flags high-risk functions and security smells, predicts bug probability with a Random Forest classifier, shows side-by-side refactor diffs, and exports PDF/CSV/JSON audit reports.

## Features
## Screenshots

### Landing Page
![CodeSentinel Landing Page](screenshots/buggy1.PNG)

### Code Analyzer Dashboard
![CodeSentinel Code Analyzer Dashboard](screenshots/buggy2.PNG)

### Model Evaluation
![CodeSentinel Model Evaluation](screenshots/buggy3.PNG)

- **Landing Page & Workspace UI:** Custom dark-mode HTML/CSS/JS frontend with a dot-grid backdrop, landing page, drag-and-drop file upload, live code editor, and risk-level filters.
- **AST Static Analysis:** Extracts lines of code, parameter count, cyclomatic complexity (`radon`), and maximum nesting depth per function.
- **Bug & Security Smell Detectors:** Flags bare `except:` blocks, mutable default arguments (`[]`, `{}`), unclosed `open()` calls, and potential hardcoded secrets/API keys.
- **Hybrid Scoring Engine:** Blends a `scikit-learn` Random Forest bug-probability model with deterministic rule-based scoring via a live ML/Rules weight slider.
- **Refactor Diffs:** Generates automated fixes (e.g., narrowing bare `except:`) and structural checklists with side-by-side Original vs. Suggested Refactor views.
- **Model Evaluation Tab:** Displays accuracy, precision, recall, F1-score, confusion matrix, and feature importances directly in the dashboard using Chart.js.
- **Exportable Reports:** Download function-level audit reports as **PDF** (`jsPDF`), **CSV**, or **JSON**.

## Project Structure
```text
code-bug-predictor/
├── server.py                # FastAPI backend & REST endpoints
├── static/
│   ├── index.html           # Landing page + Analyzer & Evaluation views
│   ├── style.css            # Dark glassmorphic UI styling
│   └── app.js               # Charts, live slider, filtering & PDF/CSV/JSON exports
├── src/
│   ├── analyzer.py          # AST & radon metric + security smell extractor
│   ├── scorer.py            # Rule-based + ML blended risk scorer
│   ├── refactor.py          # Automated refactor & unified diff generator
│   └── train_model.py       # Dataset generator, Random Forest trainer & metrics exporter
├── models/
│   ├── bug_model.joblib     # Trained Random Forest model
│   └── metrics.json         # Held-out test evaluation metrics
├── data/
│   └── dataset.csv          # Training dataset
├── samples/
│   ├── messy_sample.py
│   └── security_and_bugs.py
├── .gitignore
└── requirements.txt
```

## Run Locally
```bash
git clone [https://github.com/Vaisali7002/code-bug-predictor.git](https://github.com/Vaisali7002/code-bug-predictor.git)
cd code-bug-predictor

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

python -m pip install -r requirements.txt
python src/train_model.py
python -m uvicorn server:app --reload
```

Open **`http://127.0.0.1:8000`** in your browser.

## API Endpoints
- `GET /` — Serves the CodeSentinel web interface
- `GET /api/health` — Checks model and metrics availability
- `GET /api/metrics` — Returns Random Forest evaluation metrics (`models/metrics.json`)
- `GET /api/sample/{sample_name}` — Loads built-in demo Python files
- `POST /api/analyze` — Analyzes submitted Python source code and returns scored functions + refactor diffs

## Note on Training Data
The starter model in `src/train_model.py` trains on a synthetic labeled dataset (`data/dataset.csv`) matching the extracted AST feature schema so the full ML pipeline works out of the box. It can be swapped with real mined GitHub bug-fix commits using the same feature columns.
