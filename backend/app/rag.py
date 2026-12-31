import json
import math
import re
import zipfile
from pathlib import Path
from typing import Any, Optional
import xml.etree.ElementTree as ET

import httpx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from .config import settings
from .models import DocumentChunk, Material, Subject, SyllabusUnit


def extract_text_from_file(file_path: Path, mime_type: str = "") -> str:
    """Extract text from PDF, DOCX, PPTX, TXT/MD, or image metadata."""
    suffix = file_path.suffix.lower()

    if suffix in {".txt", ".md", ".csv", ".json", ".py", ".c", ".java", ".sql"}:
        return file_path.read_text(encoding="utf-8", errors="ignore")

    if suffix == ".pdf":
        # Try pypdf first
        try:
            from pypdf import PdfReader  # type: ignore

            reader = PdfReader(str(file_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n\n".join(p.strip() for p in pages if p.strip())
            if text:
                return text
        except Exception:
            pass

        # Fallback: extract readable literal strings from uncompressed PDF bytes
        try:
            raw = file_path.read_bytes()
            decoded = raw.decode("latin-1", errors="ignore")
            # Collect text inside parentheses in PDF content streams
            matches = re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", decoded)
            cleaned = []
            for m in matches:
                s = (
                    m.replace(r"\n", "\n")
                    .replace(r"\r", " ")
                    .replace(r"\t", " ")
                    .replace(r"\(", "(")
                    .replace(r"\)", ")")
                )
                if len(s) >= 2 and sum(c.isalpha() or c.isdigit() or c.isspace() for c in s) / max(len(s), 1) > 0.65:
                    cleaned.append(s)
            text = " ".join(cleaned)
            return re.sub(r"\s+", " ", text).strip()
        except Exception:
            return ""

    if suffix == ".docx":
        try:
            import docx  # type: ignore

            doc = docx.Document(str(file_path))
            paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            return "\n".join(paras)
        except Exception:
            pass
        # Pure stdlib zip+XML fallback
        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            texts = [el.text for el in root.iter() if el.tag.endswith("}t") and el.text]
            return re.sub(r"\s+", " ", " ".join(texts)).strip()
        except Exception:
            return ""

    if suffix == ".pptx":
        try:
            from pptx import Presentation  # type: ignore

            prs = Presentation(str(file_path))
            slides_text = []
            for idx, slide in enumerate(prs.slides, 1):
                parts = [f"--- Slide {idx} ---"]
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text:
                        parts.append(shape.text.strip())
                slides_text.append("\n".join(parts))
            return "\n\n".join(slides_text)
        except Exception:
            pass
        # Pure stdlib zip+XML fallback
        try:
            slides_text = []
            with zipfile.ZipFile(file_path, "r") as zf:
                slide_files = sorted(
                    n for n in zf.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)
                )
                for idx, sf in enumerate(slide_files, 1):
                    root = ET.fromstring(zf.read(sf))
                    texts = [el.text for el in root.iter() if el.tag.endswith("}t") and el.text]
                    if texts:
                        slides_text.append(f"--- Slide {idx} ---\n" + " ".join(texts))
            return "\n\n".join(slides_text).strip()
        except Exception:
            return ""

    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        return (
            f"[Image Study Material: {file_path.name}]. "
            "Visual notes/diagram uploaded. Configure GEMINI_API_KEY for OCR & diagram reasoning."
        )

    return ""


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 120) -> list[str]:
    """Split text into overlapping chunks preserving sentence/paragraph boundaries."""
    clean = re.sub(r"\r\n?", "\n", text).strip()
    if not clean:
        return []
    if len(clean) <= chunk_size:
        return [clean]

    chunks = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + chunk_size)
        if end < len(clean):
            # Prefer breaking on paragraph or sentence boundary
            boundary = max(
                clean.rfind("\n\n", start + chunk_size // 2, end),
                clean.rfind(". ", start + chunk_size // 2, end),
                clean.rfind("\n", start + chunk_size // 2, end),
            )
            if boundary > start:
                end = boundary + 1
        part = clean[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(clean):
            break
        start = max(end - overlap, start + 1)
    return chunks


def get_gemini_embedding(text: str) -> Optional[list[float]]:
    """Compute vector embedding via Google Gemini Embeddings API when configured."""
    if not settings.GEMINI_API_KEY:
        return None
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_EMBED_MODEL}:embedContent?key={settings.GEMINI_API_KEY}"
    )
    payload = {
        "model": f"models/{settings.GEMINI_EMBED_MODEL}",
        "content": {"parts": [{"text": text[:6000]}]},
    }
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code == 200:
                values = resp.json().get("embedding", {}).get("values")
                if isinstance(values, list) and values:
                    return values
    except Exception:
        return None
    return None


def index_subject_syllabus(db: Session, subject: Subject) -> int:
    """Index official syllabus units & topics for a subject into DocumentChunk."""
    # Remove prior syllabus chunks for this subject
    db.query(DocumentChunk).filter(
        DocumentChunk.subject_id == subject.id,
        DocumentChunk.material_id.is_(None),
        DocumentChunk.source_type == "syllabus",
    ).delete(synchronize_session=False)

    created = 0
    objectives = json.loads(subject.objectives_json or "[]")
    outcomes = json.loads(subject.outcomes_json or "[]")
    overview_text = (
        f"Subject: {subject.code} - {subject.title}. "
        f"Semester {subject.semester}, Credits: {subject.credits}, Type: {subject.subject_type}. "
        f"Regulation: {subject.regulation.code if subject.regulation else 'General'}. "
        f"Description: {subject.description}\n"
        f"Course Objectives: {' | '.join(objectives)}\n"
        f"Course Outcomes: {' | '.join(outcomes)}"
    )
    db.add(
        DocumentChunk(
            subject_id=subject.id,
            source_title=f"{subject.code} Official Syllabus Overview",
            source_type="syllabus",
            unit_label="Overview",
            chunk_index=0,
            content=overview_text,
        )
    )
    created += 1

    for unit in subject.units:
        topic_lines = []
        for t in unit.topics:
            kps = json.loads(t.key_points_json or "[]")
            kp_str = f" Key points: {', '.join(kps)}." if kps else ""
            topic_lines.append(f"- {t.title}: {t.content_overview}{kp_str}")
        unit_text = (
            f"Subject: {subject.code} {subject.title} | Unit {unit.unit_number}: {unit.title} "
            f"({unit.hours} Hours).\nSummary: {unit.summary}\nTopics:\n" + "\n".join(topic_lines)
        )
        for idx, ch in enumerate(chunk_text(unit_text, chunk_size=900, overlap=120)):
            db.add(
                DocumentChunk(
                    subject_id=subject.id,
                    unit_id=unit.id,
                    source_title=f"{subject.code} Official Syllabus",
                    source_type="syllabus",
                    unit_label=f"Unit {unit.unit_number}",
                    chunk_index=idx,
                    content=ch,
                )
            )
            created += 1

    db.commit()
    return created


def index_material(db: Session, material: Material) -> int:
    """Chunk and vector-index an uploaded study material."""
    db.query(DocumentChunk).filter(DocumentChunk.material_id == material.id).delete(
        synchronize_session=False
    )
    text = (material.extracted_text or "").strip()
    if not text:
        return 0

    unit_label = f"Unit {material.unit.unit_number}" if material.unit else "General"
    chunks = chunk_text(text, chunk_size=750, overlap=120)
    for idx, ch in enumerate(chunks):
        emb = get_gemini_embedding(ch) if idx < 15 else None
        db.add(
            DocumentChunk(
                material_id=material.id,
                subject_id=material.subject_id,
                unit_id=material.unit_id,
                source_title=material.title,
                source_type=material.material_type,
                unit_label=unit_label,
                chunk_index=idx,
                content=ch,
                embedding_json=json.dumps(emb) if emb else None,
            )
        )
    db.commit()
    return len(chunks)


def _cosine_vec(a: list[float], b: list[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    na = float(np.linalg.norm(va))
    nb = float(np.linalg.norm(vb))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    subject_id: Optional[int] = None,
    unit_id: Optional[int] = None,
    top_k: int = 5,
    min_score: float = 0.07,
) -> list[dict[str, Any]]:
    """Hybrid RAG retrieval: TF-IDF cosine + Gemini embedding cosine when available."""
    q = db.query(DocumentChunk)
    if subject_id:
        q = q.filter(DocumentChunk.subject_id == subject_id)
    if unit_id:
        # Prefer unit chunks but allow overview/subject-level if unit has few chunks
        unit_chunks = q.filter(DocumentChunk.unit_id == unit_id).all()
        chunks = unit_chunks if len(unit_chunks) >= 2 else q.all()
    else:
        chunks = q.all()

    if not chunks:
        return []

    corpus = [f"{c.source_title} {c.unit_label} {c.content}" for c in chunks]
    query_clean = query.strip()
    if not query_clean:
        selected = chunks[:top_k]
        return [
            {
                "id": c.id,
                "source_title": c.source_title,
                "source_type": c.source_type,
                "unit_label": c.unit_label,
                "subject_id": c.subject_id,
                "unit_id": c.unit_id,
                "content": c.content,
                "score": 1.0,
            }
            for c in selected
        ]

    # Lexical TF-IDF cosine similarity (ngram 1-2 for domain phrases like "binary search tree")
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=8000)
        tfidf_matrix = vectorizer.fit_transform(corpus + [query_clean])
        tfidf_scores = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()
    except Exception:
        tfidf_scores = np.zeros(len(chunks))

    # Optional keyword overlap boost
    q_tokens = {
        tok
        for tok in re.findall(r"[a-zA-Z0-9]{2,}", query_clean.lower())
        if tok not in {"what", "explain", "define", "give", "mark", "marks", "write", "about", "how", "why", "the", "and", "for", "with", "notes", "unit", "short", "long", "simple"}
    }

    # Optional embedding similarity if chunks have stored embeddings and API key exists
    query_emb = None
    if any(c.embedding_json for c in chunks) and settings.GEMINI_API_KEY:
        query_emb = get_gemini_embedding(query_clean)

    scored = []
    for idx, c in enumerate(chunks):
        lex_score = float(tfidf_scores[idx])
        c_lower = f"{c.source_title} {c.unit_label} {c.content}".lower()
        overlap = sum(1 for tok in q_tokens if tok in c_lower) / max(len(q_tokens), 1) if q_tokens else 0.0
        emb_score = 0.0
        if query_emb and c.embedding_json:
            try:
                emb_score = max(0.0, _cosine_vec(query_emb, json.loads(c.embedding_json)))
            except Exception:
                emb_score = 0.0

        # Boost exact unit match when unit requested
        unit_boost = 0.12 if (unit_id and c.unit_id == unit_id) else 0.0
        if query_emb and c.embedding_json:
            final_score = 0.55 * emb_score + 0.30 * lex_score + 0.15 * overlap + unit_boost
        else:
            final_score = 0.65 * lex_score + 0.35 * overlap + unit_boost

        if math.isnan(final_score):
            final_score = 0.0
        scored.append((final_score, c))

    scored.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, c in scored[:top_k]:
        if score >= min_score or (not q_tokens and idx >= 0):
            results.append(
                {
                    "id": c.id,
                    "source_title": c.source_title,
                    "source_type": c.source_type,
                    "unit_label": c.unit_label,
                    "subject_id": c.subject_id,
                    "unit_id": c.unit_id,
                    "content": c.content,
                    "score": round(score, 3),
                }
            )
    return results


def parse_syllabus_text(raw_text: str, fallback_title: str = "Uploaded Syllabus") -> dict[str, Any]:
    """Automatically extract structured syllabus JSON (code, title, COs, Units, Topics) from text."""
    text = re.sub(r"\r\n?", "\n", raw_text).strip()

    code_match = re.search(r"\b([A-Z]{2,4}\s?\d{3,4}[A-Z]?)\b", text)
    course_code = code_match.group(1).replace(" ", "") if code_match else "CS3000"

    # Extract title near course code or first non-empty line
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    title = fallback_title
    if lines:
        for ln in lines[:8]:
            if course_code in ln.replace(" ", ""):
                cleaned = ln.replace(course_code, "").strip(" -:|.")
                if len(cleaned) >= 4:
                    title = cleaned[:140]
                    break
        else:
            title = lines[0][:140]

    credits_match = re.search(r"(?:credits?|c)\s*[:=-]?\s*(\d(?:\.\d)?)", text, re.IGNORECASE)
    credits = float(credits_match.group(1)) if credits_match else 3.0

    # Objectives & Outcomes
    objectives = []
    obj_block = re.search(
        r"COURSE OBJECTIVES?\s*[:\-]?\s*(.*?)(?=COURSE OUTCOMES?|UNIT\s+[I1V]|$)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if obj_block:
        for ln in obj_block.group(1).split("\n"):
            ln = re.sub(r"^[\d•\-*.)\s]+", "", ln).strip()
            if len(ln) > 10:
                objectives.append(ln[:220])

    outcomes = []
    co_block = re.search(
        r"COURSE OUTCOMES?\s*[:\-]?\s*(.*?)(?=UNIT\s+[I1V]|TEXT\s*BOOKS?|REFERENCES?|$)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if co_block:
        for ln in co_block.group(1).split("\n"):
            ln = re.sub(r"^(?:CO\d+[\s:.\-]*|[\d•\-*.)\s]+)", "", ln, flags=re.IGNORECASE).strip()
            if len(ln) > 10:
                outcomes.append(ln[:240])

    # Extract Units (UNIT I, UNIT 1, UNIT II, etc.)
    unit_pattern = re.compile(
        r"(UNIT\s+(?:I{1,3}|IV|V|VI|[1-6])\s*[:\-–.]?\s*[^\n]*)",
        re.IGNORECASE,
    )
    matches = list(unit_pattern.finditer(text))
    roman_map = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}
    units = []
    for i, m in enumerate(matches):
        header = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        # Stop at Textbooks / Total / References
        body = re.split(r"\n\s*(?:TEXT\s*BOOKS?|REFERENCES?|TOTAL\s*:)", body, flags=re.IGNORECASE)[0].strip()

        num_m = re.search(r"UNIT\s+(I{1,3}|IV|V|VI|[1-6])", header, re.IGNORECASE)
        raw_num = num_m.group(1).upper() if num_m else str(i + 1)
        unit_number = roman_map.get(raw_num, int(raw_num) if raw_num.isdigit() else i + 1)

        hours_m = re.search(r"(\d{1,2})\s*(?:hrs?|hours?|\+?\s*\d*\s*$)", header, re.IGNORECASE)
        hours = int(hours_m.group(1)) if hours_m and 3 <= int(hours_m.group(1)) <= 20 else 9

        unit_title = re.sub(r"^UNIT\s+(?:I{1,3}|IV|V|VI|[1-6])\s*[:\-–.]?\s*", "", header, flags=re.IGNORECASE)
        unit_title = re.sub(r"\b\d{1,2}\s*(?:hrs?|hours?)\b", "", unit_title, flags=re.IGNORECASE).strip(" -–:.")
        if not unit_title:
            unit_title = f"Module {unit_number}"

        # Split body into topics by dashes, semicolons, periods, or newlines
        raw_topics = re.split(r"\s*[\n;–•]\s*|\s+-\s+|\.\s+", body)
        topics = []
        for rt in raw_topics:
            cleaned = re.sub(r"\s+", " ", rt).strip(" ,.;:-•")
            if 4 <= len(cleaned) <= 180:
                topics.append(
                    {
                        "title": cleaned[:110],
                        "content_overview": f"Core syllabus topic covering {cleaned[:140]}.",
                        "difficulty": "Medium",
                    }
                )
        units.append(
            {
                "unit_number": unit_number,
                "title": unit_title[:160],
                "hours": hours,
                "summary": f"Covers {len(topics)} topics under {unit_title}.",
                "topics": topics[:12] if topics else [
                    {
                        "title": unit_title[:100],
                        "content_overview": body[:240] or f"Introduction to {unit_title}.",
                        "difficulty": "Medium",
                    }
                ],
            }
        )

    # Guarantee sensible preview if uploaded PDF had sparse text
    if not units:
        summary_lines = [ln.strip() for ln in lines if len(ln.strip()) > 12][:15]
        units = [
            {
                "unit_number": 1,
                "title": "Extracted Content (Review & Organize)",
                "hours": 9,
                "summary": "Auto-grouped from uploaded PDF. Edit titles and split into Units I-V before publishing.",
                "topics": [
                    {
                        "title": s[:100],
                        "content_overview": s[:220],
                        "difficulty": "Medium",
                    }
                    for s in (summary_lines[:6] or [fallback_title])
                ],
            }
        ]

    return {
        "code": course_code,
        "title": title,
        "credits": credits,
        "objectives": objectives[:6] or [f"Understand the foundational principles of {title}."],
        "outcomes": outcomes[:6] or [f"Apply {title} concepts to solve engineering problems."],
        "units": units[:6],
    }
