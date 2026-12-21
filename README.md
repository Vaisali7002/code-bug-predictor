# CodeSentinel — Code Bug-Risk Predictor

A hybrid static-analysis and machine learning tool that analyzes Python source files, flags high-risk functions and security smells, predicts bug probability with a Random Forest classifier, and generates side-by-side refactor diffs.

## Features
- **AST Static Analysis:** Extracts lines of code, parameter count, cyclomatic complexity (`radon`), and max nesting depth per function.
- **Bug & Security Smell Detectors:** Flags bare `except:` blocks, mutable default arguments (`[]`, `{}`), unclosed `open()` calls, and potential hardcoded secrets/API keys.
- **Hybrid Scoring Engine:** Combines a `scikit-learn` Random Forest bug-probability model with deterministic rule-based scoring (live weight slider in the sidebar).
- **Refactor Diffs:** Generates automated fixes (e.g., narrowing bare `except:`) and structural checklists with side-by-side code and unified diff views.
- **Model Evaluation Dashboard:** Displays accuracy, precision, recall, F1-score, confusion matrix, and feature importances directly inside the app.
- **Exportable Reports:** Download function-level risk reports as CSV or JSON.

## Project Structure
```text
code-bug-predictor/
├── app.py                   # Streamlit dashboard (Analyzer + Evaluation tabs)
├── .streamlit/config.toml   # Dark theme configuration
├── src/
│   ├── analyzer.py          # AST & radon metric + smell extractor
│   ├── scorer.py            # Rule-based + ML blended risk scorer
│   ├── refactor.py          # Automated refactor & unified diff generator
│   └── train_model.py       # Dataset generator, Random Forest trainer & metrics exporter
├── models/
│   ├── bug_model.joblib     # Trained Random Forest model
│   └── metrics.json         # Evaluation metrics for the UI
├── samples/
│   ├── messy_sample.py
│   └── security_and_bugs.py
└── requirements.txt
