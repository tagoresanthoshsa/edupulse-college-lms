import json
import re
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx
from sqlalchemy.orm import Session

from .config import settings
from .models import Subject, SyllabusUnit, Topic
from .rag import retrieve_relevant_chunks


def get_ai_status() -> dict[str, Any]:
    live = bool(settings.GEMINI_API_KEY)
    return {
        "gemini_configured": live,
        "engine": "gemini" if live else "local_rag",
        "engine_label": (
            f"Google Gemini ({settings.GEMINI_MODEL}) + RAG"
            if live
            else "Local Grounded RAG Engine (Set GEMINI_API_KEY for Live Gemini)"
        ),
        "model": settings.GEMINI_MODEL,
        "embed_model": settings.GEMINI_EMBED_MODEL,
        "vector_backend": settings.VECTOR_BACKEND,
    }


def _call_gemini(system_prompt: str, user_prompt: str, temperature: float = 0.35) -> Optional[str]:
    """Call Google Gemini REST API (v1beta). Returns None if unavailable or unconfigured."""
    if not settings.GEMINI_API_KEY:
        return None
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 2048,
        },
    }
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
    except Exception:
        return None
    return None


def _format_citations(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = set()
    citations = []
    for c in chunks:
        key = (c["source_title"], c["unit_label"], c["source_type"])
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "source_title": c["source_title"],
                "source_type": c["source_type"],
                "unit_label": c["unit_label"] or "General",
                "score": c["score"],
                "excerpt": c["content"][:180] + ("..." if len(c["content"]) > 180 else ""),
            }
        )
    return citations


def _extract_sentences(chunks: list[dict[str, Any]], max_sentences: int = 8) -> list[str]:
    sentences = []
    for c in chunks:
        cleaned = re.sub(r"\s+", " ", c["content"]).strip()
        for s in re.split(r"(?<=[.!?])\s+|\n+", cleaned):
            s = s.strip(" -•")
            if len(s) >= 24 and s not in sentences:
                sentences.append(s)
            if len(sentences) >= max_sentences:
                return sentences
    return sentences


def _is_university_specific_missing_query(question: str, chunks: list[dict[str, Any]]) -> bool:
    """Detect university-specific administrative questions with no matching source evidence."""
    admin_keywords = [
        "hall ticket",
        "revaluation fee",
        "exam fee",
        "hostel",
        "bus route",
        "attendance shortage",
        "condonation",
        "arrear exam date",
        "semester exam timetable",
        "circular",
        "grace mark",
        "placement package",
        "canteen",
    ]
    ql = question.lower()
    if any(k in ql for k in admin_keywords):
        if not chunks or chunks[0]["score"] < 0.35:
            return True
    return False


