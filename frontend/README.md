# Resume Smart Matcher React Frontend

This folder contains the Vite + React version of the Resume vs JD Smart Matcher frontend.

The current React app is self-contained: it does not need the old Streamlit UI or a backend API to show the main matching workflow. It supports:

- Single resume vs job description analysis
- Resume PDF upload with browser-side text extraction
- In-browser keyword, skill, ATS, and overall scoring
- Matched, missing, bonus, and related skill display
- Multi-candidate comparison
- Recruiter-mode score explanation

## Run locally

```bash
cd resume_matcher/frontend
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

Use `Choose resume PDF` on the Analyze Resume tab to load a text-based PDF. Scanned image PDFs need OCR first.

## Build

```bash
npm run build
```

The production files are generated in `dist/`.
