import { useMemo, useState } from 'react';
import * as pdfjsLib from 'pdfjs-dist';
import pdfWorker from 'pdfjs-dist/build/pdf.worker.mjs?url';

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorker;

const tabs = ['Analyze Resume', 'Multi-Resume Compare', 'Recruiter Mode'];

const sampleResume = `PROFESSIONAL SUMMARY
Results-driven Software Engineer with 3 years of experience building scalable web applications and data pipelines. Proficient in Python, React, and cloud technologies. Passionate about clean code and collaborative problem-solving.

SKILLS
Python, JavaScript, React, Node.js, Django, Flask, SQL, PostgreSQL, MongoDB, Docker, AWS, Git, REST API, Agile, Scrum, Machine Learning, Pandas, NumPy, scikit-learn, Linux, Bash

EDUCATION
Bachelor of Technology in Computer Science
XYZ University, 2021

EXPERIENCE
Software Engineer - TechCorp Pvt. Ltd. (Jan 2022 - Present)
- Developed RESTful APIs using Django and Flask serving 50,000+ daily active users
- Implemented CI/CD pipelines using GitHub Actions, reducing deployment time by 40%
- Migrated monolithic application to microservices architecture on AWS ECS
- Led a team of 3 junior developers and conducted weekly code reviews

CERTIFICATIONS
AWS Certified Cloud Practitioner (2023)
Google Data Analytics Certificate - Coursera (2022)`;

const sampleJd = `Senior Software Engineer - Backend & Cloud

Requirements:
- 4+ years of professional software development experience
- Strong proficiency in Python, Django, FastAPI, or Flask
- Experience with RESTful API design and microservices architecture
- Proficiency in SQL and NoSQL databases such as PostgreSQL and MongoDB
- Hands-on experience with AWS or Azure
- Docker and Kubernetes for containerised deployments
- CI/CD pipelines with GitHub Actions or Jenkins
- Strong Agile / Scrum methodology
- Excellent communication and leadership skills

Preferred Qualifications:
- Experience with React or a modern frontend framework
- Machine Learning model deployment experience
- Terraform for infrastructure-as-code
- AWS Certified Developer or Solutions Architect certification`;

const skillVocabulary = [
  'python', 'java', 'javascript', 'typescript', 'react', 'angular', 'vue',
  'node.js', 'nodejs', 'django', 'flask', 'fastapi', 'sql', 'nosql',
  'postgresql', 'mongodb', 'mysql', 'redis', 'aws', 'azure', 'gcp', 'docker',
  'kubernetes', 'terraform', 'jenkins', 'github actions', 'ci/cd', 'devops',
  'microservices', 'rest api', 'graphql', 'linux', 'bash', 'machine learning',
  'ml', 'deep learning', 'nlp', 'data science', 'pandas', 'numpy',
  'scikit-learn', 'tensorflow', 'pytorch', 'git', 'agile', 'scrum',
  'communication', 'leadership', 'teamwork', 'problem solving'
];

const ontology = {
  python: ['django', 'flask', 'fastapi', 'pandas', 'numpy'],
  javascript: ['react', 'node.js', 'nodejs', 'typescript'],
  'machine learning': ['ml', 'deep learning', 'tensorflow', 'pytorch', 'scikit-learn'],
  cloud: ['aws', 'azure', 'gcp'],
  aws: ['cloud', 'ec2', 's3', 'lambda'],
  devops: ['ci/cd', 'docker', 'kubernetes', 'jenkins', 'github actions'],
  sql: ['postgresql', 'mysql', 'mongodb', 'database'],
  agile: ['scrum'],
  'rest api': ['restful', 'api', 'microservices']
};

const stopWords = new Set([
  'the', 'and', 'for', 'with', 'you', 'are', 'this', 'that', 'from', 'will',
  'your', 'have', 'has', 'our', 'into', 'using', 'such', 'any', 'or', 'of',
  'in', 'to', 'a', 'an', 'on', 'as', 'by', 'be', 'is'
]);