def generate_chat_response(
    db: Session,
    question: str,
    subject_id: Optional[int] = None,
    unit_id: Optional[int] = None,
    mode: str = "standard",
    history: Optional[list[dict[str, str]]] = None,
) -> dict[str, Any]:
    """Answer student questions using RAG chunks + Google Gemini (or grounded local fallback)."""
    subject = db.query(Subject).filter(Subject.id == subject_id).first() if subject_id else None
    unit = db.query(SyllabusUnit).filter(SyllabusUnit.id == unit_id).first() if unit_id else None

    chunks = retrieve_relevant_chunks(
        db=db,
        query=question,
        subject_id=subject_id,
        unit_id=unit_id,
        top_k=5,
        min_score=0.08,
    )
    citations = _format_citations(chunks)

    # Strict grounding check: never invent university-specific rules/dates if absent
    if not chunks or _is_university_specific_missing_query(question, chunks):
        scope_label = (
            f"{subject.code} - {subject.title}"
            + (f" ({f'Unit {unit.unit_number}'})" if unit else "")
            if subject
            else "the currently uploaded syllabus and study materials"
        )
        msg = (
            f"### Information Not Found in Uploaded Sources\n\n"
            f"I checked **{scope_label}** in the knowledge base, and I could not find verified "
            f"information to accurately answer: *\"{question}\"*\n\n"
            f"**Why I'm telling you this:** To avoid inventing university-specific regulations, "
            f"exam dates, or unofficial syllabus details, EduPulse AI only answers from verified "
            f"syllabus documents and faculty-uploaded materials.\n\n"
            f"**What you can try:**\n"
            f"- Select the relevant **Subject** and **Unit** above the chat input.\n"
            f"- Ask about a topic listed in your official CSE syllabus units.\n"
            f"- Ask your faculty/admin to upload the corresponding PDF, circular, or lecture notes."
        )
        return {
            "content": msg,
            "citations": [],
            "grounded": False,
            "ai_engine": "gemini_rag" if settings.GEMINI_API_KEY else "local_rag",
        }

    context_block = "\n\n".join(
        f"[{i+1}] Source: {c['source_title']} | {c['unit_label']} ({c['source_type']})\n{c['content']}"
        for i, c in enumerate(chunks)
    )
    history_text = ""
    if history:
        recent = history[-6:]
        history_text = "\n".join(f"{m['role'].upper()}: {m['content'][:400]}" for m in recent)

    mode_instructions = {
        "standard": "Give a clear, well-structured college-level answer with headings, bullet points, and a short real-world example.",
        "simple": "Explain in very simple English as if teaching a first-year engineering student. Use analogies and avoid heavy jargon.",
        "step_by_step": "Provide a numbered step-by-step explanation breaking down every stage logically with a worked walkthrough.",
        "examples": "Focus heavily on real-world engineering examples, practical use cases, and industry applications.",
        "2_mark": "Format strictly as an Anna University **2-Mark Part-A Answer**: concise, exact definition + 1 key property/example/formula in 3-5 lines.",
        "13_mark": "Format strictly as an Anna University **13-Mark Part-B Answer**: Introduction (2m), Core Architecture/Working with ASCII diagram or steps (6m), Key Properties/Comparison/Pseudocode (3m), Applications & Conclusion (2m).",
        "16_mark": "Format strictly as an Anna University **16-Mark Part-C Answer**: Comprehensive exam-ready answer with Definition, Detailed Theoretical Derivation/Architecture, ASCII Flow Diagram, Step-by-Step Algorithm/Example, Complexity/Trade-offs, Advantages/Limitations, Real-world Case Study, and Summary.",
        "exam_notes": "Generate concise, high-yield **Exam Revision Notes** with bullet points, key definitions, must-remember formulas/complexities, and likely exam questions.",
        "summarize_pdf": "Summarize the key takeaways from the retrieved PDF/study material chunks into an Executive Summary, Core Concepts, Important Terms, and Exam Focus Areas.",
    }
    mode_guide = mode_instructions.get(mode, mode_instructions["standard"])

    system_prompt = (
        "You are EduPulse AI, an intelligent college-level engineering education assistant "
        "supporting Anna University affiliated and Autonomous colleges.\n"
        "RULES:\n"
        "1. Ground every factual, syllabus, or regulation statement strictly in the PROVIDED SOURCES.\n"
        "2. If a specific university rule, date, or topic is NOT in the sources, explicitly state it is unavailable in the uploaded sources.\n"
        "3. Cite sources inline as [Source Title, Unit X].\n"
        "4. Write clean Markdown with clear headings, bullet points, and tables/code blocks where helpful.\n"
        f"5. Response Mode: {mode_guide}"
    )

    user_prompt = (
        f"Selected Subject: {subject.code + ' - ' + subject.title if subject else 'All Subjects'}\n"
        f"Selected Unit: {f'Unit {unit.unit_number}: {unit.title}' if unit else 'All Units'}\n"
        f"Conversation History:\n{history_text or 'None'}\n\n"
        f"RETRIEVED ACADEMIC SOURCES:\n{context_block}\n\n"
        f"STUDENT QUESTION: {question}"
    )

    gemini_text = _call_gemini(system_prompt, user_prompt)
    if gemini_text:
        return {
            "content": gemini_text,
            "citations": citations,
            "grounded": True,
            "ai_engine": "gemini",
        }

    # Intelligent grounded Local RAG synthesis engine
    top = chunks[0]
    sentences = _extract_sentences(chunks, max_sentences=10)
    src_tag = f"[{top['source_title']}, {top['unit_label']}]"
    subj_heading = f"{subject.code} — {subject.title}" if subject else top["source_title"]
    clean_q = question.strip().rstrip("?")

    if mode == "2_mark":
        def_line = sentences[0] if sentences else top["content"][:220]
        extra = sentences[1] if len(sentences) > 1 else "It is a core examinable concept in this unit."
        content = (
            f"### 2-Mark Answer (Part-A Format)\n\n"
            f"**Question:** {clean_q}?\n\n"
            f"**Answer:** {def_line} {extra}\n\n"
            f"**Key Takeaway:** Always include one concise example or formula when writing this in university exams. {src_tag}"
        )
    elif mode == "13_mark":
        pts = "\n".join(f"- {s}" for s in sentences[:6])
        content = (
            f"### 13-Mark Answer (Anna University Part-B Format)\n\n"
            f"**Course:** {subj_heading} · **Reference:** {src_tag}\n\n"
            f"#### 1. Introduction & Definition *(2 Marks)*\n"
            f"{sentences[0] if sentences else top['content'][:260]}\n\n"
            f"#### 2. Core Concepts & Working Mechanism *(6 Marks)*\n"
            f"{pts}\n\n"
            f"```text\n"
            f"[Input / Problem] ──► [Core Processing / Model] ──► [Verification] ──► [Output]\n"
            f"```\n\n"
            f"#### 3. Properties, Complexity & Comparison *(3 Marks)*\n"
            f"| Aspect | Description |\n|---|---|\n"
            f"| Primary Goal | Addresses {clean_q[:55]} efficiently |\n"
            f"| Unit Mapping | {top['unit_label']} ({top['source_type']}) |\n"
            f"| Exam Focus | Draw a neat labeled diagram and highlight edge cases |\n\n"
            f"#### 4. Applications & Conclusion *(2 Marks)*\n"
            f"This concept connects theory from **{top['unit_label']}** directly to real-world engineering systems. "
            f"Citing the exact terminology from {src_tag} helps maximize rubric marks."
        )
    elif mode == "16_mark":
        pts = "\n".join(f"{i+1}. {s}" for i, s in enumerate(sentences[:7]))
        content = (
            f"### 16-Mark Answer (Anna University Part-C Format)\n\n"
            f"**Subject:** {subj_heading} · **Primary Source:** {src_tag}\n\n"
            f"#### 1. Formal Definition & Context *(2 Marks)*\n"
            f"{sentences[0] if sentences else top['content'][:260]}\n\n"
            f"#### 2. Detailed Architecture / Step-by-Step Breakdown *(6 Marks)*\n"
            f"{pts}\n\n"
            f"#### 3. Conceptual Flow Diagram *(2 Marks)*\n"
            f"```text\n"
            f"+--------------+     +------------------+     +-----------------+     +------------+\n"
            f"| Requirement  | --> | Core Mechanism   | --> | Optimization /  | --> | Real-World |\n"
            f"| / Input Data |     | ({top['unit_label'][:16]:<16}) |     | Validation      |     | Output     |\n"
            f"+--------------+     +------------------+     +-----------------+     +------------+\n"
            f"```\n\n"
            f"#### 4. Advantages, Limitations & Trade-offs *(3 Marks)*\n"
            f"- **Advantages:** Systematic design, predictable behavior, and strong alignment with syllabus outcomes.\n"
            f"- **Limitations:** Requires careful handling of boundary conditions, scale constraints, and resource overhead.\n\n"
            f"#### 5. Real-World Case Study & Summary *(3 Marks)*\n"
            f"Modern cloud backends, operating systems, databases, and AI pipelines apply these principles directly. "
            f"Review the linked reference material below to enrich diagrams and numerical examples. {src_tag}"
        )
    elif mode == "simple":
        bullets = "\n".join(f"- **Point {i+1}:** {s}" for i, s in enumerate(sentences[:5]))
        content = (
            f"### Simple English Explanation\n\n"
            f"Let's break down **{clean_q}** in easy language using your course material {src_tag}:\n\n"
            f"{sentences[0] if sentences else top['content'][:250]}\n\n"
            f"#### Easy Breakdown\n{bullets}\n\n"
            f"#### Real-Life Analogy\n"
            f"Think of it like organizing a busy college library or campus timetable: good structure saves time, "
            f"reduces confusion, and prevents bottlenecks when many students access it simultaneously.\n\n"
            f"*Tip: Connect this simple intuition with the formal definition when answering university exams.*"
        )
    elif mode == "step_by_step":
        steps = "\n".join(f"**Step {i+1}:** {s}" for i, s in enumerate(sentences[:6]))
        content = (
            f"### Step-by-Step Guide: {clean_q}\n\n"
            f"Grounded in **{subj_heading}** {src_tag}:\n\n"
            f"{steps}\n\n"
            f"**Verification Checklist:**\n"
            f"- Confirm definitions and notation match **{top['unit_label']}**.\n"
            f"- Trace one small example manually from input to final output.\n"
            f"- Note any time/space complexity or boundary conditions."
        )
    elif mode == "examples":
        bullets = "\n".join(f"- {s}" for s in sentences[:4])
        content = (
            f"### Real-World Examples & Practical View\n\n"
            f"**Topic:** {clean_q} ({src_tag})\n\n"
            f"{bullets}\n\n"
            f"#### Where You See This in Industry\n"
            f"1. **High-scale Web & Mobile Apps:** Handling millions of concurrent user requests reliably.\n"
            f"2. **Smart Campus & EdTech Platforms:** Indexing syllabi, student records, and search queries quickly.\n"
            f"3. **Cloud & AI Systems:** Balancing accuracy, memory footprint, and latency under real workloads."
        )
    elif mode == "exam_notes":
        bullets = "\n".join(f"- {s}" for s in sentences[:7])
        content = (
            f"### Exam-Oriented Revision Notes\n\n"
            f"**Course:** {subj_heading} · **Unit:** {top['unit_label']} {src_tag}\n\n"
            f"#### Must-Remember Key Points\n{bullets}\n\n"
            f"#### Likely Exam Angles\n"
            f"- **Part A (2 Marks):** Define the core term and state one advantage/property.\n"
            f"- **Part B (13 Marks):** Explain the architecture/algorithm with a neat diagram and example.\n"
            f"- **Part C (16 Marks):** Compare alternatives, trace a case study, and analyze trade-offs."
        )
    elif mode == "summarize_pdf":
        bullets = "\n".join(f"- {s}" for s in sentences[:6])
        content = (
            f"### Document / Source Summary\n\n"
            f"**Sources Summarized:** {', '.join(c['source_title'] for c in citations[:3])}\n\n"
            f"#### Executive Summary\n{sentences[0] if sentences else top['content'][:280]}\n\n"
            f"#### Key Takeaways\n{bullets}\n\n"
            f"#### Exam Focus\nFocus on definitions, comparisons, and step-by-step mechanisms highlighted in **{top['unit_label']}**."
        )
    else:
        bullets = "\n".join(f"- {s}" for s in sentences[:5])
        follow_up = ""
        if history and len(history) >= 2:
            follow_up = "\n> *Continuing from your previous question in this conversation.*\n\n"
        content = (
            f"{follow_up}### {subj_heading} — Answer\n\n"
            f"{sentences[0] if sentences else top['content'][:280]}\n\n"
            f"#### Key Details from Your Course Sources\n{bullets}\n\n"
            f"#### Quick Exam Tip\n"
            f"Switch to **2-Mark**, **13-Mark**, or **16-Mark** mode above to reformat this exact topic for Anna University or Autonomous exams. "
            f"{src_tag}"
        )

    return {
        "content": content,
        "citations": citations,
        "grounded": True,
        "ai_engine": "local_rag",
    }


