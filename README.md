# Resume vs JD Smart Matcher

React-based resume and job-description matching dashboard.

The project has been converted from Streamlit to a Vite + React frontend. The main app now runs from the `frontend/` folder and performs matching in the browser with JavaScript scoring logic.

## What It Does

- Compares resume text against a job description
- Uploads text-based resume PDFs and extracts resume text in the browser
- Calculates overall, semantic-style, keyword, skill, and ATS scores
- Shows matched skills, missing skills, bonus skills, and related skill matches
- Compares up to 5 candidates against one job description
- Provides a recruiter-mode score explanation and hiring recommendation
- Runs as a React frontend at `http://localhost:3000`

## Project Structure

```text
resume_matcher/
|-- frontend/
|   |-- src/
|   |   |-- App.jsx          # React matcher application
|   |   |-- main.jsx
|   |   `-- styles.css       # React dashboard styling
|   |-- index.html
|   |-- package.json
|   |-- vite.config.js
|   `-- README.md
|-- resume_parser/           # Optional Python reference parser logic
|-- jd_parser/               # Optional Python reference JD parser logic
|-- matcher/                 # Optional Python reference scoring logic
|-- utils/                   # Optional report/chart utilities from old version
|-- sample_data/
|-- docs/
|-- Dockerfile               # React production Docker build
`-- README.md
```

## Run The React App

Use PowerShell from the repository folder:

```powershell
cd D:\resume_smart_matcher\resume_matcher\frontend
npm.cmd install
npm.cmd run dev
```

Open:

```text
http://localhost:3000
```

If PowerShell blocks `npm`, use `npm.cmd` exactly as shown above.

## Build For Production

```powershell
cd D:\resume_smart_matcher\resume_matcher\frontend
npm.cmd run build
```

The static production files are created in:

```text
frontend/dist/
```

## Docker

Build and run the React production app:

```bash
docker build -t resume-matcher-react .
docker run -p 3000:80 resume-matcher-react
```

Open:

```text
http://localhost:3000
```

## Notes

- The old Streamlit entry point has been removed.
- The React UI is self-contained and does not require a Python server.
- The Python modules are still present as reference logic if you later want to build an API-backed version.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 |
| Build Tool | Vite |
| Styling | CSS |
| PDF Text Extraction | pdfjs-dist |
| Matching Logic | JavaScript in-browser scoring |
| Deployment | Static build or Docker/Nginx |

## License

MIT License. Free for educational and personal use.
