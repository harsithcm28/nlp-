"""
Resume Parser - Extracts and structures data from PDF and DOCX resumes.
Supports: education, skills, certifications, projects, work experience.
Bias-free: ignores name, gender, photo, address.
"""

import re
import io
import logging
from pathlib import Path
from typing import Optional

import PyPDF2
import pdfplumber
from docx import Document

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────
# Keyword dictionaries for section detection
# ──────────────────────────────────────────────────────────────
SECTION_HEADERS = {
    "skills": [
        "skills", "technical skills", "core competencies",
        "technologies", "tools", "expertise", "proficiencies",
        "technical proficiencies", "key skills", "skill set",
    ],
    "education": [
        "education", "educational background", "academic background",
        "academics", "qualifications", "degrees",
    ],
    "experience": [
        "experience", "work experience", "professional experience",
        "employment history", "work history", "career history",
        "professional background", "internships", "employment",
    ],
    "projects": [
        "projects", "personal projects", "academic projects",
        "key projects", "notable projects", "portfolio",
    ],
    "certifications": [
        "certifications", "certificates", "awards", "achievements",
        "licenses", "accreditations", "professional certifications",
    ],
    "summary": [
        "summary", "profile", "objective", "about me",
        "professional summary", "career objective", "overview",
    ],
}

DEGREE_KEYWORDS = [
    "b.tech", "b.e.", "b.sc", "bsc", "bachelor", "b.a.", "ba",
    "m.tech", "m.e.", "m.sc", "msc", "master", "m.s.", "ms", "mba",
    "ph.d", "phd", "doctorate", "diploma", "associate",
    "b.com", "bcom", "bca", "mca",
]

CERT_KEYWORDS = [
    "certified", "certification", "certificate", "aws", "azure",
    "gcp", "google", "microsoft", "cisco", "oracle", "pmp", "scrum",
    "agile", "comptia", "cissp", "ceh", "coursera", "udemy", "edx",
    "linkedin learning",
]

# Soft skills vocabulary
SOFT_SKILLS = {
    "communication", "leadership", "teamwork", "problem solving",
    "critical thinking", "time management", "adaptability",
    "creativity", "collaboration", "attention to detail",
    "analytical", "interpersonal", "presentation", "negotiation",
    "multitasking", "self-motivated", "organized", "flexible",
    "proactive", "customer service", "conflict resolution",
    "decision making", "emotional intelligence", "mentoring",
}