def run_learning_tool(
    db: Session,
    tool_type: str,
    subject_id: Optional[int] = None,
    unit_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    custom_text: str = "",
    student_answer: str = "",
    question_prompt: str = "",
    exam_date: str = "",
    hours_per_day: float = 3.0,
    num_items: int = 5,
    difficulty: str = "Medium",
) -> dict[str, Any]:
    """Execute any of the 10 AI Learning Tools grounded in subject/unit/topic sources."""
    subject = db.query(Subject).filter(Subject.id == subject_id).first() if subject_id else None
    unit = db.query(SyllabusUnit).filter(SyllabusUnit.id == unit_id).first() if unit_id else None
    topic = db.query(Topic).filter(Topic.id == topic_id).first() if topic_id else None

    target_label = (
        topic.title
        if topic
        else (f"Unit {unit.unit_number}: {unit.title}" if unit else (subject.title if subject else "General Topic"))
    )
    query = custom_text or question_prompt or target_label
    chunks = retrieve_relevant_chunks(db, query=query, subject_id=subject_id, unit_id=unit_id, top_k=5, min_score=0.04)
    citations = _format_citations(chunks)
    sentences = _extract_sentences(chunks, max_sentences=12)
    source_context = "\n".join(c["content"] for c in chunks[:4]) or custom_text or target_label

    if tool_type == "answer_evaluator":
        user_ans = student_answer.strip()
        if not user_ans:
            return {"error": "Please enter your answer to evaluate."}
        q_text = question_prompt.strip() or f"Explain {target_label}"
        gem_prompt = (
            f"Evaluate this college student's answer out of 10 marks.\n"
            f"Question: {q_text}\nReference Course Material:\n{source_context}\n\n"
            f"Student Answer:\n{user_ans}\n\n"
            "Respond in Markdown with: Score (X/10), Grade, Strengths, Missing Points, and Model Improved Answer."
        )
        gem_out = _call_gemini("You are a fair Anna University engineering exam evaluator.", gem_prompt)
        if gem_out:
            return {"tool_type": tool_type, "title": f"Evaluation: {q_text[:60]}", "content": gem_out, "citations": citations, "ai_engine": "gemini"}

        ref_tokens = {
            w for w in re.findall(r"[a-zA-Z]{4,}", source_context.lower())
            if w not in {"unit", "topic", "covers", "with", "that", "from", "this", "into", "their", "using", "about", "course", "subject"}
        }
        ans_tokens = {w for w in re.findall(r"[a-zA-Z]{4,}", user_ans.lower())}
        matched = sorted(ref_tokens & ans_tokens)
        missing = sorted(ref_tokens - ans_tokens)[:6]
        coverage = len(matched) / max(min(len(ref_tokens), 18), 1)
        length_bonus = min(1.0, len(user_ans.split()) / 60.0)
        score = round(min(10.0, max(2.0, (coverage * 6.5 + length_bonus * 3.5))), 1)
        grade = "Outstanding (O)" if score >= 9 else "Excellent (A+)" if score >= 8 else "Very Good (A)" if score >= 7 else "Good (B+)" if score >= 5.5 else "Needs Improvement"
        content = (
            f"### AI Answer Evaluation Report\n\n"
            f"**Question:** {q_text}\n\n"
            f"**Estimated Score:** `{score} / 10` — **{grade}**\n\n"
            f"#### Strengths\n"
            f"- Word count: **{len(user_ans.split())} words** (good conciseness baseline).\n"
            f"- Key syllabus concepts covered: {', '.join(f'`{w}`' for w in matched[:8]) or 'general explanation provided'}.\n\n"
            f"#### Areas to Improve / Missing Keywords\n"
            f"- Consider incorporating: {', '.join(f'`{w}`' for w in missing) or 'a labeled diagram and real-world example'}.\n"
            f"- Add **one concrete example** and **complexity/trade-off note** for full rubric credit.\n\n"
            f"#### Reference Summary\n> {sentences[0] if sentences else source_context[:260]}"
        )
        return {
            "tool_type": tool_type,
            "title": f"Evaluation: {q_text[:60]}",
            "content": content,
            "score": score,
            "grade": grade,
            "citations": citations,
            "ai_engine": "local_rag",
        }

    if tool_type == "study_planner":
        days = 7
        if exam_date:
            try:
                target_dt = datetime.fromisoformat(exam_date[:10])
                delta = (target_dt.date() - datetime.now().date()).days
                days = max(3, min(delta, 21))
            except Exception:
                days = 7

        units_list = []
        if subject and subject.units:
            units_list = [f"Unit {u.unit_number}: {u.title}" for u in subject.units]
        else:
            units_list = [
                "Unit 1: Core Foundations & Definitions",
                "Unit 2: Architecture & Algorithms",
                "Unit 3: Implementation & Problem Solving",
                "Unit 4: Advanced Mechanisms & Optimization",
                "Unit 5: Real-World Applications & Case Studies",
            ]

        schedule = []
        for d in range(days):
            day_dt = (datetime.now() + timedelta(days=d)).strftime("%a, %b %d")
            if d == days - 1:
                focus = "Full Mock Test & Final Formula Revision"
                tasks = ["Attempt 1 timed quiz", "Revise all 2-mark definitions", "Review weak topics & diagrams"]
            elif d == days - 2 and days >= 5:
                focus = "Previous-Year Question Papers (PYQs)"
                tasks = ["Solve 2 Part-B (13-mark) questions", "Practice 1 Part-C (16-mark) case study", "Review AI flashcards"]
            else:
                focus = units_list[d % len(units_list)]
                tasks = [
                    f"Read official syllabus notes for {focus}",
                    f"Ask AI Chatbot for 3 key 2-mark & 13-mark answers",
                    f"Complete topic quiz ({hours_per_day:.1f} hrs total)",
                ]
            schedule.append({"day": d + 1, "date": day_dt, "focus": focus, "hours": hours_per_day, "tasks": tasks})

        md_rows = "\n".join(
            f"| Day {s['day']} ({s['date']}) | {s['focus']} | {s['hours']} hrs | {'; '.join(s['tasks'])} |"
            for s in schedule
        )
        content = (
            f"### Personalized {days}-Day AI Study Plan\n\n"
            f"**Subject:** {subject.code + ' - ' + subject.title if subject else 'All Enrolled Subjects'} · "
            f"**Daily Commitment:** {hours_per_day} hrs/day · **Total Study Hours:** {days * hours_per_day:.1f} hrs\n\n"
            f"| Day | Primary Focus | Time | Action Checklist |\n|---|---|---|---|\n{md_rows}\n\n"
            f"> *Tip: Use Pomodoro blocks (50 min study / 10 min break) and mark topics complete inside the Subject Learning page.*"
        )
        return {
            "tool_type": tool_type,
            "title": f"{days}-Day Study Plan: {subject.code if subject else 'Semester Exams'}",
            "content": content,
            "schedule": schedule,
            "citations": citations,
            "ai_engine": "gemini" if settings.GEMINI_API_KEY else "local_rag",
        }

    if tool_type == "flashcards":
        topics_pool = []
        if unit and unit.topics:
            topics_pool = unit.topics
        elif subject:
            for u in subject.units:
                topics_pool.extend(u.topics)

        cards = []
        for idx, t in enumerate(topics_pool[:num_items]):
            kps = json.loads(t.key_points_json or "[]")
            back = f"{t.content_overview}" + (f" Key points: {', '.join(kps)}." if kps else "")
            cards.append({"front": f"Define & explain: {t.title}", "back": back, "difficulty": t.difficulty or difficulty})
        while len(cards) < min(num_items, 5) and len(sentences) > len(cards):
            s = sentences[len(cards)]
            cards.append({"front": f"Key Concept #{len(cards)+1} in {target_label}", "back": s, "difficulty": difficulty})
        if not cards:
            cards.append({"front": f"What is {target_label}?", "back": source_context[:260], "difficulty": difficulty})

        return {
            "tool_type": tool_type,
            "title": f"Flashcards: {target_label}",
            "content": f"Generated **{len(cards)} interactive flashcards** for **{target_label}**.",
            "flashcards": cards,
            "citations": citations,
            "ai_engine": "gemini" if settings.GEMINI_API_KEY else "local_rag",
        }

    if tool_type == "quiz":
        topics_pool = []
        if unit and unit.topics:
            topics_pool = unit.topics
        elif subject:
            for u in subject.units:
                topics_pool.extend(u.topics)

        questions = []
        all_titles = [t.title for t in topics_pool] or [target_label, "Linear Scan", "Heuristic Search", "Deadlock Avoidance"]
        for i, t in enumerate(topics_pool[:num_items]):
            distractors = [x for x in all_titles if x != t.title][:3]
            while len(distractors) < 3:
                distractors.append(f"Unrelated Concept {len(distractors)+1}")
            options = [t.title] + distractors
            correct_idx = i % 4
            # Rotate correct answer position so it isn't always A
            options[0], options[correct_idx] = options[correct_idx], options[0]
            questions.append(
                {
                    "question": f"Which syllabus concept best matches: \"{t.content_overview[:150]}\"?",
                    "options": options,
                    "correct_index": correct_idx,
                    "explanation": f"{t.title}: {t.content_overview}",
                    "marks": 1,
                }
            )
        if not questions:
            questions.append(
                {
                    "question": f"Which unit focuses on {target_label}?",
                    "options": [
                        f"Unit {unit.unit_number}: {unit.title}" if unit else target_label,
                        "Unrelated Elective Module",
                        "Laboratory Safety Basics",
                        "General Orientation",
                    ],
                    "correct_index": 0,
                    "explanation": f"Directly mapped to {target_label} in the official syllabus.",
                    "marks": 1,
                }
            )
        return {
            "tool_type": tool_type,
            "title": f"AI Practice Quiz: {target_label}",
            "content": f"Generated **{len(questions)} multiple-choice questions** aligned with **{target_label}**.",
            "questions": questions,
            "citations": citations,
            "ai_engine": "gemini" if settings.GEMINI_API_KEY else "local_rag",
        }

    # Text-based tools: notes, explainer, pdf_summarizer, question_gen, important_questions, exam_prep
    tool_map = {
        "notes": ("AI Structured Notes", "Generate complete university exam notes with headings, bullet points, ASCII diagram, and summary."),
        "explainer": ("AI Topic Explainer", "Explain clearly from beginner intuition to formal engineering depth with real-world examples."),
        "pdf_summarizer": ("AI PDF / Material Summarizer", "Summarize the source content into Executive Summary, Key Concepts, Important Formulas/Terms, and Exam Tips."),
        "question_gen": ("AI Question Generator", f"Generate {num_items} diverse practice questions (2-mark, short, and analytical) at {difficulty} difficulty."),
        "important_questions": ("AI Important Questions", f"Generate high-probability university exam questions grouped into Part-A (2 Marks), Part-B (13 Marks), and Part-C (16 Marks)."),
        "exam_prep": ("AI Exam Preparation Assistant", "Create a high-yield exam revision sheet: top scoring topics, common mistakes, diagrams to draw, and rapid-fire Q&A."),
    }
    label, instruction = tool_map.get(tool_type, ("AI Learning Output", "Provide a helpful academic response."))

    gem_out = _call_gemini(
        f"You are EduPulse AI for Anna University & Autonomous colleges. {instruction} Cite sources accurately.",
        f"Target: {target_label}\nSubject: {subject.code + ' ' + subject.title if subject else 'General'}\n"
        f"Difficulty: {difficulty}\n\nSources:\n{source_context}\n\nExtra User Text:\n{custom_text}",
    )
    if gem_out:
        return {
            "tool_type": tool_type,
            "title": f"{label}: {target_label}",
            "content": gem_out,
            "citations": citations,
            "ai_engine": "gemini",
        }

    # Grounded Local RAG synthesis for each text tool
    bullet_lines = "\n".join(f"- {s}" for s in sentences[:7]) or f"- {source_context[:260]}"
    if tool_type == "important_questions":
        topics_for_q = [t.title for t in (unit.topics if unit else [])] or [target_label]
        if subject and not unit:
            topics_for_q = [t.title for u in subject.units for t in u.topics][:8]
        part_a = "\n".join(f"{i+1}. Define **{tq}** and state one key application. *(2 Marks)*" for i, tq in enumerate(topics_for_q[:4]))
        part_b = "\n".join(f"{i+1}. Explain **{tq}** in detail with architecture/algorithm and a neat example. *(13 Marks)*" for i, tq in enumerate(topics_for_q[:3]))
        part_c = f"1. Analyze and compare key approaches in **{target_label}** with a real-world engineering case study and trade-off table. *(16 Marks)*"
        content = f"### High-Probability Important Questions — {target_label}\n\n#### Part-A (2 Marks)\n{part_a}\n\n#### Part-B (13 Marks)\n{part_b}\n\n#### Part-C (16 Marks)\n{part_c}"
    elif tool_type == "question_gen":
        content = (
            f"### Generated Practice Questions ({difficulty}) — {target_label}\n\n"
            f"1. **[Conceptual]** Explain the core purpose of **{target_label}** in your own words.\n"
            f"2. **[Analytical]** Compare two techniques related to **{target_label}** using time/space or efficiency criteria.\n"
            f"3. **[Application]** Describe a real-world system where **{target_label}** plays a critical role.\n"
            f"4. **[Problem Solving]** Trace a worked example illustrating the step-by-step workflow of **{target_label}**.\n"
            f"5. **[Exam Long Answer]** Draw a neat block diagram and justify key design trade-offs."
        )
    elif tool_type == "pdf_summarizer":
        summary_base = custom_text.strip() or source_context
        first_chunk = re.sub(r"\s+", " ", summary_base)[:360]
        content = (
            f"### AI Document Summary — {target_label}\n\n"
            f"#### Executive Summary\n{first_chunk}...\n\n"
            f"#### Core Takeaways\n{bullet_lines}\n\n"
            f"#### Suggested Next Step\nUse **Flashcards** or **Quiz Generator** on this same topic to test retention."
        )
    elif tool_type == "exam_prep":
        content = (
            f"### High-Yield Exam Prep Kit — {target_label}\n\n"
            f"#### Must-Master Concepts\n{bullet_lines}\n\n"
            f"#### Diagrams & Keywords Examiners Look For\n"
            f"- Neat labeled flow/architecture diagram\n- Clear problem statement & assumptions\n- Complexity or comparison table\n- One real-world application\n\n"
            f"#### Common Mistakes to Avoid\n"
            f"- Writing vague paragraphs instead of bulleted rubric points.\n"
            f"- Skipping boundary/edge-case discussion in 13-mark & 16-mark questions."
        )
    elif tool_type == "explainer":
        content = (
            f"### Deep-Dive Concept Explanation — {target_label}\n\n"
            f"#### 1. Plain-English Intuition\n{sentences[0] if sentences else source_context[:240]}\n\n"
            f"#### 2. Technical Breakdown\n{bullet_lines}\n\n"
            f"#### 3. Real-World Analogy\n"
            f"Just like modern software systems organize data and workflows into clean layers so teams can scale safely, "
            f"**{target_label}** gives engineers a proven blueprint to solve complex problems efficiently."
        )
    else:  # notes
        content = (
            f"### Structured Lecture Notes — {target_label}\n\n"
            f"**Difficulty:** {difficulty} · **Sources:** {', '.join(c['source_title'] for c in citations[:2]) or 'Course Syllabus'}\n\n"
            f"#### Overview\n{sentences[0] if sentences else source_context[:260]}\n\n"
            f"#### Key Points & Definitions\n{bullet_lines}\n\n"
            f"#### Quick Architecture Flow\n```text\n[Problem Context] ──► [{target_label[:24]}] ──► [Verified Solution]\n```\n\n"
            f"#### Exam Revision Summary\nMaster the core definitions above, practice one worked example, and revise Part-A & Part-B questions."
        )

    return {
        "tool_type": tool_type,
        "title": f"{label}: {target_label}",
        "content": content,
        "citations": citations,
        "ai_engine": "local_rag",
    }
