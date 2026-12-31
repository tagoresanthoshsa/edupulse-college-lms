# EduPulse AI — Smart College Learning Management System (LMS)

An AI-powered, full-stack **College Learning Management System (LMS)** integrated with an **intelligent RAG-grounded education chatbot**, built to support both **Anna University Affiliated Colleges** and **Autonomous Colleges**.

## Key Features

- **Role-Based Access Control (RBAC):** Dedicated **Student**, **Faculty**, and **Admin** portals secured with salted `scrypt` password hashing and JWT tokens.
- **8 Full CSE Demonstration Subjects (5 Units each):**
  - `CS3301` Data Structures
  - `CS3492` Database Management Systems
  - `CS3451` Operating Systems
  - `CS3591` Computer Networks
  - `CS3401` Design and Analysis of Algorithms
  - `CS3551` Software Engineering
  - `CS3491` Artificial Intelligence
  - `CS3493` Machine Learning
  - Plus Autonomous electives: `24CS401` Modern Data Structures & Competitive Coding, `24CS501` Applied Machine Learning & Generative AI.
- **Intelligent AI Education Chatbot (Hybrid RAG + Google Gemini):**
  - Modes: *Standard*, *Simple English*, *Step-by-Step*, *Real-World Examples*, *2-Mark (Part-A)*, *13-Mark (Part-B)*, *16-Mark (Part-C)*, *Exam Notes*, and *PDF Summary*.
  - Cites verified syllabus units & uploaded faculty documents inline.
  - Strictly reports when university-specific information is unavailable in uploaded sources instead of hallucinating.
- **10 AI Learning Tools Suite:** Notes Generator, Topic Explainer, PDF Summarizer, Question Generator, Important Questions Generator, Interactive 3D Flashcards, AI Quiz Generator (save & launch!), Exam Prep Assistant, Study Planner, and Answer Evaluator (10-mark rubric grading).
- **Syllabus PDF Auto-Extraction & Verification:** Upload PDF/DOCX/TXT (or paste text) to automatically extract course code, title, objectives, COs, units, and topics into an editable draft requiring Admin verification before publishing and RAG indexing.
- **5 Switchable UI Themes:**
  1. Modern Light
  2. Dark Mode
  3. Academic (University Navy & Ivory)
  4. Glassmorphism
  5. Minimal

## Quick Start

### 1. Run Backend (FastAPI + SQLite + Hybrid Vector RAG)
```powershell
.\start_backend.ps1
```

*(Optional)* Enable live **Google Gemini LLM & Embeddings** by copying `backend/.env.example` to `backend/.env` and adding:
```env
GEMINI_API_KEY=your_google_gemini_api_key
```
Without a key, EduPulse AI runs its built-in **Local Grounded RAG Synthesis Engine** using the exact same retrieved syllabus & document chunks.

### 2. Run Frontend (React + Vite + Tailwind CSS + Recharts)
```powershell
.\start_frontend.ps1
```

## Architecture Notes
- **Database:** SQLite via SQLAlchemy ORM (`backend/college_lms.db`) with seamless swap to PostgreSQL + `pgvector` via `DATABASE_URL` in `backend/.env`.
- **Vector Retrieval:** Hybrid TF-IDF cosine + Gemini `text-embedding-004` cosine similarity over `document_chunks` (`VECTOR_BACKEND` configurable for `faiss` / `pgvector` in production).
- **File Support:** PDF, DOCX, PPTX, TXT/MD, and image uploads with automatic text extraction and chunk indexing.
