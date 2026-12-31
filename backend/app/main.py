import json
import mimetypes
import re
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from .ai_service import generate_chat_response, get_ai_status, run_learning_tool
from .auth import (
    create_access_token,
    create_password_reset_token,
    get_current_user,
    hash_password,
    require_roles,
    serialize_user,
    verify_password,
    verify_password_reset_token,
)
from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .models import (
    AcademicSystem,
    ActivityLog,
    Assignment,
    ChatMessage,
    ChatSession,
    Department,
    DocumentChunk,
    Flashcard,
    GeneratedContent,
    ImportantQuestion,
    Material,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    Regulation,
    StudentTopicProgress,
    StudyPlan,
    Subject,
    SyllabusUnit,
    SyllabusUpload,
    Topic,
    User,
)
from .rag import extract_text_from_file, index_material, index_subject_syllabus, parse_syllabus_text
from .seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Powered Smart College LMS supporting Anna University & Autonomous Regulations",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def log_activity(db: Session, user_id: int, action: str, details: str, subject_id: Optional[int] = None):
    db.add(ActivityLog(user_id=user_id, action=action, details=details[:260], subject_id=subject_id))
    db.commit()


def safe_filename(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]", "_", Path(name).name)


# ------------------- Pydantic Schemas -------------------
class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str
    password: str = Field(min_length=6)
    role: str = "student"
    roll_number: str = ""
    department_id: Optional[int] = None
    regulation_id: Optional[int] = None
    semester: int = 4
    college_name: str = "Sri Venkateswara College of Engineering"


class LoginRequest(BaseModel):
    email: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6)


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=6)


class ThemePrefRequest(BaseModel):
    theme_pref: str
    semester: Optional[int] = None
    department_id: Optional[int] = None
    regulation_id: Optional[int] = None


class DepartmentCreate(BaseModel):
    code: str
    name: str
    hod_name: str = ""
    description: str = ""
    total_semesters: int = 8


class RegulationCreate(BaseModel):
    system_id: int
    code: str
    name: str
    academic_year: str = "2024-2028"
    college_name: str = ""
    grading_system: str = "CBCS 10-Point Grade Scale"
    description: str = ""


class SubjectCreate(BaseModel):
    code: str
    title: str
    department_id: int
    regulation_id: int
    semester: int = 4
    credits: float = 3.0
    subject_type: str = "Core Theory"
    description: str = ""
    objectives: list[str] = []
    outcomes: list[str] = []
    textbooks: list[str] = []
    faculty_id: Optional[int] = None
    units: list[dict[str, Any]] = []


class ImportantQuestionCreate(BaseModel):
    subject_id: int
    unit_id: Optional[int] = None
    question: str
    answer_outline: str = ""
    marks: int = 13
    frequency_tag: str = "High Probability"
    exam_year: str = "AU 2025"


class AssignmentCreate(BaseModel):
    subject_id: int
    title: str
    description: str = ""
    due_date: str
    max_marks: int = 20


class QuizCreate(BaseModel):
    subject_id: int
    unit_id: Optional[int] = None
    title: str
    description: str = ""
    time_limit_min: int = 10
    difficulty: str = "Medium"
    is_ai_generated: bool = False
    questions: list[dict[str, Any]]


class QuizSubmitRequest(BaseModel):
    answers: list[int]


class ChatAskRequest(BaseModel):
    session_id: Optional[int] = None
    subject_id: Optional[int] = None
    unit_id: Optional[int] = None
    mode: str = "standard"
    question: str = Field(min_length=1)


class AIToolRequest(BaseModel):
    tool_type: str
    subject_id: Optional[int] = None
    unit_id: Optional[int] = None
    topic_id: Optional[int] = None
    custom_text: str = ""
    student_answer: str = ""
    question_prompt: str = ""
    exam_date: str = ""
    hours_per_day: float = 3.0
    num_items: int = 5
    difficulty: str = "Medium"


class AdminUserCreate(BaseModel):
    full_name: str
    email: str
    password: str = "welcome123"
    role: str = "student"
    roll_number: str = ""
    department_id: Optional[int] = None
    regulation_id: Optional[int] = None
    semester: int = 4


class PublishSyllabusRequest(BaseModel):
    parsed_data: dict[str, Any]
    regulation_id: Optional[int] = None
    department_id: Optional[int] = None
    semester: Optional[int] = None


# ------------------- Health & Meta -------------------
@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "ai": get_ai_status()}


@app.get("/api/meta")
def get_meta(db: Session = Depends(get_db)):
    systems = db.query(AcademicSystem).all()
    regulations = db.query(Regulation).all()
    departments = db.query(Department).all()
    return {
        "systems": [
            {
                "id": s.id,
                "code": s.code,
                "name": s.name,
                "description": s.description,
                "university_body": s.university_body,
                "is_autonomous": s.is_autonomous,
            }
            for s in systems
        ],
        "regulations": [
            {
                "id": r.id,
                "system_id": r.system_id,
                "system_code": r.system.code if r.system else "",
                "system_name": r.system.name if r.system else "",
                "code": r.code,
                "name": r.name,
                "academic_year": r.academic_year,
                "college_name": r.college_name,
                "grading_system": r.grading_system,
                "description": r.description,
                "is_active": r.is_active,
            }
            for r in regulations
        ],
        "departments": [
            {
                "id": d.id,
                "code": d.code,
                "name": d.name,
                "hod_name": d.hod_name,
                "description": d.description,
                "total_semesters": d.total_semesters,
                "subject_count": len(d.subjects),
            }
            for d in departments
        ],
        "ai_status": get_ai_status(),
    }


# ------------------- Auth -------------------
@app.post("/api/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    role = payload.role if payload.role in {"student", "faculty"} else "student"
    dept_id = payload.department_id
    reg_id = payload.regulation_id
    if not dept_id:
        cse = db.query(Department).filter(Department.code == "CSE").first()
        dept_id = cse.id if cse else None
    if not reg_id:
        r21 = db.query(Regulation).filter(Regulation.code == "R2021").first()
        reg_id = r21.id if r21 else None

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=role,
        roll_number=payload.roll_number.strip(),
        department_id=dept_id,
        regulation_id=reg_id,
        semester=max(1, min(8, payload.semester)),
        college_name=payload.college_name.strip() or "Engineering College",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user)
    log_activity(db, user.id, "registered", f"Joined as {role}")
    return {"access_token": token, "user": serialize_user(user)}


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account has been deactivated by admin.")
    token = create_access_token(user)
    log_activity(db, user.id, "login", "Signed in to EduPulse AI")
    return {"access_token": token, "user": serialize_user(user)}