# ──────────────────────────────────────────────────────────────
# Main Parser Class
# ──────────────────────────────────────────────────────────────
class ResumeParser:
    """Parses resumes from PDF or DOCX and returns structured data."""

    def parse(self, file_obj, file_type: str) -> dict:
        """
        Entry point. Returns a structured dict with all resume sections.
        Args:
            file_obj: File-like object (BytesIO or UploadedFile)
            file_type: 'pdf' or 'docx'
        """
        raw_text = self._extract_text(file_obj, file_type)
        cleaned = self._clean_text(raw_text)
        sections = self._split_sections(cleaned)

        return {
            "raw_text": cleaned,
            "skills": self._parse_skills(sections),
            "soft_skills": self._parse_soft_skills(cleaned),
            "education": self._parse_education(sections),
            "experience": self._parse_experience(sections),
            "projects": self._parse_projects(sections),
            "certifications": self._parse_certifications(sections),
            "summary": sections.get("summary", ""),
            "experience_level": self._detect_experience_level(sections, cleaned),
            "years_of_experience": self._estimate_years(cleaned),
        }

    # ──────────────────────────────────────────────────────────
    # Text Extraction
    # ──────────────────────────────────────────────────────────
    def _extract_text(self, file_obj, file_type: str) -> str:
        try:
            if file_type == "pdf":
                return self._extract_pdf(file_obj)
            elif file_type == "docx":
                return self._extract_docx(file_obj)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
        except Exception as e:
            logger.error(f"Text extraction error: {e}")
            return ""

    def _extract_pdf(self, file_obj) -> str:
        """Try pdfplumber first (better), fallback to PyPDF2."""
        text = ""
        data = file_obj.read() if hasattr(file_obj, "read") else file_obj
        try:
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception:
            try:
                reader = PyPDF2.PdfReader(io.BytesIO(data))
                for page in reader.pages:
                    text += (page.extract_text() or "") + "\n"
            except Exception as e:
                logger.error(f"PDF extraction failed: {e}")
        return text

    def _extract_docx(self, file_obj) -> str:
        data = file_obj.read() if hasattr(file_obj, "read") else file_obj
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text)
        return "\n".join(paragraphs)

    # ──────────────────────────────────────────────────────────
    # Text Cleaning
    # ──────────────────────────────────────────────────────────
    def _clean_text(self, text: str) -> str:
        """Remove noise while preserving structure."""
        # Normalize whitespace
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"\t", " ", text)
        text = re.sub(r" {2,}", " ", text)
        # Remove URLs (bias: no social profiles in scoring)
        text = re.sub(r"https?://\S+", "", text)
        text = re.sub(r"www\.\S+", "", text)
        # Remove email addresses
        text = re.sub(r"\S+@\S+\.\S+", "", text)
        # Remove phone numbers
        text = re.sub(r"[\+\(]?[0-9][0-9\s\-\(\)]{7,}[0-9]", "", text)
        # Collapse multiple blank lines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    # ──────────────────────────────────────────────────────────
    # Section Splitting
    # ──────────────────────────────────────────────────────────
    def _split_sections(self, text: str) -> dict:
        """Identify resume sections and map them."""
        lines = text.split("\n")
        sections = {k: "" for k in SECTION_HEADERS}
        current_section = "summary"

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            detected = self._detect_section(stripped)
            if detected:
                current_section = detected
            else:
                sections[current_section] += stripped + "\n"

        return sections

    def _detect_section(self, line: str) -> Optional[str]:
        """Return section name if line looks like a section header."""
        lower = line.lower().strip(":-•–—")
        for section, keywords in SECTION_HEADERS.items():
            if any(kw == lower or lower.startswith(kw) for kw in keywords):
                return section
        return None

    # ──────────────────────────────────────────────────────────
    # Section Parsers
    # ──────────────────────────────────────────────────────────
    def _parse_skills(self, sections: dict) -> list:
        """Extract technical skills from skills section."""
        text = sections.get("skills", "")
        if not text:
            return []
        # Split by common delimiters
        skills = re.split(r"[,;|\n•·▪◦–\-]", text)
        cleaned = []
        for s in skills:
            s = s.strip().strip("•·▪◦–-").strip()
            if 1 < len(s) < 60 and not s.isdigit():
                cleaned.append(s)
        return list(dict.fromkeys(cleaned))  # deduplicate preserving order

    def _parse_soft_skills(self, text: str) -> list:
        """Detect soft skills throughout the entire resume."""
        text_lower = text.lower()
        found = []
        for skill in SOFT_SKILLS:
            if skill in text_lower:
                found.append(skill.title())
        return found

    def _parse_education(self, sections: dict) -> list:
        """Extract education entries."""
        text = sections.get("education", "")
        if not text:
            return []
        entries = []
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for line in lines:
            lower = line.lower()
            if any(kw in lower for kw in DEGREE_KEYWORDS) or re.search(r"\b(20\d\d|19\d\d)\b", line):
                entries.append(line)
        return entries if entries else lines[:5]

    def _parse_experience(self, sections: dict) -> list:
        """Extract work experience entries."""
        text = sections.get("experience", "")
        if not text:
            return []
        # Heuristic: lines with company/role patterns or dates
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        entries, current = [], []
        for line in lines:
            if re.search(r"\b(20\d\d|19\d\d)\b", line) or re.search(
                r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b",
                line.lower(),
            ):
                if current:
                    entries.append(" ".join(current))
                current = [line]
            else:
                current.append(line)
        if current:
            entries.append(" ".join(current))
        return entries if entries else lines[:8]

    def _parse_projects(self, sections: dict) -> list:
        """Extract project entries."""
        text = sections.get("projects", "")
        if not text:
            return []
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        return lines[:10]

    def _parse_certifications(self, sections: dict) -> list:
        """Extract certifications and awards."""
        text = sections.get("certifications", "")
        if not text:
            # Fallback: search entire resume
            return []
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        certs = []
        for line in lines:
            lower = line.lower()
            if any(kw in lower for kw in CERT_KEYWORDS) or len(line) > 10:
                certs.append(line)
        return certs

    # ──────────────────────────────────────────────────────────
    # Experience Level Detection
    # ──────────────────────────────────────────────────────────
    def _detect_experience_level(self, sections: dict, full_text: str) -> str:
        years = self._estimate_years(full_text)
        if years <= 1:
            return "Fresher"
        elif years <= 4:
            return "Mid-Level"
        else:
            return "Experienced"

    def _estimate_years(self, text: str) -> float:
        """Estimate total years of experience from date ranges in text."""
        # Find year ranges like "2019 - 2022" or "2020 – Present"
        pattern = r"\b(20\d\d|19\d\d)\s*[-–—to]+\s*(20\d\d|19\d\d|present|current|now)\b"
        matches = re.findall(pattern, text.lower())
        total = 0.0
        import datetime
        current_year = datetime.datetime.now().year
        for start, end in matches:
            try:
                s = int(start)
                e = current_year if end in ("present", "current", "now") else int(end)
                total += max(0, e - s)
            except ValueError:
                pass
        return round(total, 1)
