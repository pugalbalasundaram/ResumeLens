# 🔎 ResumeLens

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-none%20(stdlib%20only)-brightgreen)
![Tests](https://img.shields.io/badge/tests-9%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)

**ATS-style resume analyzer** — paste a resume and a job description, get a
match score, matched/missing skills by category, and concrete fixes.
Zero dependencies: pure Python standard library.

## 🎯 Problem

Applicants get filtered by Applicant Tracking Systems before a human ever
reads their resume, but they rarely know *why*. ResumeLens makes that filter
transparent: it extracts the skills a JD actually asks for (with aliases like
`sklearn` → scikit-learn, `retrieval-augmented generation` → RAG), checks
which ones your resume evidences, and tells you exactly what's missing.

## ✨ Features

- **Skill taxonomy** — 50+ canonical skills across Languages, AI/ML, Web &
  APIs, Data & Cloud, and Practices, each with aliases and boundary-safe
  matching (`git` won't match inside `digital`)
- **Weighted score** — 70% skill coverage + 20% JD keyword overlap + 10%
  resume quality, with a grade (Excellent / Good / Fair / Needs work)
- **Per-category coverage** — see exactly which area (e.g. Data & Cloud) is weak
- **Resume-quality checks** — sections present, quantified metrics
  (`40%`, `10k users`), action verbs, length
- **Actionable suggestions** — missing skills, missing sections, weak bullets
- **Three interfaces** — web UI, CLI (text or JSON), and an importable module

## 🛠️ Tech Stack

| Layer | Tech |
|---|---|
| Engine | Python 3.9+ stdlib (`re`, `collections`, `argparse`) |
| Web UI | `http.server` + vanilla HTML/CSS/JS (`static/index.html`) |
| Tests | `unittest` (9 tests) |
| Dependencies | **None** — no `pip install` needed |

## 🏗️ Architecture

```mermaid
flowchart LR
    U[User] -->|paste resume + JD| UI[static/index.html]
    UI -->|POST /api/analyze| APP[app.py<br/>http.server]
    CLI[CLI<br/>resumelens.py main] --> ENG
    APP --> ENG[resumelens.analyze]
    ENG --> TAX[Skill taxonomy<br/>+ alias matching]
    ENG --> KW[JD keyword overlap]
    ENG --> Q[Resume quality<br/>sections · metrics · verbs]
    TAX --> SCORE[Weighted score<br/>70 / 20 / 10]
    KW --> SCORE
    Q --> SCORE
    SCORE --> OUT[Score · matched/missing<br/>skills · suggestions]
```

## 🚀 Setup & Run

Requires Python 3.9+. Nothing to install.

```bash
git clone https://github.com/pugalbalasundaram/ResumeLens.git
cd ResumeLens

# Web UI
python3 app.py                 # → http://localhost:8000  (Load sample to try instantly)

# CLI with the bundled samples
python3 resumelens.py --resume examples/sample_resume.txt --jd examples/sample_jd.txt
python3 resumelens.py --resume examples/sample_resume.txt --jd examples/sample_jd.txt --json

# Tests
python3 -m unittest discover -s tests -v
```

Sample CLI output:

```text
🔎 ResumeLens score: 76.5/100  (Good)
   Skills 84.0 · Keywords 44.0 · Quality 89.0

✅ Matched (21): Agile, CI/CD, Docker, Embeddings, FastAPI, Git, LLMs, ...
❌ Missing (4): AWS, Kubernetes, React, Statistics

💡 Suggestions:
   - Add evidence for missing JD skills (only if you have them): AWS, Kubernetes, React, Statistics.
```

API: `POST /api/analyze` with `{"resume": "...", "job_description": "..."}`
returns the full JSON report. `GET /api/health`, `GET /api/sample` also available.

## 📁 Project Structure

```text
ResumeLens/
├── resumelens.py          # core engine + CLI (taxonomy, scoring, suggestions)
├── app.py                 # stdlib web server + JSON API
├── static/index.html      # web UI
├── examples/              # sample_resume.txt, sample_jd.txt
└── tests/test_resumelens.py
```

## 🔮 Future Scope

- PDF/DOCX resume parsing and section-aware extraction
- Embedding-based semantic matching (sentence-transformers) alongside keywords
- Skill suggestions ranked by JD frequency, and role presets (AI Engineer, FDE…)
- Exportable PDF report and multi-JD comparison

## 👤 Author

**Pugal Balasundaram** — AI/ML Engineer (LLMs, RAG, NLP, Python)
GitHub: [github.com/pugalbalasundaram](https://github.com/pugalbalasundaram)

## 📄 License

MIT — see [LICENSE](LICENSE).
