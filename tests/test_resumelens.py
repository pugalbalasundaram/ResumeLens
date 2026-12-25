import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from resumelens import analyze, extract_skills, resume_quality, top_keywords  # noqa: E402

RESUME = """Summary: AI engineer.
Skills: Python, NLP, LLMs, RAG, FastAPI, Docker, Git
Experience: Built RAG chatbot for 10k users, reduced latency 40%.
Projects: Deployed sentiment model. Education: B.Tech, college.
Certifications: Deep learning."""
JD = "Need Python, NLP, LLMs, RAG, Kubernetes, AWS and React experience."


class TestExtractSkills(unittest.TestCase):
    def test_aliases(self):
        skills = extract_skills("I use sklearn, JS and retrieval-augmented generation")
        flat = {s for v in skills.values() for s in v}
        self.assertIn("scikit-learn", flat)
        self.assertIn("JavaScript", flat)
        self.assertIn("RAG", flat)

    def test_no_false_positive_substring(self):
        # "git" must not match inside "digital"
        flat = {s for v in extract_skills("digital marketing").values() for s in v}
        self.assertNotIn("Git", flat)

    def test_categories(self):
        self.assertIn("AI / ML", extract_skills("deep learning with pytorch"))


class TestAnalyze(unittest.TestCase):
    def test_matched_and_missing(self):
        r = analyze(RESUME, JD)
        self.assertIn("Python", r["matched_skills"])
        self.assertIn("Kubernetes", r["missing_skills"])
        self.assertTrue(0 <= r["overall_score"] <= 100)
        self.assertTrue(r["suggestions"])

    def test_perfect_skill_match_scores_higher(self):
        good = analyze(RESUME, "Python NLP LLMs RAG FastAPI Docker Git")
        bad = analyze(RESUME, "Kubernetes AWS React Java Spark Airflow")
        self.assertGreater(good["overall_score"], bad["overall_score"])
        self.assertEqual(good["skill_score"], 100.0)

    def test_empty_input_raises(self):
        with self.assertRaises(ValueError):
            analyze("", JD)
        with self.assertRaises(ValueError):
            analyze(RESUME, "  ")

    def test_category_coverage(self):
        r = analyze(RESUME, JD)
        for cat in r["skills_by_category"].values():
            self.assertTrue(0 <= cat["coverage_percent"] <= 100)


class TestQualityAndKeywords(unittest.TestCase):
    def test_quality_detects_sections_and_metrics(self):
        q = resume_quality(RESUME)
        self.assertIn("experience", q["sections_present"])
        self.assertGreaterEqual(q["quantified_metrics"], 2)
        self.assertIn("built", q["action_verbs"])

    def test_top_keywords_excludes_stopwords(self):
        words = [w for w, _ in top_keywords("python python python and the data data")]
        self.assertEqual(words[0], "python")
        self.assertNotIn("the", words)


if __name__ == "__main__":
    unittest.main()
