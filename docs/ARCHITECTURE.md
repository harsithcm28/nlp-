# Architecture Documentation

## System Overview

```text
User
  |
  v
React UI (frontend/src/App.jsx)
  |
  |-- Resume text input
  |-- Job description text input
  |-- Multi-candidate resume inputs
  |
  v
In-browser matching logic
  |
  |-- Text normalization
  |-- Keyword tokenization
  |-- Skill vocabulary extraction
  |-- Related-skill ontology lookup
  |-- Experience level detection
  |-- ATS-style section checks
  |
  v
React dashboard state
  |
  |-- Overall match score
  |-- Semantic-style score
  |-- Keyword / TF-IDF-style score
  |-- Skill match score
  |-- ATS compatibility score
  |-- Matched, missing, bonus, and related skills
  |-- Candidate ranking
  |-- Recruiter recommendation
```

## Frontend Data Flow

1. User pastes resume text and job description text.
2. React stores the inputs in component state.
3. The matcher normalizes text and extracts known skills from the skill vocabulary.
4. Required job-description skills are compared with resume skills.
5. Related skills are matched through the ontology map.
6. Scores are calculated in JavaScript.
7. React renders the dashboard, ranking view, and recruiter explanation.

## Score Weights

```js
overallScore =
  semanticScore * 0.30 +
  skillMatch    * 0.30 +
  tfidfScore    * 0.20 +
  atsScore      * 0.20;
```

## Main React Files

```text
frontend/src/App.jsx
  Main application, state, scoring logic, tabs, and dashboard rendering.

frontend/src/styles.css
  Responsive dashboard styles.

frontend/src/main.jsx
  React entry point.
```

## Skill Ontology Examples

```text
python           -> django, flask, fastapi, pandas, numpy
javascript       -> react, node.js, typescript
machine learning -> ml, deep learning, tensorflow, pytorch, scikit-learn
devops           -> ci/cd, docker, kubernetes, jenkins, github actions
sql              -> postgresql, mysql, mongodb, database
```

## Optional Python Modules

The repository still includes Python parser and matcher modules as reference code:

```text
resume_parser/
jd_parser/
matcher/
utils/
```

They are not required to run the React app. They can be reused later if the project grows into a React frontend plus API backend.