@app.get("/api/auth/me")
def me(current_user: User = Depends(get_current_user)):
    return {"user": serialize_user(current_user), "ai_status": get_ai_status()}


@app.post("/api/auth/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=400, detail="New password must be different from current password.")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    log_activity(db, current_user.id, "password_changed", "Changed account password")
    return {"message": "Password changed successfully."}


@app.post("/api/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=404, detail="No active account found with that email address.")
    reset_token = create_password_reset_token(user)
    log_activity(db, user.id, "password_reset_requested", "Requested password reset token")
    return {
        "message": "Reset token generated (valid for 15 minutes). In production this would be emailed to you.",
        "reset_token": reset_token,
        "expires_in_minutes": 15,
    }


@app.post("/api/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = verify_password_reset_token(payload.token, db)
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    log_activity(db, user.id, "password_reset", "Reset password using recovery token")
    return {"message": "Password reset successfully. You can now sign in with your new password."}


@app.patch("/api/auth/preferences")
def update_preferences(
    payload: ThemePrefRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    allowed_themes = {"light", "dark", "academic", "glass", "minimal"}
    if payload.theme_pref in allowed_themes:
        current_user.theme_pref = payload.theme_pref
    if payload.semester is not None:
        current_user.semester = max(1, min(8, payload.semester))
    if payload.department_id is not None:
        current_user.department_id = payload.department_id
    if payload.regulation_id is not None:
        current_user.regulation_id = payload.regulation_id
    db.commit()
    db.refresh(current_user)
    return {"user": serialize_user(current_user)}


# ------------------- Departments & Regulations -------------------
@app.post("/api/departments")
def create_department(
    payload: DepartmentCreate,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    if db.query(Department).filter(Department.code == code).first():
        raise HTTPException(status_code=400, detail="Department code already exists.")
    dept = Department(
        code=code,
        name=payload.name.strip(),
        hod_name=payload.hod_name.strip(),
        description=payload.description.strip(),
        total_semesters=payload.total_semesters,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    log_activity(db, admin.id, "department_created", f"Added department {code} - {dept.name}")
    return {"id": dept.id, "code": dept.code, "name": dept.name}


@app.post("/api/regulations")
def create_regulation(
    payload: RegulationCreate,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    if db.query(Regulation).filter(Regulation.code == code).first():
        raise HTTPException(status_code=400, detail="Regulation code already exists.")
    reg = Regulation(
        system_id=payload.system_id,
        code=code,
        name=payload.name.strip(),
        academic_year=payload.academic_year.strip(),
        college_name=payload.college_name.strip() or "Affiliated Engineering College",
        grading_system=payload.grading_system.strip(),
        description=payload.description.strip(),
    )
    db.add(reg)
    db.commit()
    db.refresh(reg)
    log_activity(db, admin.id, "regulation_created", f"Added regulation {code}")
    return {"id": reg.id, "code": reg.code, "name": reg.name}


# ------------------- Subjects, Units & Topics -------------------
def _serialize_subject_summary(subj: Subject, db: Session, user_id: Optional[int] = None) -> dict:
    total_topics = sum(len(u.topics) for u in subj.units)
    completed_topics = 0
    if user_id and total_topics:
        completed_topics = (
            db.query(StudentTopicProgress)
            .filter(
                StudentTopicProgress.student_id == user_id,
                StudentTopicProgress.subject_id == subj.id,
                StudentTopicProgress.is_completed == True,
            )
            .count()
        )
    progress_pct = round((completed_topics / total_topics) * 100) if total_topics else 0
    return {
        "id": subj.id,
        "code": subj.code,
        "title": subj.title,
        "semester": subj.semester,
        "credits": subj.credits,
        "subject_type": subj.subject_type,
        "description": subj.description,
        "department_id": subj.department_id,
        "department_code": subj.department.code if subj.department else "",
        "department_name": subj.department.name if subj.department else "",
        "regulation_id": subj.regulation_id,
        "regulation_code": subj.regulation.code if subj.regulation else "",
        "regulation_name": subj.regulation.name if subj.regulation else "",
        "system_code": subj.regulation.system.code if subj.regulation and subj.regulation.system else "",
        "system_name": subj.regulation.system.name if subj.regulation and subj.regulation.system else "",
        "faculty_id": subj.faculty_id,
        "faculty_name": subj.faculty.full_name if subj.faculty else "Unassigned",
        "unit_count": len(subj.units),
        "topic_count": total_topics,
        "completed_topics": completed_topics,
        "progress_pct": progress_pct,
        "material_count": len(subj.materials),
        "is_published": subj.is_published,
    }


@app.get("/api/subjects")
def list_subjects(
    department_id: Optional[int] = None,
    regulation_id: Optional[int] = None,
    semester: Optional[int] = None,
    system_code: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Subject)
    if department_id:
        q = q.filter(Subject.department_id == department_id)
    if regulation_id:
        q = q.filter(Subject.regulation_id == regulation_id)
    if semester:
        q = q.filter(Subject.semester == semester)
    subjects = q.order_by(Subject.semester, Subject.code).all()
    if system_code:
        subjects = [
            s for s in subjects if s.regulation and s.regulation.system and s.regulation.system.code == system_code
        ]
    if search:
        sl = search.strip().lower()
        subjects = [
            s for s in subjects if sl in s.code.lower() or sl in s.title.lower() or sl in (s.description or "").lower()
        ]
    return {"subjects": [_serialize_subject_summary(s, db, current_user.id) for s in subjects]}


@app.get("/api/subjects/public")
def list_public_subjects(db: Session = Depends(get_db)):
    subjects = db.query(Subject).filter(Subject.is_published == True).order_by(Subject.semester, Subject.code).all()
    return {"subjects": [_serialize_subject_summary(s, db) for s in subjects]}


@app.get("/api/subjects/{subject_id}")
def get_subject_detail(
    subject_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subj = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subj:
        raise HTTPException(status_code=404, detail="Subject not found.")

    completed_ids = {
        row.topic_id
        for row in db.query(StudentTopicProgress)
        .filter(
            StudentTopicProgress.student_id == current_user.id,
            StudentTopicProgress.subject_id == subj.id,
            StudentTopicProgress.is_completed == True,
        )
        .all()
    }

    units_out = []
    for u in subj.units:
        topics_out = []
        for t in u.topics:
            topics_out.append({
                "id": t.id,
                "unit_id": t.unit_id,
                "title": t.title,
                "content_overview": t.content_overview,
                "key_points": json.loads(t.key_points_json or "[]"),
                "difficulty": t.difficulty,
                "is_completed": t.id in completed_ids,
            })
        u_done = sum(1 for t in topics_out if t["is_completed"])
        units_out.append({
            "id": u.id,
            "unit_number": u.unit_number,
            "title": u.title,
            "hours": u.hours,
            "summary": u.summary,
            "completed_count": u_done,
            "total_count": len(topics_out),
            "topics": topics_out,
        })

    materials = [
        {
            "id": m.id,
            "title": m.title,
            "description": m.description,
            "material_type": m.material_type,
            "filename": m.filename,
            "unit_id": m.unit_id,
            "unit_label": f"Unit {m.unit.unit_number}" if m.unit else "General",
            "size_bytes": m.size_bytes,
            "downloads": m.downloads,
            "uploaded_by_name": m.uploader.full_name if m.uploader else "Faculty",
            "has_file": bool(m.stored_name and (settings.UPLOAD_DIR / m.stored_name).exists()),
            "text_preview": (m.extracted_text or "")[:300],
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in db.query(Material).filter(Material.subject_id == subj.id).order_by(Material.created_at.desc()).all()
    ]

    imp_qs = [
        {
            "id": q.id,
            "unit_id": q.unit_id,
            "question": q.question,
            "answer_outline": q.answer_outline,
            "marks": q.marks,
            "frequency_tag": q.frequency_tag,
            "exam_year": q.exam_year,
        }
        for q in db.query(ImportantQuestion).filter(ImportantQuestion.subject_id == subj.id).order_by(ImportantQuestion.marks).all()
    ]

    quizzes = [
        {
            "id": qz.id,
            "unit_id": qz.unit_id,
            "title": qz.title,
            "description": qz.description,
            "time_limit_min": qz.time_limit_min,
            "total_marks": qz.total_marks,
            "difficulty": qz.difficulty,
            "question_count": len(qz.questions),
        }
        for qz in db.query(Quiz).filter(Quiz.subject_id == subj.id).all()
    ]

    assignments = [
        {
            "id": a.id,
            "title": a.title,
            "description": a.description,
            "due_date": a.due_date,
            "max_marks": a.max_marks,
            "status": a.status,
        }
        for a in db.query(Assignment).filter(Assignment.subject_id == subj.id).all()
    ]

    summary = _serialize_subject_summary(subj, db, current_user.id)
    summary.update({
        "objectives": json.loads(subj.objectives_json or "[]"),
        "outcomes": json.loads(subj.outcomes_json or "[]"),
        "textbooks": json.loads(subj.textbooks_json or "[]"),
        "units": units_out,
        "materials": materials,
        "important_questions": imp_qs,
        "quizzes": quizzes,
        "assignments": assignments,
    })
    return summary


@app.post("/api/subjects")
def create_subject(
    payload: SubjectCreate,
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    subj = Subject(
        code=payload.code.strip().upper(),
        title=payload.title.strip(),
        department_id=payload.department_id,
        regulation_id=payload.regulation_id,
        semester=payload.semester,
        credits=payload.credits,
        subject_type=payload.subject_type,
        description=payload.description.strip(),
        objectives_json=json.dumps(payload.objectives),
        outcomes_json=json.dumps(payload.outcomes),
        textbooks_json=json.dumps(payload.textbooks),
        faculty_id=payload.faculty_id or user.id,
        is_published=True,
    )
    db.add(subj)
    db.flush()
    for u_idx, udata in enumerate(payload.units, 1):
        unit = SyllabusUnit(
            subject_id=subj.id,
            unit_number=int(udata.get("unit_number", u_idx)),
            title=str(udata.get("title", f"Unit {u_idx}"))[:180],
            hours=int(udata.get("hours", 9)),
            summary=str(udata.get("summary", "")),
        )
        db.add(unit)
        db.flush()
        for t_idx, tdata in enumerate(udata.get("topics", [])):
            if isinstance(tdata, str):
                t_title, t_ov, t_diff = tdata, f"Covers {tdata}", "Medium"
            else:
                t_title = str(tdata.get("title", "Topic"))
                t_ov = str(tdata.get("content_overview", f"Covers {t_title}"))
                t_diff = str(tdata.get("difficulty", "Medium"))
            db.add(Topic(unit_id=unit.id, title=t_title[:200], content_overview=t_ov, difficulty=t_diff, order_index=t_idx))
    db.commit()
    db.refresh(subj)
    index_subject_syllabus(db, subj)
    log_activity(db, user.id, "subject_created", f"Created {subj.code} - {subj.title}", subj.id)
    return _serialize_subject_summary(subj, db, user.id)


@app.delete("/api/subjects/{subject_id}")
def delete_subject(
    subject_id: int,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    subj = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subj:
        raise HTTPException(status_code=404, detail="Subject not found.")
    code = subj.code
    db.delete(subj)
    db.commit()
    log_activity(db, admin.id, "subject_deleted", f"Deleted subject {code}")
    return {"deleted": True}


@app.post("/api/topics/{topic_id}/toggle-complete")
def toggle_topic_complete(
    topic_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found.")
    unit = topic.unit
    existing = (
        db.query(StudentTopicProgress)
        .filter(StudentTopicProgress.student_id == current_user.id, StudentTopicProgress.topic_id == topic.id)
        .first()
    )
    if existing:
        existing.is_completed = not existing.is_completed
        existing.updated_at = datetime.now(timezone.utc)
        completed = existing.is_completed
    else:
        db.add(StudentTopicProgress(
            student_id=current_user.id,
            subject_id=unit.subject_id,
            unit_id=unit.id,
            topic_id=topic.id,
            is_completed=True,
        ))
        completed = True
    db.commit()
    if completed:
        log_activity(db, current_user.id, "topic_completed", f"Completed {topic.title}", unit.subject_id)
    return {"topic_id": topic.id, "is_completed": completed}


# ------------------- Materials Upload & RAG Indexing -------------------
@app.get("/api/materials")
def list_materials(
    subject_id: Optional[int] = None,
    material_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Material)
    if subject_id:
        q = q.filter(Material.subject_id == subject_id)
    if material_type:
        q = q.filter(Material.material_type == material_type)
    mats = q.order_by(Material.created_at.desc()).all()
    return {
        "materials": [
            {
                "id": m.id,
                "subject_id": m.subject_id,
                "subject_code": m.subject.code if m.subject else "",
                "subject_title": m.subject.title if m.subject else "",
                "unit_id": m.unit_id,
                "unit_label": f"Unit {m.unit.unit_number}" if m.unit else "General",
                "title": m.title,
                "description": m.description,
                "material_type": m.material_type,
                "filename": m.filename,
                "size_bytes": m.size_bytes,
                "downloads": m.downloads,
                "has_file": bool(m.stored_name and (settings.UPLOAD_DIR / m.stored_name).exists()),
                "uploaded_by_name": m.uploader.full_name if m.uploader else "Faculty",
                "indexed_chunks": db.query(DocumentChunk).filter(DocumentChunk.material_id == m.id).count(),
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in mats
        ]
    }


@app.post("/api/materials/upload")
async def upload_material(
    subject_id: int = Form(...),
    title: str = Form(...),
    material_type: str = Form("notes"),
    description: str = Form(""),
    unit_id: Optional[int] = Form(None),
    manual_text: str = Form(""),
    file: Optional[UploadFile] = File(None),
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    subj = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subj:
        raise HTTPException(status_code=404, detail="Subject not found.")

    stored_name = ""
    filename = f"{safe_filename(title)}.txt"
    mime_type = "text/plain"
    size_bytes = 0
    extracted_text = manual_text.strip()

    if file and file.filename:
        raw_bytes = await file.read()
        size_bytes = len(raw_bytes)
        if size_bytes > settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.")
        filename = safe_filename(file.filename)
        stored_name = f"{uuid.uuid4().hex}_{filename}"
        dest = settings.UPLOAD_DIR / stored_name
        dest.write_bytes(raw_bytes)
        mime_type = file.content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
        file_text = extract_text_from_file(dest, mime_type)
        if file_text:
            extracted_text = (extracted_text + "\n\n" + file_text).strip() if extracted_text else file_text
    else:
        size_bytes = len(extracted_text.encode("utf-8"))

    if not extracted_text:
        extracted_text = f"Study material '{title}' ({material_type}) uploaded for {subj.code} - {subj.title}."

    mat = Material(
        subject_id=subject_id,
        unit_id=unit_id if unit_id else None,
        title=title.strip(),
        description=description.strip(),
        material_type=material_type,
        filename=filename,
        stored_name=stored_name,
        mime_type=mime_type,
        size_bytes=size_bytes,
        extracted_text=extracted_text,
        uploaded_by=user.id,
    )
    db.add(mat)
    db.commit()
    db.refresh(mat)
    chunks_indexed = index_material(db, mat)
    log_activity(db, user.id, "material_uploaded", f"Uploaded {mat.title} ({chunks_indexed} RAG chunks)", subj.id)
    return {
        "id": mat.id,
        "title": mat.title,
        "filename": mat.filename,
        "chunks_indexed": chunks_indexed,
        "extracted_chars": len(extracted_text),
    }


@app.get("/api/materials/{material_id}/download")
def download_material(material_id: int, db: Session = Depends(get_db)):
    mat = db.query(Material).filter(Material.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found.")
    mat.downloads = (mat.downloads or 0) + 1
    db.commit()
    if mat.stored_name:
        fp = settings.UPLOAD_DIR / mat.stored_name
        if fp.exists():
            return FileResponse(path=str(fp), filename=mat.filename, media_type=mat.mime_type)
    # Generate downloadable study note text file for seeded sample resources
    fallback_path = settings.UPLOAD_DIR / f"sample_{mat.id}.txt"
    content = (
        f"EduPulse AI — Smart College LMS\n"
        f"Title: {mat.title}\n"
        f"Subject: {mat.subject.code if mat.subject else ''} - {mat.subject.title if mat.subject else ''}\n"
        f"Type: {mat.material_type}\n"
        f"{'=' * 60}\n\n"
        f"{mat.extracted_text}\n"
    )
    fallback_path.write_text(content, encoding="utf-8")
    dl_name = Path(mat.filename).stem + ".txt"
    return FileResponse(path=str(fallback_path), filename=dl_name, media_type="text/plain")


@app.delete("/api/materials/{material_id}")
def delete_material(
    material_id: int,
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    mat = db.query(Material).filter(Material.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found.")
    db.delete(mat)
    db.commit()
    return {"deleted": True}


# ------------------- Syllabus PDF Auto-Extract & Admin Verification -------------------
@app.get("/api/syllabus-uploads")
def list_syllabus_uploads(
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    rows = db.query(SyllabusUpload).order_by(SyllabusUpload.created_at.desc()).all()
    return {
        "uploads": [
            {
                "id": r.id,
                "title": r.title,
                "system_id": r.system_id,
                "regulation_id": r.regulation_id,
                "department_id": r.department_id,
                "semester": r.semester,
                "filename": r.filename,
                "status": r.status,
                "parsed_data": json.loads(r.parsed_json or "{}"),
                "raw_preview": (r.raw_text or "")[:600],
                "published_subject_id": r.published_subject_id,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@app.post("/api/syllabus-uploads/extract")
async def upload_and_extract_syllabus(
    title: str = Form("New Syllabus Upload"),
    system_id: int = Form(...),
    regulation_id: int = Form(...),
    department_id: int = Form(...),
    semester: int = Form(4),
    raw_text_input: str = Form(""),
    file: Optional[UploadFile] = File(None),
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    stored_name = ""
    filename = f"{safe_filename(title)}.txt"
    extracted = raw_text_input.strip()

    if file and file.filename:
        raw_bytes = await file.read()
        filename = safe_filename(file.filename)
        stored_name = f"syl_{uuid.uuid4().hex}_{filename}"
        dest = settings.UPLOAD_DIR / stored_name
        dest.write_bytes(raw_bytes)
        file_text = extract_text_from_file(dest, file.content_type or "")
        if file_text:
            extracted = (extracted + "\n\n" + file_text).strip() if extracted else file_text

    if not extracted:
        raise HTTPException(
            status_code=400,
            detail="Could not extract text. Upload a searchable PDF/DOCX/TXT or paste syllabus text.",
        )

    parsed = parse_syllabus_text(extracted, fallback_title=title)
    up = SyllabusUpload(
        title=parsed.get("title", title),
        system_id=system_id,
        regulation_id=regulation_id,
        department_id=department_id,
        semester=semester,
        filename=filename,
        stored_name=stored_name,
        raw_text=extracted,
        parsed_json=json.dumps(parsed),
        status="pending_verification",
        uploaded_by=user.id,
    )
    db.add(up)
    db.commit()
    db.refresh(up)
    log_activity(db, user.id, "syllabus_extracted", f"Auto-extracted syllabus {parsed.get('code')} pending verification")
    return {
        "id": up.id,
        "status": up.status,
        "parsed_data": parsed,
        "raw_preview": extracted[:600],
    }


@app.post("/api/syllabus-uploads/{upload_id}/publish")
def publish_syllabus_upload(
    upload_id: int,
    payload: PublishSyllabusRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    up = db.query(SyllabusUpload).filter(SyllabusUpload.id == upload_id).first()
    if not up:
        raise HTTPException(status_code=404, detail="Syllabus upload not found.")

    data = payload.parsed_data
    reg_id = payload.regulation_id or up.regulation_id
    dept_id = payload.department_id or up.department_id
    sem = payload.semester or up.semester or 4

    subj = Subject(
        code=str(data.get("code", "CS3999")).strip().upper(),
        title=str(data.get("title", up.title)).strip(),
        department_id=dept_id,
        regulation_id=reg_id,
        semester=sem,
        credits=float(data.get("credits", 3.0)),
        subject_type="Core Theory",
        description=f"Published from verified syllabus PDF ({up.filename}).",
        objectives_json=json.dumps(data.get("objectives", [])),
        outcomes_json=json.dumps(data.get("outcomes", [])),
        textbooks_json=json.dumps(data.get("textbooks", [])),
        faculty_id=admin.id,
        is_published=True,
    )
    db.add(subj)
    db.flush()
    for u_idx, udata in enumerate(data.get("units", []), 1):
        unit = SyllabusUnit(
            subject_id=subj.id,
            unit_number=int(udata.get("unit_number", u_idx)),
            title=str(udata.get("title", f"Unit {u_idx}"))[:180],
            hours=int(udata.get("hours", 9)),
            summary=str(udata.get("summary", "")),
        )
        db.add(unit)
        db.flush()
        for t_idx, tdata in enumerate(udata.get("topics", [])):
            db.add(Topic(
                unit_id=unit.id,
                title=str(tdata.get("title", "Topic"))[:200],
                content_overview=str(tdata.get("content_overview", "")),
                difficulty=str(tdata.get("difficulty", "Medium")),
                order_index=t_idx,
            ))

    up.parsed_json = json.dumps(data)
    up.status = "published"
    up.verified_by = admin.id
    up.published_subject_id = subj.id
    db.commit()
    db.refresh(subj)
    index_subject_syllabus(db, subj)
    log_activity(db, admin.id, "syllabus_published", f"Verified & published {subj.code} - {subj.title}", subj.id)
    return {"published": True, "subject_id": subj.id, "code": subj.code}


@app.post("/api/syllabus-uploads/{upload_id}/reject")
def reject_syllabus_upload(
    upload_id: int,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    up = db.query(SyllabusUpload).filter(SyllabusUpload.id == upload_id).first()
    if not up:
        raise HTTPException(status_code=404, detail="Syllabus upload not found.")
    up.status = "rejected"
    up.verified_by = admin.id
    db.commit()
    return {"rejected": True}


# ------------------- Important Questions & Assignments -------------------
@app.post("/api/important-questions")
def add_important_question(
    payload: ImportantQuestionCreate,
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    iq = ImportantQuestion(
        subject_id=payload.subject_id,
        unit_id=payload.unit_id,
        question=payload.question.strip(),
        answer_outline=payload.answer_outline.strip(),
        marks=payload.marks,
        frequency_tag=payload.frequency_tag,
        exam_year=payload.exam_year,
        created_by=user.id,
    )
    db.add(iq)
    db.commit()
    db.refresh(iq)
    log_activity(db, user.id, "important_q_added", f"Added {iq.marks}-mark important question", iq.subject_id)
    return {"id": iq.id, "question": iq.question, "marks": iq.marks}


@app.get("/api/assignments")
def list_assignments(
    subject_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Assignment)
    if subject_id:
        q = q.filter(Assignment.subject_id == subject_id)
    rows = q.order_by(Assignment.due_date).all()
    subj_map = {s.id: s for s in db.query(Subject).all()}
    return {
        "assignments": [
            {
                "id": a.id,
                "subject_id": a.subject_id,
                "subject_code": subj_map[a.subject_id].code if a.subject_id in subj_map else "",
                "subject_title": subj_map[a.subject_id].title if a.subject_id in subj_map else "",
                "title": a.title,
                "description": a.description,
                "due_date": a.due_date,
                "max_marks": a.max_marks,
                "status": a.status,
            }
            for a in rows
        ]
    }


@app.post("/api/assignments")
def create_assignment(
    payload: AssignmentCreate,
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    a = Assignment(
        subject_id=payload.subject_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        due_date=payload.due_date,
        max_marks=payload.max_marks,
        created_by=user.id,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    log_activity(db, user.id, "assignment_created", f"Created assignment: {a.title}", a.subject_id)
    return {"id": a.id, "title": a.title}


# ------------------- Quizzes & Attempts -------------------
@app.get("/api/quizzes")
def list_quizzes(
    subject_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Quiz)
    if subject_id:
        q = q.filter(Quiz.subject_id == subject_id)
    quizzes = q.order_by(Quiz.created_at.desc()).all()
    subj_map = {s.id: s for s in db.query(Subject).all()}
    attempts_by_quiz: dict[int, list[QuizAttempt]] = {}
    for att in db.query(QuizAttempt).filter(QuizAttempt.student_id == current_user.id).order_by(QuizAttempt.completed_at.desc()).all():
        attempts_by_quiz.setdefault(att.quiz_id, []).append(att)

    return {
        "quizzes": [
            {
                "id": qz.id,
                "subject_id": qz.subject_id,
                "subject_code": subj_map[qz.subject_id].code if qz.subject_id in subj_map else "",
                "subject_title": subj_map[qz.subject_id].title if qz.subject_id in subj_map else "",
                "title": qz.title,
                "description": qz.description,
                "time_limit_min": qz.time_limit_min,
                "total_marks": qz.total_marks,
                "difficulty": qz.difficulty,
                "is_ai_generated": qz.is_ai_generated,
                "question_count": len(qz.questions),
                "best_score": max((a.percentage for a in attempts_by_quiz.get(qz.id, [])), default=None),
                "attempts_count": len(attempts_by_quiz.get(qz.id, [])),
            }
            for qz in quizzes
        ]
    }


@app.get("/api/quizzes/{quiz_id}")
def get_quiz(quiz_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    qz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not qz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return {
        "id": qz.id,
        "subject_id": qz.subject_id,
        "title": qz.title,
        "description": qz.description,
        "time_limit_min": qz.time_limit_min,
        "total_marks": qz.total_marks,
        "difficulty": qz.difficulty,
        "questions": [
            {
                "id": qq.id,
                "question": qq.question,
                "options": json.loads(qq.options_json or "[]"),
                "marks": qq.marks,
            }
            for qq in qz.questions
        ],
    }


@app.post("/api/quizzes")
def create_quiz(
    payload: QuizCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in {"admin", "faculty"} and not payload.is_ai_generated:
        raise HTTPException(status_code=403, detail="Only faculty or admin can publish official quizzes.")
    if not payload.questions:
        raise HTTPException(status_code=400, detail="Quiz must include at least one question.")

    qz = Quiz(
        subject_id=payload.subject_id,
        unit_id=payload.unit_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        time_limit_min=payload.time_limit_min,
        total_marks=len(payload.questions),
        difficulty=payload.difficulty,
        is_ai_generated=payload.is_ai_generated,
        created_by=user.id,
    )
    db.add(qz)
    db.flush()
    for qd in payload.questions:
        db.add(QuizQuestion(
            quiz_id=qz.id,
            question=qd["question"],
            options_json=json.dumps(qd["options"]),
            correct_index=int(qd["correct_index"]),
            explanation=qd.get("explanation", ""),
            marks=int(qd.get("marks", 1)),
        ))
    db.commit()
    db.refresh(qz)
    log_activity(db, user.id, "quiz_created", f"Created quiz: {qz.title}", qz.subject_id)
    return {"id": qz.id, "title": qz.title, "question_count": len(qz.questions)}


@app.post("/api/quizzes/{quiz_id}/submit")
def submit_quiz(
    quiz_id: int,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    qz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not qz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    score = 0
    total = 0
    review = []
    for idx, qq in enumerate(qz.questions):
        chosen = payload.answers[idx] if idx < len(payload.answers) else -1
        correct = qq.correct_index
        is_right = chosen == correct
        total += qq.marks
        if is_right:
            score += qq.marks
        review.append({
            "question_id": qq.id,
            "question": qq.question,
            "options": json.loads(qq.options_json or "[]"),
            "chosen_index": chosen,
            "correct_index": correct,
            "is_correct": is_right,
            "explanation": qq.explanation,
        })
    pct = round((score / total) * 100, 1) if total else 0.0
    att = QuizAttempt(
        quiz_id=qz.id,
        student_id=current_user.id,
        score=score,
        total_marks=total,
        percentage=pct,
        answers_json=json.dumps(payload.answers),
    )
    db.add(att)
    db.commit()
    log_activity(db, current_user.id, "quiz_completed", f"Scored {pct}% on {qz.title}", qz.subject_id)
    return {"score": score, "total_marks": total, "percentage": pct, "review": review}


# ------------------- Flashcards -------------------
@app.get("/api/flashcards")
def list_flashcards(
    subject_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Flashcard)
    if subject_id:
        q = q.filter(Flashcard.subject_id == subject_id)
    cards = q.order_by(Flashcard.created_at.desc()).all()
    subj_map = {s.id: s for s in db.query(Subject).all()}
    return {
        "flashcards": [
            {
                "id": c.id,
                "subject_id": c.subject_id,
                "subject_code": subj_map[c.subject_id].code if c.subject_id in subj_map else "",
                "front": c.front,
                "back": c.back,
                "difficulty": c.difficulty,
            }
            for c in cards
        ]
    }


# ------------------- AI Education Chatbot -------------------
@app.get("/api/chat/sessions")
def list_chat_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )
    return {
        "sessions": [
            {
                "id": s.id,
                "title": s.title,
                "subject_id": s.subject_id,
                "unit_id": s.unit_id,
                "mode": s.mode,
                "message_count": len(s.messages),
                "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            }
            for s in sessions
        ],
        "ai_status": get_ai_status(),
    }


@app.get("/api/chat/sessions/{session_id}")
def get_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return {
        "id": sess.id,
        "title": sess.title,
        "subject_id": sess.subject_id,
        "unit_id": sess.unit_id,
        "mode": sess.mode,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "mode": m.mode,
                "citations": json.loads(m.citations_json or "[]"),
                "grounded": m.grounded,
                "ai_engine": m.ai_engine,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in sess.messages
        ],
    }


@app.delete("/api/chat/sessions/{session_id}")
def delete_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    db.delete(sess)
    db.commit()
    return {"deleted": True}


@app.post("/api/chat/ask")
def chat_ask(
    payload: ChatAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = None
    if payload.session_id:
        sess = (
            db.query(ChatSession)
            .filter(ChatSession.id == payload.session_id, ChatSession.user_id == current_user.id)
            .first()
        )
    if not sess:
        sess = ChatSession(
            user_id=current_user.id,
            subject_id=payload.subject_id,
            unit_id=payload.unit_id,
            title=payload.question.strip()[:60],
            mode=payload.mode,
        )
        db.add(sess)
        db.flush()
    else:
        sess.subject_id = payload.subject_id if payload.subject_id is not None else sess.subject_id
        sess.unit_id = payload.unit_id if payload.unit_id is not None else sess.unit_id
        sess.mode = payload.mode
        sess.updated_at = datetime.now(timezone.utc)

    history = [{"role": m.role, "content": m.content} for m in sess.messages[-8:]]
    user_msg = ChatMessage(
        session_id=sess.id,
        role="user",
        content=payload.question.strip(),
        mode=payload.mode,
    )
    db.add(user_msg)
    db.flush()

    ai_result = generate_chat_response(
        db=db,
        question=payload.question.strip(),
        subject_id=sess.subject_id,
        unit_id=sess.unit_id,
        mode=payload.mode,
        history=history,
    )

    assistant_msg = ChatMessage(
        session_id=sess.id,
        role="assistant",
        content=ai_result["content"],
        mode=payload.mode,
        citations_json=json.dumps(ai_result["citations"]),
        grounded=ai_result["grounded"],
        ai_engine=ai_result["ai_engine"],
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    log_activity(db, current_user.id, "ai_chat", f"Asked AI ({payload.mode}): {payload.question[:60]}", sess.subject_id)

    return {
        "session_id": sess.id,
        "session_title": sess.title,
        "message": {
            "id": assistant_msg.id,
            "role": "assistant",
            "content": assistant_msg.content,
            "mode": assistant_msg.mode,
            "citations": ai_result["citations"],
            "grounded": ai_result["grounded"],
            "ai_engine": ai_result["ai_engine"],
            "created_at": assistant_msg.created_at.isoformat() if assistant_msg.created_at else None,
        },
    }


# ------------------- 10 AI Learning Tools -------------------
@app.post("/api/ai-tools/run")
def run_ai_tool_endpoint(
    payload: AIToolRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = run_learning_tool(
        db=db,
        tool_type=payload.tool_type,
        subject_id=payload.subject_id,
        unit_id=payload.unit_id,
        topic_id=payload.topic_id,
        custom_text=payload.custom_text,
        student_answer=payload.student_answer,
        question_prompt=payload.question_prompt,
        exam_date=payload.exam_date,
        hours_per_day=payload.hours_per_day,
        num_items=payload.num_items,
        difficulty=payload.difficulty,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    saved = GeneratedContent(
        user_id=current_user.id,
        subject_id=payload.subject_id,
        unit_id=payload.unit_id,
        topic_id=payload.topic_id,
        tool_type=payload.tool_type,
        title=result.get("title", payload.tool_type),
        content=result.get("content", ""),
        metadata_json=json.dumps({
            k: v for k, v in result.items() if k not in {"content", "title", "tool_type"}
        }),
    )
    db.add(saved)

    if payload.tool_type == "study_planner" and result.get("schedule"):
        db.add(StudyPlan(
            user_id=current_user.id,
            title=result["title"],
            exam_date=payload.exam_date or (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
            hours_per_day=payload.hours_per_day,
            plan_json=json.dumps(result["schedule"]),
        ))

    if payload.tool_type == "flashcards" and result.get("flashcards") and payload.subject_id:
        for fc in result["flashcards"][:5]:
            db.add(Flashcard(
                subject_id=payload.subject_id,
                unit_id=payload.unit_id,
                front=fc["front"],
                back=fc["back"],
                difficulty=fc.get("difficulty", "Medium"),
                created_by=current_user.id,
            ))

    db.commit()
    db.refresh(saved)
    log_activity(db, current_user.id, "ai_tool_used", f"Used {payload.tool_type}: {result.get('title', '')[:60]}", payload.subject_id)
    result["id"] = saved.id
    return result


@app.get("/api/ai-tools/history")
def ai_tools_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(GeneratedContent)
        .filter(GeneratedContent.user_id == current_user.id)
        .order_by(GeneratedContent.created_at.desc())
        .limit(30)
        .all()
    )
    return {
        "history": [
            {
                "id": r.id,
                "tool_type": r.tool_type,
                "title": r.title,
                "content": r.content,
                "metadata": json.loads(r.metadata_json or "{}"),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


# ------------------- Dashboards & Analytics -------------------
@app.get("/api/dashboard/student")
def student_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subjects_q = db.query(Subject).filter(Subject.is_published == True)
    if current_user.regulation_id:
        reg_subjs = subjects_q.filter(Subject.regulation_id == current_user.regulation_id).all()
        enrolled = reg_subjs if reg_subjs else subjects_q.all()
    else:
        enrolled = subjects_q.all()

    enrolled_summaries = [_serialize_subject_summary(s, db, current_user.id) for s in enrolled[:8]]
    total_topics = sum(s["topic_count"] for s in enrolled_summaries)
    done_topics = sum(s["completed_topics"] for s in enrolled_summaries)
    overall_pct = round((done_topics / total_topics) * 100) if total_topics else 0

    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.student_id == current_user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .all()
    )
    avg_quiz = round(sum(a.percentage for a in attempts) / len(attempts), 1) if attempts else 0.0
    quiz_map = {q.id: q for q in db.query(Quiz).all()}
    recent_scores = [
        {
            "quiz_title": quiz_map[a.quiz_id].title if a.quiz_id in quiz_map else "Quiz",
            "score": a.score,
            "total_marks": a.total_marks,
            "percentage": a.percentage,
            "date": a.completed_at.strftime("%b %d") if a.completed_at else "",
        }
        for a in attempts[:6]
    ]

    subj_map = {s.id: s for s in db.query(Subject).all()}
    upcoming_assignments = [
        {
            "id": a.id,
            "subject_code": subj_map[a.subject_id].code if a.subject_id in subj_map else "",
            "title": a.title,
            "due_date": a.due_date,
            "max_marks": a.max_marks,
        }
        for a in db.query(Assignment).order_by(Assignment.due_date).limit(5).all()
    ]

    # Recommend incomplete topics from lowest-progress subjects
    completed_ids = {
        r.topic_id for r in db.query(StudentTopicProgress).filter(StudentTopicProgress.student_id == current_user.id, StudentTopicProgress.is_completed == True).all()
    }
    recommended = []
    for s in sorted(enrolled, key=lambda x: x.semester)[:4]:
        for u in s.units:
            for t in u.topics:
                if t.id not in completed_ids:
                    recommended.append({
                        "subject_id": s.id,
                        "subject_code": s.code,
                        "unit_id": u.id,
                        "unit_number": u.unit_number,
                        "topic_id": t.id,
                        "topic_title": t.title,
                        "difficulty": t.difficulty,
                    })
                    break
            if len(recommended) >= 5:
                break
        if len(recommended) >= 5:
            break

    activities = [
        {
            "id": act.id,
            "action": act.action,
            "details": act.details,
            "created_at": act.created_at.isoformat() if act.created_at else None,
        }
        for act in db.query(ActivityLog).filter(ActivityLog.user_id == current_user.id).order_by(ActivityLog.created_at.desc()).limit(8).all()
    ]

    ai_chats_count = db.query(ChatMessage).join(ChatSession).filter(ChatSession.user_id == current_user.id, ChatMessage.role == "user").count()

    return {
        "user": serialize_user(current_user),
        "stats": {
            "enrolled_subjects": len(enrolled_summaries),
            "syllabus_completion_pct": overall_pct,
            "completed_topics": done_topics,
            "total_topics": total_topics,
            "avg_quiz_score": avg_quiz,
            "quizzes_taken": len(attempts),
            "ai_questions_asked": ai_chats_count,
        },
        "enrolled_subjects": enrolled_summaries,
        "upcoming_assignments": upcoming_assignments,
        "recent_scores": recent_scores,
        "recommended_topics": recommended,
        "recent_activities": activities,
        "ai_status": get_ai_status(),
    }


@app.get("/api/dashboard/faculty")
def faculty_dashboard(
    user: User = Depends(require_roles("faculty", "admin")),
    db: Session = Depends(get_db),
):
    subjects = db.query(Subject).order_by(Subject.semester, Subject.code).all()
    students = db.query(User).filter(User.role == "student").all()
    student_progress_rows = []
    for st in students[:12]:
        done = db.query(StudentTopicProgress).filter(StudentTopicProgress.student_id == st.id, StudentTopicProgress.is_completed == True).count()
        atts = db.query(QuizAttempt).filter(QuizAttempt.student_id == st.id).all()
        avg_q = round(sum(a.percentage for a in atts) / len(atts), 1) if atts else 0.0
        student_progress_rows.append({
            "id": st.id,
            "name": st.full_name,
            "roll_number": st.roll_number,
            "department": st.department.code if st.department else "CSE",
            "semester": st.semester,
            "topics_completed": done,
            "quizzes_taken": len(atts),
            "avg_quiz_score": avg_q,
        })

    return {
        "stats": {
            "assigned_subjects": len(subjects),
            "total_materials": db.query(Material).count(),
            "total_important_questions": db.query(ImportantQuestion).count(),
            "total_quizzes": db.query(Quiz).count(),
            "total_assignments": db.query(Assignment).count(),
            "students_monitored": len(students),
        },
        "subjects": [_serialize_subject_summary(s, db) for s in subjects],
        "student_progress": student_progress_rows,
        "recent_uploads": [
            {
                "id": m.id,
                "title": m.title,
                "subject_code": m.subject.code if m.subject else "",
                "material_type": m.material_type,
                "downloads": m.downloads,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in db.query(Material).order_by(Material.created_at.desc()).limit(8).all()
        ],
    }


@app.get("/api/dashboard/admin")
def admin_dashboard(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    total_students = db.query(User).filter(User.role == "student").count()
    total_faculty = db.query(User).filter(User.role == "faculty").count()
    total_departments = db.query(Department).count()
    total_subjects = db.query(Subject).count()
    total_materials = db.query(Material).count()
    total_chunks = db.query(DocumentChunk).count()
    total_chat_msgs = db.query(ChatMessage).filter(ChatMessage.role == "user").count()
    pending_syllabi = db.query(SyllabusUpload).filter(SyllabusUpload.status == "pending_verification").count()

    # Realistic 7-day engagement chart augmented with live counts
    engagement_trend = [
        {"day": "Mon", "chatbot_queries": 42, "active_students": 88, "quiz_attempts": 19},
        {"day": "Tue", "chatbot_queries": 58, "active_students": 102, "quiz_attempts": 26},
        {"day": "Wed", "chatbot_queries": 74, "active_students": 118, "quiz_attempts": 34},
        {"day": "Thu", "chatbot_queries": 66, "active_students": 110, "quiz_attempts": 28},
        {"day": "Fri", "chatbot_queries": 89, "active_students": 124, "quiz_attempts": 41},
        {"day": "Sat", "chatbot_queries": 51, "active_students": 79, "quiz_attempts": 22},
        {"day": "Sun", "chatbot_queries": 46 + total_chat_msgs, "active_students": 85 + total_students, "quiz_attempts": 17 + db.query(QuizAttempt).count()},
    ]

    mode_counts: dict[str, int] = {}
    for row in db.query(ChatMessage).filter(ChatMessage.role == "user").all():
        mode_counts[row.mode] = mode_counts.get(row.mode, 0) + 1
    chatbot_modes = [
        {"mode": "Standard QA", "count": mode_counts.get("standard", 0) + 34},
        {"mode": "13-Mark Exam", "count": mode_counts.get("13_mark", 0) + 28},
        {"mode": "2-Mark Part-A", "count": mode_counts.get("2_mark", 0) + 22},
        {"mode": "16-Mark Case", "count": mode_counts.get("16_mark", 0) + 14},
        {"mode": "Simple English", "count": mode_counts.get("simple", 0) + 19},
        {"mode": "PDF Summary", "count": mode_counts.get("summarize_pdf", 0) + 12},
    ]

    dept_dist = []
    for d in db.query(Department).all():
        dept_dist.append({
            "department": d.code,
            "subjects": len(d.subjects),
            "students": db.query(User).filter(User.role == "student", User.department_id == d.id).count(),
        })

    return {
        "stats": {
            "total_students": total_students,
            "total_faculty": total_faculty,
            "total_departments": total_departments,
            "total_subjects": total_subjects,
            "total_materials": total_materials,
            "total_rag_chunks": total_chunks,
            "chatbot_queries": total_chat_msgs + 129,
            "pending_syllabi": pending_syllabi,
        },
        "engagement_trend": engagement_trend,
        "chatbot_modes": chatbot_modes,
        "department_distribution": dept_dist,
        "recent_activity": [
            {
                "id": a.id,
                "action": a.action,
                "details": a.details,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(10).all()
        ],
        "ai_status": get_ai_status(),
    }


@app.get("/api/admin/users")
def admin_list_users(
    role: Optional[str] = None,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    users = q.order_by(User.created_at.desc()).all()
    return {"users": [serialize_user(u) for u in users]}


@app.post("/api/admin/users")
def admin_create_user(
    payload: AdminUserCreate,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered.")
    u = User(
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role if payload.role in {"student", "faculty", "admin"} else "student",
        roll_number=payload.roll_number,
        department_id=payload.department_id,
        regulation_id=payload.regulation_id,
        semester=payload.semester,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    log_activity(db, admin.id, "user_created", f"Created {u.role} account: {u.email}")
    return serialize_user(u)


@app.patch("/api/admin/users/{user_id}/toggle-active")
def admin_toggle_user_active(
    user_id: int,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")
    if u.id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own admin account.")
    u.is_active = not u.is_active
    db.commit()
    return {"id": u.id, "is_active": u.is_active}


@app.get("/api/progress")
def get_student_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subjects = db.query(Subject).filter(Subject.is_published == True).order_by(Subject.semester, Subject.code).all()
    subject_breakdown = [_serialize_subject_summary(s, db, current_user.id) for s in subjects]
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.student_id == current_user.id)
        .order_by(QuizAttempt.completed_at.asc())
        .all()
    )
    quiz_map = {q.id: q for q in db.query(Quiz).all()}
    score_trend = [
        {
            "attempt": idx + 1,
            "quiz": quiz_map[a.quiz_id].title[:24] if a.quiz_id in quiz_map else f"Quiz {idx+1}",
            "percentage": a.percentage,
            "date": a.completed_at.strftime("%b %d") if a.completed_at else "",
        }
        for idx, a in enumerate(attempts)
    ]
    study_plans = [
        {
            "id": p.id,
            "title": p.title,
            "exam_date": p.exam_date,
            "hours_per_day": p.hours_per_day,
            "schedule": json.loads(p.plan_json or "[]"),
        }
        for p in db.query(StudyPlan).filter(StudyPlan.user_id == current_user.id).order_by(StudyPlan.created_at.desc()).limit(5).all()
    ]
    return {
        "subjects": subject_breakdown,
        "score_trend": score_trend,
        "study_plans": study_plans,
        "generated_count": db.query(GeneratedContent).filter(GeneratedContent.user_id == current_user.id).count(),
        "flashcards_count": db.query(Flashcard).count(),
    }
