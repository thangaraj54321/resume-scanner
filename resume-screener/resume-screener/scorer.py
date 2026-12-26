import re
import pdfplumber
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILLS = ["python", "java", "javascript", "c++", "sql", "mysql", "mongodb", "html", "css",
          "react", "node.js", "express", "flask", "django", "git", "docker", "aws",
          "machine learning", "rest api", "solidity", "blockchain"]

def extract_text(file, filename):
    if filename.lower().endswith(".pdf"):
        with pdfplumber.open(file) as pdf:
            return "\n".join(p.extract_text() or "" for p in pdf.pages)
    doc = Document(file)
    cells = [c.text for t in doc.tables for r in t.rows for c in r.cells]
    return "\n".join([p.text for p in doc.paragraphs] + cells)

def find_skills(text):
    text = text.lower()
    return {s for s in SKILLS
            if re.search(rf"(?<![a-z0-9]){re.escape(s)}(?![a-z0-9+#])", text)}

def redact(text):
    """Drop personal details before scoring. Names are not reliably detected."""
    text = re.sub(r"(?im)^\s*(name|gender|sex|age|dob|date of birth|religion|marital status)\s*[:\-].*$", "", text)
    text = re.sub(r"\S+@\S+", "", text)
    return re.sub(r"\+?\d[\d \-]{8,}\d", "", text)

def score(job, resume):
    resume = redact(resume)
    need, have = find_skills(job), find_skills(resume)
    try:
        m = TfidfVectorizer(stop_words="english").fit_transform([job, resume])
        similarity = float(cosine_similarity(m[0], m[1])[0][0])
    except ValueError:  # no usable words
        similarity = 0.0
    if need:
        total = 0.7 * len(need & have) / len(need) + 0.3 * similarity
    else:
        total = similarity
    return round(total * 100), sorted(need & have), sorted(need - have)
