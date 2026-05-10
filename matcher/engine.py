"""
Match Engine
============
Combines multiple NLP methods to produce comprehensive resume-JD match scores:
  1. TF-IDF + Cosine Similarity       (keyword overlap)
  2. Semantic Similarity              (sentence-transformers / fallback)
  3. Skill Matching                   (exact + ontology-aware)
  4. ATS Score                        (keyword density, format signals)
  5. Skill Gap Analysis
  6. Personalised Recommendations
"""

import re
import math
import logging
from typing import Optional
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────
# Skill Ontology  (related / equivalent skills)
# ──────────────────────────────────────────────────────────────
SKILL_ONTOLOGY = {
    "machine learning": {"ml", "deep learning", "ai", "artificial intelligence", "neural networks", "tensorflow", "pytorch"},
    "ml": {"machine learning", "deep learning", "ai"},
    "javascript": {"js", "node.js", "nodejs", "typescript", "ts", "react", "angular", "vue"},
    "python": {"py", "django", "flask", "fastapi", "pandas", "numpy"},
    "software development": {"application engineering", "software engineering", "programming", "coding", "development"},
    "application engineering": {"software development", "software engineering", "programming"},
    "data science": {"data analysis", "analytics", "data analytics", "statistical analysis"},
    "cloud": {"aws", "azure", "gcp", "cloud computing", "cloud infrastructure"},
    "aws": {"amazon web services", "cloud", "ec2", "s3", "lambda"},
    "devops": {"ci/cd", "continuous integration", "continuous delivery", "jenkins", "github actions", "docker", "kubernetes"},
    "docker": {"containerization", "containers", "devops"},
    "kubernetes": {"k8s", "container orchestration", "devops"},
    "react": {"reactjs", "react.js", "frontend", "javascript", "js"},
    "sql": {"database", "mysql", "postgresql", "relational database", "rdbms"},
    "nlp": {"natural language processing", "text mining", "text analysis", "spacy", "nltk"},
    "computer vision": {"cv", "image processing", "opencv"},
    "agile": {"scrum", "kanban", "sprint", "project management"},
    "rest api": {"restful", "api", "web services", "http"},
    "linux": {"unix", "bash", "shell scripting", "command line"},
    "cybersecurity": {"security", "infosec", "information security", "ethical hacking", "penetration testing"},
}

# Certification recommendations by skill domain
CERT_RECOMMENDATIONS = {
    "cloud": ["AWS Solutions Architect", "Google Cloud Professional", "Azure Administrator"],
    "data science": ["Google Data Analytics Certificate", "IBM Data Science Professional", "Coursera ML Specialization"],
    "machine learning": ["Deep Learning Specialization (Coursera)", "TensorFlow Developer Certificate", "AWS Machine Learning Specialty"],
    "cybersecurity": ["CompTIA Security+", "CEH", "CISSP", "CISM"],
    "devops": ["AWS DevOps Engineer", "Kubernetes CKA", "Docker Certified Associate"],
    "project management": ["PMP", "PSM (Scrum Master)", "PMI-ACP"],
    "python": ["PCEP - Python Certified", "Django/Flask on Coursera"],
    "web development": ["Meta Front-End Developer Certificate", "freeCodeCamp Responsive Web Design"],
}

# Learning resource templates
LEARNING_RESOURCES = {
    "python": ["Python for Everybody – Coursera", "Real Python (realpython.com)", "Automate the Boring Stuff (Book)"],
    "machine learning": ["ML by Andrew Ng – Coursera", "fast.ai – Practical Deep Learning", "Kaggle Learn"],
    "react": ["React Docs (react.dev)", "Scrimba React Course", "Epic React by Kent C. Dodds"],
    "sql": ["Mode Analytics SQL Tutorial", "SQLZoo", "LeetCode SQL Problems"],
    "docker": ["Docker Official Docs", "KodeKloud Docker for Beginners", "TechWorld with Nana (YouTube)"],
    "aws": ["AWS Skill Builder", "A Cloud Guru", "AWS Free Tier hands-on"],
    "data science": ["Kaggle Courses", "Towards Data Science (Medium)", "DataCamp"],
}

