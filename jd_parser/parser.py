"""
Job Description Parser
Extracts required/preferred skills, experience requirements, and certifications.
"""

import re
import logging
from typing import List

logger = logging.getLogger(__name__)

# Section headers for JD
JD_SECTIONS = {
    "required": [
        "required", "requirements", "must have", "must-have",
        "mandatory", "essential", "minimum qualifications",
        "basic qualifications", "what you need",
    ],
    "preferred": [
        "preferred", "nice to have", "nice-to-have", "bonus",
        "good to have", "desired", "plus", "additional",
        "preferred qualifications", "what we'd love",
    ],
    "responsibilities": [
        "responsibilities", "duties", "what you'll do",
        "role", "you will", "key responsibilities", "job duties",
    ],
    "about": [
        "about", "overview", "description", "who we are", "the role",
    ],
}

EXPERIENCE_PATTERNS = [
    r"(\d+)\+?\s*years?\s+of\s+experience",
    r"(\d+)\+?\s*years?\s+experience",
    r"minimum\s+(\d+)\s+years?",
    r"at\s+least\s+(\d+)\s+years?",
    r"(\d+)-(\d+)\s+years?",
]

# Common tech skills vocabulary for extraction
TECH_SKILLS_VOCAB = {
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go",
    "rust", "kotlin", "swift", "r", "scala", "php", "ruby", "perl",
    "matlab", "sql", "nosql", "bash", "shell",
    # Frameworks
    "react", "angular", "vue", "node.js", "nodejs", "django", "flask",
    "fastapi", "spring", "express", "next.js", "nextjs", "nuxt",
    "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn",
    "pandas", "numpy", "spark", "hadoop",
    # Cloud & DevOps
    "aws", "azure", "gcp", "docker", "kubernetes", "k8s", "terraform",
    "ansible", "jenkins", "github actions", "ci/cd", "devops",
    "microservices", "rest api", "graphql", "linux", "unix",
    # Databases
    "mysql", "postgresql", "mongodb", "redis", "elasticsearch",
    "cassandra", "oracle", "dynamodb", "sqlite", "firebase",
    # Other
    "machine learning", "ml", "deep learning", "nlp", "computer vision",
    "data science", "data engineering", "etl", "tableau", "power bi",
    "excel", "git", "jira", "agile", "scrum", "figma", "photoshop",
    "blockchain", "web3", "cybersecurity", "networking", "cloud computing",
}


class JDParser:
    """Parses job descriptions into structured components."""

    def parse(self, text: str) -> dict:
        """
        Main entry point.
        Args:
            text: Raw job description text
        Returns:
            Structured dict with skills, experience, certifications, etc.
        """
        cleaned = self._clean(text)
        sections = self._split_sections(cleaned)

        required_skills = self._extract_skills(sections.get("required", "") + "\n" + sections.get("responsibilities", ""))
        preferred_skills = self._extract_skills(sections.get("preferred", ""))
        all_skills = self._extract_skills(cleaned)

        # Skills appearing in JD but not categorized
        uncategorized = [s for s in all_skills if s not in required_skills and s not in preferred_skills]
        required_skills = list(dict.fromkeys(required_skills + uncategorized))

        return {
            "raw_text": cleaned,
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "all_skills": list(dict.fromkeys(required_skills + preferred_skills)),
            "experience_required": self._extract_experience(cleaned),
            "certifications": self._extract_certifications(cleaned),
            "responsibilities": self._extract_responsibilities(sections),
            "seniority": self._detect_seniority(cleaned),
        }

    # ──────────────────────────────────────────────────────────
    def _clean(self, text: str) -> str:
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"\t", " ", text)
        text = re.sub(r" {2,}", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _split_sections(self, text: str) -> dict:
        lines = text.split("\n")
        sections = {k: "" for k in JD_SECTIONS}
        current = "about"
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            detected = self._detect_section(stripped.lower())
            if detected:
                current = detected
            else:
                sections[current] += stripped + "\n"
        return sections

    def _detect_section(self, line: str) -> str | None:
        clean_line = re.sub(r"[:\-–—]", "", line).strip()
        for section, keywords in JD_SECTIONS.items():
            for kw in keywords:
                if clean_line == kw or clean_line.startswith(kw + " "):
                    return section
        return None

    def _extract_skills(self, text: str) -> List[str]:
        """Extract skills by matching against vocabulary + pattern detection."""
        if not text:
            return []
        text_lower = text.lower()
        found = []

        # Vocabulary match
        for skill in TECH_SKILLS_VOCAB:
            pattern = r"\b" + re.escape(skill) + r"\b"
            if re.search(pattern, text_lower):
                found.append(skill.title() if len(skill.split()) == 1 else skill.title())

        # Also extract items from bullet lists
        bullets = re.findall(r"[•·▪◦\-*]\s*([^\n•·▪◦\-*]{3,60})", text)
        for b in bullets:
            b = b.strip().rstrip(".,;:")
            if 2 < len(b) < 60 and b not in found:
                found.append(b)

        return list(dict.fromkeys(found))

    def _extract_experience(self, text: str) -> dict:
        """Extract required years of experience."""
        text_lower = text.lower()
        for pattern in EXPERIENCE_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                groups = match.groups()
                if len(groups) == 2 and all(g.isdigit() for g in groups):
                    return {"min": int(groups[0]), "max": int(groups[1]), "raw": match.group()}
                else:
                    years = int(groups[0])
                    return {"min": years, "max": None, "raw": match.group()}
        return {"min": 0, "max": None, "raw": "Not specified"}

    def _extract_certifications(self, text: str) -> List[str]:
        """Find certification requirements."""
        cert_patterns = [
            r"\b(AWS\s+\w+\s*\w*\s*Certified[^,\n]*)",
            r"\b(Google\s+\w+\s*Certified[^,\n]*)",
            r"\b(Microsoft\s+\w+\s*Certified[^,\n]*)",
            r"\b(PMP|CISSP|CEH|CPA|CFA|PMI|ITIL|Scrum Master|CSM|CISM|CCNA|CCNP)[^,\n]*",
        ]
        found = []
        for pat in cert_patterns:
            matches = re.findall(pat, text, re.IGNORECASE)
            found.extend([m.strip() for m in matches])
        return list(dict.fromkeys(found))

    def _extract_responsibilities(self, sections: dict) -> List[str]:
        text = sections.get("responsibilities", "")
        lines = [l.strip().lstrip("•·▪◦-* ") for l in text.split("\n") if l.strip()]
        return [l for l in lines if len(l) > 10][:10]

    def _detect_seniority(self, text: str) -> str:
        text_lower = text.lower()
        if any(w in text_lower for w in ["senior", "lead", "principal", "staff", "director", "head of"]):
            return "Senior"
        if any(w in text_lower for w in ["junior", "entry", "fresher", "graduate", "intern"]):
            return "Junior"
        if any(w in text_lower for w in ["mid-level", "mid level", "intermediate"]):
            return "Mid-Level"
        return "Mid-Level"  # default
