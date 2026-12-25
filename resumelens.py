"""ResumeLens — ATS-style resume vs. job-description analyzer (stdlib only).

Core engine: skill taxonomy + alias matching, keyword overlap,
resume-quality checks (sections, metrics, action verbs) and suggestions.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------- taxonomy
# canonical skill -> aliases (lowercase). Categories group related skills.
SKILL_TAXONOMY: dict[str, dict[str, list[str]]] = {
    "Languages": {
        "Python": ["python"], "JavaScript": ["javascript", "js"],
        "TypeScript": ["typescript", "ts"], "Java": ["java"],
        "C++": ["c++", "cpp"], "C": ["c programming"], "SQL": ["sql"],
        "Go": ["golang", "go language"], "Rust": ["rust"], "R": ["r programming"],
    },
    "AI / ML": {
        "Machine Learning": ["machine learning", "ml models", "ml"],
        "Deep Learning": ["deep learning", "neural networks", "neural network"],
        "NLP": ["nlp", "natural language processing"],
        "LLMs": ["llm", "llms", "large language models", "large language model"],
        "RAG": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
        "Prompt Engineering": ["prompt engineering"],
        "Transformers": ["transformers", "transformer", "bert", "gpt"],
        "Computer Vision": ["computer vision", "opencv", "image classification"],
        "scikit-learn": ["scikit-learn", "sklearn"],
        "TensorFlow": ["tensorflow"], "PyTorch": ["pytorch"],
        "Hugging Face": ["hugging face", "huggingface"],
        "LangChain": ["langchain"], "Embeddings": ["embeddings", "embedding"],
        "Vector Databases": ["vector database", "vector databases", "faiss", "pinecone", "chromadb", "chroma"],
        "Fine-tuning": ["fine-tuning", "fine tuning", "finetuning", "lora", "qlora"],
        "Generative AI": ["generative ai", "genai", "gen ai"],
        "Data Analysis": ["data analysis", "pandas", "numpy"],
        "Statistics": ["statistics", "statistical analysis", "a/b testing"],
    },
    "Web & APIs": {
        "FastAPI": ["fastapi"], "Flask": ["flask"], "Django": ["django"],
        "React": ["react", "reactjs"], "Node.js": ["node.js", "nodejs"],
        "REST APIs": ["rest api", "rest apis", "restful"],
        "HTML/CSS": ["html", "css"], "Streamlit": ["streamlit"],
        "GraphQL": ["graphql"],
    },
    "Data & Cloud": {
        "PostgreSQL": ["postgresql", "postgres"], "MySQL": ["mysql"],
        "MongoDB": ["mongodb", "mongo"], "Redis": ["redis"],
        "AWS": ["aws", "amazon web services"], "GCP": ["gcp", "google cloud"],
        "Azure": ["azure"], "Docker": ["docker"], "Kubernetes": ["kubernetes", "k8s"],
        "CI/CD": ["ci/cd", "github actions", "jenkins"],
        "Git": ["git", "github", "gitlab"], "Linux": ["linux"],
        "Spark": ["spark", "pyspark"], "Airflow": ["airflow"],
    },
    "Practices": {
        "Agile": ["agile", "scrum"], "Testing": ["unit testing", "pytest", "testing"],
        "MLOps": ["mlops", "model deployment", "ml pipelines"],
        "System Design": ["system design"], "Microservices": ["microservices"],
    },
}

STOPWORDS = set(
    "a an the and or of to in for with on at by is are was were be been being "
    "you your we our will would should can could have has had this that these "
    "those as from into over per etc who what when where which while work "
    "working team years year experience required requirements role job "
    "candidate ability strong good excellent plus including include includes "
    "using use used build building develop development design".split()
)

SECTIONS = {
    "summary": ["summary", "objective", "profile", "about"],
    "experience": ["experience", "work history", "employment", "internship"],
    "education": ["education", "b.tech", "bachelor", "degree", "university", "college"],
    "projects": ["projects", "project"],
    "skills": ["skills", "technical skills", "technologies", "tech stack"],
    "certifications": ["certifications", "certification", "certificates"],
}

ACTION_VERBS = set(
    "built developed designed implemented deployed automated optimized "
    "improved reduced increased led created engineered delivered shipped "
    "trained fine-tuned integrated architected launched".split()
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z][a-z0-9+#./-]*", text.lower())


def _alias_pattern(alias: str) -> re.Pattern:
    # word-boundary-ish match that tolerates symbols like c++, node.js, ci/cd
    return re.compile(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])")


_ALIAS_INDEX: list[tuple[str, str, re.Pattern]] = [
    (category, skill, _alias_pattern(alias))
    for category, skills in SKILL_TAXONOMY.items()
    for skill, aliases in skills.items()
    for alias in aliases
]


def extract_skills(text: str) -> dict[str, list[str]]:
    """Return {category: [canonical skills found]} for *text*."""
    lowered = normalize(text)
    found: dict[str, set[str]] = {}
    for category, skill, pattern in _ALIAS_INDEX:
        if pattern.search(lowered):
            found.setdefault(category, set()).add(skill)
    return {cat: sorted(skills) for cat, skills in sorted(found.items())}


def _flat(skills_by_cat: dict[str, list[str]]) -> set[str]:
    return {s for skills in skills_by_cat.values() for s in skills}


def top_keywords(text: str, limit: int = 25) -> list[tuple[str, int]]:
    words = [w.strip("./-") for w in tokenize(text)]
    counts = Counter(w for w in words if len(w) > 2 and w not in STOPWORDS)
    return counts.most_common(limit)


def resume_quality(resume: str) -> dict:
    lowered = normalize(resume)
    sections = {name: any(k in lowered for k in keys) for name, keys in SECTIONS.items()}
    metrics = len(re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|x|k|m|\+|users|ms|seconds|hours)?\b", resume))
    verbs = sorted({v for v in ACTION_VERBS if re.search(rf"\b{re.escape(v)}\b", lowered)})
    words = len(tokenize(resume))
    score = 0.0
    score += 40 * (sum(sections.values()) / len(sections))
    score += 30 * min(metrics / 5, 1.0)
    score += 20 * min(len(verbs) / 5, 1.0)
    score += 10 if 250 <= words <= 900 else (5 if words >= 150 else 0)
    return {
        "score": round(score, 1),
        "sections_present": [k for k, v in sections.items() if v],
        "sections_missing": [k for k, v in sections.items() if not v],
        "quantified_metrics": metrics,
        "action_verbs": verbs,
        "word_count": words,
    }


def analyze(resume: str, job_description: str) -> dict:
    """Analyze *resume* against *job_description*. Returns a JSON-ready dict."""
    if not resume.strip() or not job_description.strip():
        raise ValueError("Both resume text and job description are required.")

    resume_skills = extract_skills(resume)
    jd_skills = extract_skills(job_description)
    have, wanted = _flat(resume_skills), _flat(jd_skills)
    matched = sorted(have & wanted)
    missing = sorted(wanted - have)
    extra = sorted(have - wanted)

    skill_score = 100.0 * len(matched) / len(wanted) if wanted else 0.0

    jd_keywords = dict(top_keywords(job_description))
    resume_words = set(tokenize(resume))
    hit_keywords = [k for k in jd_keywords if k in resume_words]
    keyword_score = 100.0 * len(hit_keywords) / len(jd_keywords) if jd_keywords else 0.0

    quality = resume_quality(resume)
    overall = round(0.70 * skill_score + 0.20 * keyword_score + 0.10 * quality["score"], 1)

    by_category = {}
    for cat, skills in jd_skills.items():
        got = [s for s in skills if s in have]
        by_category[cat] = {
            "matched": got,
            "missing": [s for s in skills if s not in have],
            "coverage_percent": round(100 * len(got) / len(skills), 1) if skills else 0.0,
        }

    suggestions: list[str] = []
    if missing:
        suggestions.append(
            "Add evidence for missing JD skills (only if you have them): "
            + ", ".join(missing[:8]) + "."
        )
    if quality["sections_missing"]:
        suggestions.append("Add missing resume sections: " + ", ".join(quality["sections_missing"]) + ".")
    if quality["quantified_metrics"] < 3:
        suggestions.append("Quantify impact with numbers (e.g. 'cut latency 40%', 'served 10k users').")
    if len(quality["action_verbs"]) < 3:
        suggestions.append("Start bullets with strong action verbs: built, deployed, optimized, automated.")
    if quality["word_count"] < 250:
        suggestions.append("Resume looks short (<250 words) — expand project/experience bullets.")
    if quality["word_count"] > 900:
        suggestions.append("Resume looks long (>900 words) — trim to the most relevant 1–2 pages.")
    if not wanted:
        suggestions.append("No taxonomy skills detected in the JD — check the JD text or extend SKILL_TAXONOMY.")
    if not suggestions:
        suggestions.append("Strong match — tailor the summary line to this role and apply.")

    grade = ("Excellent" if overall >= 80 else "Good" if overall >= 60
             else "Fair" if overall >= 40 else "Needs work")

    return {
        "overall_score": overall,
        "grade": grade,
        "skill_score": round(skill_score, 1),
        "keyword_score": round(keyword_score, 1),
        "quality_score": quality["score"],
        "matched_skills": matched,
        "missing_skills": missing,
        "extra_skills": extra,
        "skills_by_category": by_category,
        "jd_top_keywords": [{"keyword": k, "count": c, "in_resume": k in resume_words}
                            for k, c in jd_keywords.items()],
        "quality": quality,
        "suggestions": suggestions,
    }


def _read(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="resumelens", description="ATS-style resume vs JD analyzer")
    parser.add_argument("--resume", required=True, help="resume .txt file (or - for stdin)")
    parser.add_argument("--jd", required=True, help="job description .txt file (or - for stdin)")
    parser.add_argument("--json", action="store_true", help="output JSON instead of a text report")
    args = parser.parse_args(argv)

    result = analyze(_read(args.resume), _read(args.jd))
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print(f"\n🔎 ResumeLens score: {result['overall_score']}/100  ({result['grade']})")
    print(f"   Skills {result['skill_score']} · Keywords {result['keyword_score']} · Quality {result['quality_score']}")
    print(f"\n✅ Matched ({len(result['matched_skills'])}): {', '.join(result['matched_skills']) or '—'}")
    print(f"❌ Missing ({len(result['missing_skills'])}): {', '.join(result['missing_skills']) or '—'}")
    print("\n💡 Suggestions:")
    for tip in result["suggestions"]:
        print(f"   - {tip}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