function normalize(text) {
  return text.toLowerCase().replace(/[^a-z0-9+#./\s-]/g, ' ');
}

function tokenize(text) {
  return normalize(text)
    .split(/\s+/)
    .map((word) => word.trim())
    .filter((word) => word.length > 2 && !stopWords.has(word));
}

function extractSkills(text) {
  const haystack = ` ${normalize(text)} `;
  return skillVocabulary.filter((skill) => {
    const escaped = skill.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return new RegExp(`(^|\\s)${escaped}(\\s|$)`).test(haystack);
  });
}

function detectYears(text) {
  const yearMatch = normalize(text).match(/(\d+)\+?\s+years?/);
  if (yearMatch) return Number(yearMatch[1]);
  const ranges = [...text.matchAll(/\b(19\d\d|20\d\d)\s*[-–—]\s*(19\d\d|20\d\d|present|current)\b/gi)];
  const currentYear = new Date().getFullYear();
  return ranges.reduce((total, [, start, end]) => {
    const last = /present|current/i.test(end) ? currentYear : Number(end);
    return total + Math.max(0, last - Number(start));
  }, 0);
}

function detectLevel(years, text) {
  const lower = normalize(text);
  if (lower.includes('senior') || lower.includes('lead') || years >= 5) return 'Experienced';
  if (years <= 1) return 'Fresher';
  return 'Mid-Level';
}

function keywordSimilarity(a, b) {
  const left = new Set(tokenize(a));
  const right = new Set(tokenize(b));
  if (!left.size || !right.size) return 0;
  const overlap = [...left].filter((word) => right.has(word)).length;
  return overlap / Math.sqrt(left.size * right.size);
}

function buildAnalysis(resumeText, jdText, name = 'Candidate') {
  const resumeSkills = extractSkills(resumeText);
  const jdSkills = extractSkills(jdText);
  const resumeLookup = new Set(resumeSkills);

  const matched = [];
  const missing = [];
  const ontologyMatches = [];

  jdSkills.forEach((skill) => {
    if (resumeLookup.has(skill)) {
      matched.push(skill);
      return;
    }

    const related = ontology[skill] || [];
    const relatedHit = related.find((item) => resumeLookup.has(item));
    if (relatedHit) {
      matched.push(skill);
      ontologyMatches.push([skill, relatedHit]);
      return;
    }

    missing.push(skill);
  });

  const extra = resumeSkills.filter((skill) => !jdSkills.includes(skill));
  const skillMatch = jdSkills.length ? (matched.length / jdSkills.length) * 100 : 0;
  const tfidfScore = keywordSimilarity(resumeText, jdText) * 100;
  const semanticScore = Math.min(100, tfidfScore * 1.12 + skillMatch * 0.18);
  const years = detectYears(resumeText);
  const sections = ['skills', 'education', 'experience', 'certifications'].filter((section) =>
    normalize(resumeText).includes(section)
  ).length;
  const atsScore = Math.min(100, skillMatch * 0.45 + sections * 10 + Math.min(tokenize(resumeText).length / 8, 20));
  const overallScore = semanticScore * 0.3 + skillMatch * 0.3 + tfidfScore * 0.2 + atsScore * 0.2;

  return {
    name,
    overallScore,
    semanticScore,
    tfidfScore,
    skillMatch,
    atsScore,
    matched,
    missing,
    extra,
    ontologyMatches,
    years,
    level: detectLevel(years, resumeText),
    jdSeniority: detectLevel(detectYears(jdText), jdText),
    resumeSkills,
    jdSkills,
    atsTips: [
      missing.length ? `Missing important JD keywords: ${missing.slice(0, 5).join(', ')}` : 'Required JD keywords are well covered.',
      sections < 4 ? 'Add clear Skills, Education, Experience, and Certifications sections.' : 'Standard resume sections are present.',
      'Mirror exact job-description phrasing where it is truthful.',
      'Use measurable impact in experience bullets.'
    ],
    recommendations: missing.slice(0, 5).map((skill) => `Add stronger evidence for ${skill} through projects, bullets, or certifications.`)
  };
}

function scoreClass(score) {
  if (score >= 70) return 'score-high';
  if (score >= 50) return 'score-mid';
  return 'score-low';
}

function scoreLabel(score) {
  if (score >= 99.5) return 'Perfect Match';
  if (score >= 80) return 'Strong Match';
  if (score >= 65) return 'Good Match';
  if (score >= 50) return 'Partial Match';
  return 'Needs Work';
}

function isPerfectScore(score) {
  return score >= 99.5;
}

function Card({ title, children, className = '' }) {
  return (
    <section className={`card ${className}`}>
      <div className="card-title">{title}</div>
      {children}
    </section>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric-box">
      <div className={`metric-value ${scoreClass(value)}`}>{value.toFixed(1)}%</div>
      <div className="metric-label">{label}</div>
    </div>
  );
}

function SkillTag({ children, type = 'extra' }) {
  return <span className={`skill-tag skill-${type}`}>{children}</span>;
}

function ScoreBar({ label, value }) {
  return (
    <div className="score-row">
      <div className="score-row-label">
        <span>{label}</span>
        <strong>{value.toFixed(1)}%</strong>
      </div>
      <div className="score-track">
        <div className={`score-fill ${scoreClass(value)}`} style={{ width: `${Math.min(value, 100)}%` }} />
      </div>
    </div>
  );
}

function EmptyState({ title, subtitle }) {
  return (
    <div className="empty-state">
      <div className="empty-state-mark">RS</div>
      <div className="empty-state-title">{title}</div>
      <p>{subtitle}</p>
    </div>
  );
}

async function extractPdfText(file) {
  const data = await file.arrayBuffer();
  const pdf = await pdfjsLib.getDocument({ data }).promise;
  const pages = [];

  for (let pageNumber = 1; pageNumber <= pdf.numPages; pageNumber += 1) {
    const page = await pdf.getPage(pageNumber);
    const content = await page.getTextContent();
    const text = content.items.map((item) => item.str).join(' ');
    pages.push(text);
  }

  return pages.join('\n\n').trim();
}

export default function App() {
  const [activeTab, setActiveTab] = useState(0);
  const [resumeText, setResumeText] = useState('');
  const [jdText, setJdText] = useState('');
  const [multiResumes, setMultiResumes] = useState([{ name: 'Candidate 1', text: '' }]);
  const [result, setResult] = useState(null);
  const [multiResults, setMultiResults] = useState([]);
  const [message, setMessage] = useState('');
  const [resumeFileName, setResumeFileName] = useState('');
  const [readingPdf, setReadingPdf] = useState(false);

  const canAnalyze = resumeText.trim() && jdText.trim();

  const scoreData = useMemo(() => {
    if (!result) return [];
    return [
      ['Semantic', result.semanticScore],
      ['TF-IDF', result.tfidfScore],
      ['Skills', result.skillMatch],
      ['ATS', result.atsScore]
    ];
  }, [result]);

  function loadSamples() {
    setResumeText(sampleResume);
    setJdText(sampleJd);
    setResumeFileName('');
    setMessage('Sample resume and job description loaded.');
  }

  async function handleResumePdfUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      setMessage('Please upload a PDF resume.');
      event.target.value = '';
      return;
    }

    setReadingPdf(true);
    setMessage(`Reading ${file.name}...`);

    try {
      const text = await extractPdfText(file);
      if (!text) {
        setMessage('No selectable text was found in that PDF. Try a text-based PDF instead of a scanned image.');
        return;
      }
      setResumeText(text);
      setResumeFileName(file.name);
      setResult(null);
      setMessage(`Resume text extracted from ${file.name}.`);
    } catch (error) {
      setMessage(`Could not read that PDF: ${error.message || 'unknown error'}`);
    } finally {
      setReadingPdf(false);
      event.target.value = '';
    }
  }

  async function handleCandidatePdfUpload(index, event) {
    const file = event.target.files?.[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      setMessage('Please upload a PDF resume.');
      event.target.value = '';
      return;
    }

    setMessage(`Reading ${file.name}...`);

    try {
      const text = await extractPdfText(file);
      if (!text) {
        setMessage('No selectable text was found in that PDF. Try a text-based PDF instead of a scanned image.');
        return;
      }
      updateCandidate(index, {
        name: file.name.replace(/\.pdf$/i, ''),
        text
      });
      setMultiResults([]);
      setMessage(`Candidate resume extracted from ${file.name}.`);
    } catch (error) {
      setMessage(`Could not read that PDF: ${error.message || 'unknown error'}`);
    } finally {
      event.target.value = '';
    }
  }

  function analyze() {
    if (!canAnalyze) {
      setMessage('Paste both resume text and job description text before analyzing.');
      return;
    }
    setResult(buildAnalysis(resumeText, jdText));
    setMessage('Analysis complete.');
    setActiveTab(0);
  }

  function compareAll() {
    if (!jdText.trim()) {
      setMessage('Paste one job description before comparing candidates.');
      return;
    }
    const rows = multiResumes
      .filter((item) => item.text.trim())
      .map((item) => buildAnalysis(item.text, jdText, item.name))
      .sort((a, b) => b.overallScore - a.overallScore);

    setMultiResults(rows);
    setMessage(rows.length ? 'Candidate ranking complete.' : 'Add resume text for at least one candidate.');
  }

  function updateCandidate(index, patch) {
    setMultiResumes((items) => items.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  }

  function addCandidate() {
    if (multiResumes.length >= 5) return;
    setMultiResumes((items) => [...items, { name: `Candidate ${items.length + 1}`, text: '' }]);
  }

  return (
    <main className="app-container">
      <header className="app-header">
        <div>
          <p className="eyebrow">React Frontend</p>
          <h1>Resume vs JD Smart Matcher</h1>
          <p>ATS scoring, skill-gap analysis, recruiter ranking, and explainable match intelligence in a Vite React interface.</p>
        </div>
        <div className="badge-row">
          {['Semantic scoring', 'TF-IDF overlap', 'Skill ontology', 'ATS review', 'Multi-resume'].map((badge) => (
            <span className="badge" key={badge}>{badge}</span>
          ))}
        </div>
      </header>

      <nav className="tabs" aria-label="Matcher views">
        {tabs.map((tab, index) => (
          <button
            className={`tab-button ${activeTab === index ? 'active' : ''}`}
            key={tab}
            onClick={() => setActiveTab(index)}
            type="button"
          >
            {tab}
          </button>
        ))}
      </nav>

      {message && <div className="message">{message}</div>}

      {activeTab === 0 && (
        <section className="tab-panel">
          <div className="split-grid">
            <div className="panel-left">
              <Card title="Resume PDF Upload">
                <label className="file-drop">
                  <input
                    type="file"
                    accept="application/pdf,.pdf"
                    onChange={handleResumePdfUpload}
                    disabled={readingPdf}
                  />
                  <span>{readingPdf ? 'Extracting PDF text...' : 'Choose resume PDF'}</span>
                </label>
                <p className="file-note">
                  {resumeFileName ? `Loaded: ${resumeFileName}` : 'Upload a text-based PDF, or paste resume text below.'}
                </p>
              </Card>
              <Card title="Resume Text">
                <textarea
                  value={resumeText}
                  onChange={(event) => setResumeText(event.target.value)}
                  placeholder="Paste resume text here..."
                />
              </Card>
              <Card title="Job Description">
                <textarea
                  value={jdText}
                  onChange={(event) => setJdText(event.target.value)}
                  placeholder="Paste job description here..."
                />
              </Card>
              <div className="action-row">
                <button className="primary-button" onClick={analyze} type="button">Analyze Match</button>
                <button className="secondary-button" onClick={loadSamples} type="button">Load Sample</button>
              </div>
            </div>

            <div className="panel-right">
              {result ? (
                <>
                  <Card title="Overall Match" className="score-card">
                    <div className={`big-score ${scoreClass(result.overallScore)}`}>{result.overallScore.toFixed(1)}%</div>
                    <div className="score-caption">{scoreLabel(result.overallScore)}</div>
                    {isPerfectScore(result.overallScore) && (
                      <div className="perfect-score-message">
                        Congrats! This resume is a perfect match for the job description.
                      </div>
                    )}
                  </Card>
                  <div className="metrics-row">
                    <Metric label="Semantic" value={result.semanticScore} />
                    <Metric label="TF-IDF" value={result.tfidfScore} />
                    <Metric label="Skills" value={result.skillMatch} />
                    <Metric label="ATS" value={result.atsScore} />
                  </div>
                  <div className="info-card">
                    <div>
                      <span className="info-label">Candidate Level</span>
                      <strong>{result.level}</strong>
                      <small>{result.years} years detected</small>
                    </div>
                    <div>
                      <span className="info-label">JD Target</span>
                      <strong>{result.jdSeniority}</strong>
                    </div>
                  </div>
                </>
              ) : (
                <EmptyState title="Ready to analyze" subtitle="Paste a resume and job description, or load the sample data." />
              )}
            </div>
          </div>

          {result && (
            <>
              <div className="charts-grid">
                <Card title="Score Breakdown">
                  {scoreData.map(([label, value]) => <ScoreBar key={label} label={label} value={value} />)}
                </Card>
                <Card title="ATS Tips">
                  {result.atsTips.map((tip) => <div className="rec-card" key={tip}>{tip}</div>)}
                </Card>
              </div>

              <div className="grid-3">
                <Card title="Matched Skills">
                  {result.matched.length ? result.matched.map((skill) => <SkillTag key={skill} type="matched">{skill}</SkillTag>) : <p className="empty-text">No matches found.</p>}
                </Card>
                <Card title="Missing Skills">
                  {result.missing.length ? result.missing.map((skill) => <SkillTag key={skill} type="missing">{skill}</SkillTag>) : <p className="empty-text">No major skill gaps detected.</p>}
                </Card>
                <Card title="Bonus Skills">
                  {result.extra.length ? result.extra.map((skill) => <SkillTag key={skill}>{skill}</SkillTag>) : <p className="empty-text">No extra skills detected.</p>}
                </Card>
              </div>

              {!!result.ontologyMatches.length && (
                <Card title="Ontology Matches">
                  {result.ontologyMatches.map(([jdSkill, resumeSkill]) => (
                    <span className="ontology-badge" key={`${jdSkill}-${resumeSkill}`}>{jdSkill} ~= {resumeSkill}</span>
                  ))}
                </Card>
              )}
            </>
          )}
        </section>
      )}

      {activeTab === 1 && (
        <section className="tab-panel">
          <div className="split-grid">
            <div className="panel-left">
              <Card title="Shared Job Description">
                <textarea value={jdText} onChange={(event) => setJdText(event.target.value)} placeholder="Paste one JD for all candidates..." />
              </Card>
              {multiResumes.map((candidate, index) => (
                <Card title={`Candidate ${index + 1}`} key={index}>
                  <input value={candidate.name} onChange={(event) => updateCandidate(index, { name: event.target.value })} />
                  <label className="file-drop compact">
                    <input
                      type="file"
                      accept="application/pdf,.pdf"
                      onChange={(event) => handleCandidatePdfUpload(index, event)}
                    />
                    <span>Upload candidate PDF</span>
                  </label>
                  <textarea value={candidate.text} onChange={(event) => updateCandidate(index, { text: event.target.value })} placeholder="Paste candidate resume text..." />
                </Card>
              ))}
              <div className="action-row">
                <button className="primary-button" onClick={compareAll} type="button">Compare All</button>
                <button className="secondary-button" onClick={addCandidate} disabled={multiResumes.length >= 5} type="button">Add Candidate</button>
              </div>
            </div>

            <div className="panel-right">
              {multiResults.length ? (
                <Card title="Candidate Rankings">
                  <div className="rankings-list">
                    {multiResults.map((item, index) => (
                      <div className="rank-card" key={item.name}>
                        <div className="rank-header">
                          <span>#{index + 1}</span>
                          <strong>{item.name}</strong>
                          <span className={scoreClass(item.overallScore)}>{item.overallScore.toFixed(1)}%</span>
                        </div>
                        <ScoreBar label="Overall" value={item.overallScore} />
                        <div className="tag-row">
                          {item.matched.slice(0, 8).map((skill) => <SkillTag key={skill} type="matched">{skill}</SkillTag>)}
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              ) : (
                <EmptyState title="No ranking yet" subtitle="Paste candidate resumes and compare them against the shared JD." />
              )}
            </div>
          </div>
        </section>
      )}

      {activeTab === 2 && (
        <section className="tab-panel">
          {result ? (
            <div className="split-grid">
              <div className="panel-left">
                <Card title="Explainable Score">
                  <table className="info-table">
                    <thead>
                      <tr>
                        <th>Component</th>
                        <th>Weight</th>
                        <th>Score</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr><td>Semantic similarity</td><td>30%</td><td>{result.semanticScore.toFixed(1)}%</td></tr>
                      <tr><td>Skill matching</td><td>30%</td><td>{result.skillMatch.toFixed(1)}%</td></tr>
                      <tr><td>TF-IDF overlap</td><td>20%</td><td>{result.tfidfScore.toFixed(1)}%</td></tr>
                      <tr><td>ATS compatibility</td><td>20%</td><td>{result.atsScore.toFixed(1)}%</td></tr>
                    </tbody>
                  </table>
                </Card>
                <Card title="Bias-Free Profile">
                  <div className="profile-grid">
                    <div><span>Experience Level</span><strong>{result.level}</strong></div>
                    <div><span>Years Detected</span><strong>{result.years}</strong></div>
                    <div><span>Resume Skills</span><strong>{result.resumeSkills.length}</strong></div>
                    <div><span>JD Skills</span><strong>{result.jdSkills.length}</strong></div>
                  </div>
                </Card>
              </div>
              <div className="panel-right">
                <Card title="Hiring Recommendation">
                  <p className="recommendation-text">
                    {isPerfectScore(result.overallScore)
                      ? 'Congrats! This resume is perfect for the role and should be shortlisted immediately.'
                      : `${scoreLabel(result.overallScore)} - ${result.overallScore >= 65 ? 'recommended for screening.' : 'review skill gaps before screening.'}`}
                  </p>
                </Card>
                <Card title="Next Actions">
                  {result.recommendations.length ? result.recommendations.map((item) => <div className="rec-card" key={item}>{item}</div>) : <div className="rec-card">Resume aligns well with the core JD skills.</div>}
                </Card>
              </div>
            </div>
          ) : (
            <EmptyState title="No recruiter view yet" subtitle="Run an analysis first to populate recruiter intelligence." />
          )}
        </section>
      )}

      <footer className="app-footer">Resume vs JD Smart Matcher - React frontend</footer>
    </main>
  );
}