# Alternate job role suggestions by skill cluster
ROLE_SUGGESTIONS = {
    "python+machine learning": ["ML Engineer", "Data Scientist", "AI Research Engineer", "NLP Engineer"],
    "react+javascript": ["Frontend Developer", "UI Engineer", "Full-Stack Developer"],
    "devops+docker+kubernetes": ["DevOps Engineer", "Platform Engineer", "Site Reliability Engineer"],
    "sql+data science": ["Data Analyst", "Business Analyst", "BI Developer"],
    "aws+cloud": ["Cloud Architect", "Cloud Engineer", "Solutions Architect"],
    "cybersecurity": ["Security Analyst", "Penetration Tester", "SOC Analyst"],
    "java+spring": ["Backend Developer", "Java Developer", "Enterprise Developer"],
}


class MatchEngine:
    """Core matching engine."""

    def __init__(self):
        self._semantic_model = None
        self._semantic_available = False
        self._try_load_semantic_model()

    def _try_load_semantic_model(self):
        try:
            from sentence_transformers import SentenceTransformer
            self._semantic_model = SentenceTransformer("all-MiniLM-L6-v2")
            self._semantic_available = True
            logger.info("Semantic model loaded: all-MiniLM-L6-v2")
        except Exception as e:
            logger.warning(f"Semantic model unavailable, using TF-IDF only: {e}")
            self._semantic_available = False

    # ──────────────────────────────────────────────────────────
    # Main Match Method
    # ──────────────────────────────────────────────────────────
    def match(self, resume_data: dict, jd_data: dict) -> dict:
        """
        Full analysis pipeline.
        Returns comprehensive result dict.
        """
        resume_text = resume_data.get("raw_text", "")
        jd_text = jd_data.get("raw_text", "")

        tfidf_score = self._tfidf_similarity(resume_text, jd_text)
        semantic_score = self._semantic_similarity(resume_text, jd_text)
        skill_analysis = self._skill_analysis(resume_data, jd_data)
        ats_score = self._ats_score(resume_data, jd_data)

        # Weighted overall score
        overall = self._compute_overall(tfidf_score, semantic_score, skill_analysis["skill_match_pct"], ats_score)

        recommendations = self._generate_recommendations(
            resume_data, jd_data, skill_analysis
        )

        return {
            "overall_score": round(overall, 1),
            "tfidf_score": round(tfidf_score * 100, 1),
            "semantic_score": round(semantic_score * 100, 1),
            "skill_match_pct": round(skill_analysis["skill_match_pct"], 1),
            "ats_score": round(ats_score, 1),
            "matched_skills": skill_analysis["matched"],
            "missing_skills": skill_analysis["missing"],
            "extra_skills": skill_analysis["extra"],
            "ontology_matches": skill_analysis["ontology_matches"],
            "recommendations": recommendations,
            "experience_level": resume_data.get("experience_level", "Unknown"),
            "years_of_experience": resume_data.get("years_of_experience", 0),
            "jd_seniority": jd_data.get("seniority", "Unknown"),
            "semantic_available": self._semantic_available,
            "ats_tips": self._ats_tips(resume_data, jd_data),
            "alternate_roles": self._suggest_roles(resume_data),
        }

    # ──────────────────────────────────────────────────────────
    # Scoring Methods
    # ──────────────────────────────────────────────────────────
    def _tfidf_similarity(self, text1: str, text2: str) -> float:
        if not text1 or not text2:
            return 0.0
        try:
            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                max_features=5000,
                sublinear_tf=True,
            )
            tfidf = vectorizer.fit_transform([text1, text2])
            score = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0]
            return float(score)
        except Exception as e:
            logger.error(f"TF-IDF error: {e}")
            return 0.0

    def _semantic_similarity(self, text1: str, text2: str) -> float:
        if self._semantic_available and self._semantic_model:
            try:
                emb = self._semantic_model.encode([text1[:512], text2[:512]])
                # Cosine similarity
                dot = sum(a * b for a, b in zip(emb[0], emb[1]))
                norm1 = math.sqrt(sum(a ** 2 for a in emb[0]))
                norm2 = math.sqrt(sum(b ** 2 for b in emb[1]))
                if norm1 and norm2:
                    return float(dot / (norm1 * norm2))
            except Exception as e:
                logger.warning(f"Semantic similarity error: {e}")
        # Fallback: Jaccard similarity over words
        set1 = set(text1.lower().split())
        set2 = set(text2.lower().split())
        if not set1 or not set2:
            return 0.0
        return len(set1 & set2) / len(set1 | set2)

    def _skill_analysis(self, resume_data: dict, jd_data: dict) -> dict:
        """Exact + ontology-aware skill matching."""
        resume_skills_raw = [s.lower() for s in resume_data.get("skills", [])]
        jd_required = [s.lower() for s in jd_data.get("required_skills", [])]
        jd_preferred = [s.lower() for s in jd_data.get("preferred_skills", [])]
        all_jd_skills = list(dict.fromkeys(jd_required + jd_preferred))

        matched, ontology_matches, missing = [], [], []

        resume_text_lower = resume_data.get("raw_text", "").lower()

        for jd_skill in all_jd_skills:
            # 1. Exact match
            if jd_skill in resume_skills_raw or jd_skill in resume_text_lower:
                matched.append(jd_skill)
                continue

            # 2. Ontology match
            related = SKILL_ONTOLOGY.get(jd_skill, set())
            found_related = None
            for rel in related:
                if rel in resume_skills_raw or rel in resume_text_lower:
                    found_related = rel
                    break
            if found_related:
                ontology_matches.append((jd_skill, found_related))
                matched.append(jd_skill)
                continue

            # 3. Partial match (substring)
            partial = any(jd_skill in rs or rs in jd_skill for rs in resume_skills_raw)
            if partial:
                matched.append(jd_skill)
            else:
                missing.append(jd_skill)

        extra = [s for s in resume_skills_raw if s not in all_jd_skills and len(s) > 2]
        total = len(all_jd_skills) if all_jd_skills else 1
        pct = (len(matched) / total) * 100

        return {
            "matched": matched,
            "missing": missing,
            "extra": extra[:15],
            "ontology_matches": ontology_matches,
            "skill_match_pct": pct,
        }

    def _ats_score(self, resume_data: dict, jd_data: dict) -> float:
        """
        ATS compatibility heuristic.
        Factors: keyword density, section completeness, skill presence.
        """
        score = 0.0
        weights = {
            "keyword_density": 35,
            "section_completeness": 25,
            "skill_overlap": 30,
            "length_appropriateness": 10,
        }

        resume_text = resume_data.get("raw_text", "").lower()
        jd_skills = [s.lower() for s in jd_data.get("all_skills", [])]

        # Keyword density
        if jd_skills:
            hits = sum(1 for s in jd_skills if s in resume_text)
            kd = min(hits / len(jd_skills), 1.0) * weights["keyword_density"]
        else:
            kd = weights["keyword_density"] * 0.5
        score += kd

        # Section completeness
        sections_present = sum([
            bool(resume_data.get("skills")),
            bool(resume_data.get("education")),
            bool(resume_data.get("experience")),
            bool(resume_data.get("certifications")),
            bool(resume_data.get("summary")),
        ])
        sc = (sections_present / 5) * weights["section_completeness"]
        score += sc

        # Skill overlap
        matched = len(resume_data.get("skills", []))
        total_jd = len(jd_data.get("all_skills", [])) or 1
        so = min(matched / total_jd, 1.0) * weights["skill_overlap"]
        score += so

        # Length appropriateness (ideal: 400-1000 words)
        word_count = len(resume_text.split())
        if 400 <= word_count <= 1200:
            la = weights["length_appropriateness"]
        elif 200 <= word_count < 400 or 1200 < word_count <= 1800:
            la = weights["length_appropriateness"] * 0.7
        else:
            la = weights["length_appropriateness"] * 0.4
        score += la

        return min(score, 100.0)

    def _compute_overall(self, tfidf: float, semantic: float, skill_pct: float, ats: float) -> float:
        """Weighted combination of all scores."""
        return (
            tfidf * 100 * 0.20
            + semantic * 100 * 0.30
            + skill_pct * 0.30
            + ats * 0.20
        )

    # ──────────────────────────────────────────────────────────
    # Recommendations
    # ──────────────────────────────────────────────────────────
    def _generate_recommendations(self, resume_data: dict, jd_data: dict, skill_analysis: dict) -> dict:
        level = resume_data.get("experience_level", "Mid-Level")
        missing_skills = skill_analysis.get("missing", [])[:8]

        # Technical skill suggestions
        tech_suggestions = []
        for skill in missing_skills[:5]:
            resources = LEARNING_RESOURCES.get(skill.lower(), [f"Search '{skill}' on Coursera / Udemy / YouTube"])
            tech_suggestions.append({"skill": skill, "resources": resources})

        # Cert suggestions
        cert_recs = []
        for domain, certs in CERT_RECOMMENDATIONS.items():
            resume_text = resume_data.get("raw_text", "").lower()
            if domain in resume_text or any(s.lower() in domain for s in resume_data.get("skills", [])):
                cert_recs.extend(certs[:2])
        cert_recs = list(dict.fromkeys(cert_recs))[:5]

        # Soft skills gap
        soft_in_resume = {s.lower() for s in resume_data.get("soft_skills", [])}
        soft_suggestions = []
        key_soft = ["Communication", "Leadership", "Problem Solving", "Teamwork", "Analytical"]
        for s in key_soft:
            if s.lower() not in soft_in_resume:
                soft_suggestions.append(s)

        # Level-specific advice
        level_advice = self._level_advice(level, missing_skills)

        return {
            "technical": tech_suggestions,
            "certifications": cert_recs,
            "soft_skills": soft_suggestions[:3],
            "level_advice": level_advice,
            "resume_tips": self._resume_tips(resume_data, skill_analysis),
        }

    def _level_advice(self, level: str, missing_skills: list) -> list:
        base = []
        if level == "Fresher":
            base = [
                "Build 2-3 personal or open-source projects to demonstrate practical skills.",
                "Contribute to GitHub repos to show collaborative coding ability.",
                "Include GPA, relevant coursework, and academic projects prominently.",
                "Target internships and entry-level roles to gain initial work experience.",
            ]
        elif level == "Mid-Level":
            base = [
                "Quantify achievements: 'Improved API latency by 40%' over vague descriptions.",
                "Highlight leadership of small teams or ownership of features/modules.",
                "Consider specialising in a niche to stand out (MLOps, FinTech, Distributed Systems).",
                "Begin preparing for senior roles by mentoring juniors and leading design decisions.",
            ]
        else:  # Experienced
            base = [
                "Emphasise business impact, not just technical tasks — revenue saved, scale handled.",
                "Showcase architectural decisions and cross-functional collaboration.",
                "Thought leadership: blog posts, conference talks, or open-source contributions.",
                "Keep the resume focused on the last 10 years; omit early irrelevant roles.",
            ]
        return base

    def _resume_tips(self, resume_data: dict, skill_analysis: dict) -> list:
        tips = []
        if not resume_data.get("summary"):
            tips.append("Add a professional summary (3-4 lines) at the top of your resume.")
        if not resume_data.get("certifications"):
            tips.append("List any certifications, online courses, or professional training completed.")
        if len(resume_data.get("skills", [])) < 5:
            tips.append("Expand your Skills section — ATS scanners rely heavily on keyword density.")
        if skill_analysis.get("missing"):
            top_missing = ", ".join(skill_analysis["missing"][:3])
            tips.append(f"Integrate these high-priority keywords naturally: {top_missing}.")
        tips.append("Use bullet points with action verbs: 'Designed', 'Implemented', 'Led', 'Optimised'.")
        tips.append("Ensure consistent date format (e.g., Jan 2022 – Mar 2024) for ATS parsing.")
        return tips[:6]

    def _ats_tips(self, resume_data: dict, jd_data: dict) -> list:
        tips = []
        jd_skills = [s.lower() for s in jd_data.get("all_skills", [])]
        resume_text = resume_data.get("raw_text", "").lower()

        missing_kw = [s for s in jd_skills if s not in resume_text][:5]
        if missing_kw:
            tips.append(f"❌ Missing ATS keywords: {', '.join(missing_kw)}")
        tips.append("✅ Use standard section headings: 'Work Experience', 'Education', 'Skills'.")
        tips.append("✅ Avoid tables, text boxes, or graphics — ATS parsers cannot read them.")
        tips.append("✅ Save/submit as .pdf or .docx — never image-based PDFs.")
        tips.append("✅ Mirror exact phrasing from the job description where truthful.")
        if not resume_data.get("summary"):
            tips.append("❌ No summary section detected — add a keyword-rich professional summary.")
        return tips

    def _suggest_roles(self, resume_data: dict) -> list:
        skills_lower = {s.lower() for s in resume_data.get("skills", [])}
        resume_lower = resume_data.get("raw_text", "").lower()
        suggestions = []
        for cluster, roles in ROLE_SUGGESTIONS.items():
            cluster_skills = set(cluster.split("+"))
            if cluster_skills.issubset(skills_lower) or any(s in resume_lower for s in cluster_skills):
                suggestions.extend(roles)
        return list(dict.fromkeys(suggestions))[:6]
