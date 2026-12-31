from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class AcademicSystem(Base):
    __tablename__ = "academic_systems"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), unique=True, nullable=False)  # anna_university | autonomous
    name = Column(String(120), nullable=False)
    description = Column(Text, default="")
    university_body = Column(String(160), default="")
    is_autonomous = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

    regulations = relationship("Regulation", back_populates="system", cascade="all, delete-orphan")


class Regulation(Base):
    __tablename__ = "regulations"

    id = Column(Integer, primary_key=True, index=True)
    system_id = Column(Integer, ForeignKey("academic_systems.id", ondelete="CASCADE"), nullable=False)
    code = Column(String(40), unique=True, nullable=False)  # R2021, R2017, AUT-R2024
    name = Column(String(140), nullable=False)
    academic_year = Column(String(40), default="2021-2025")
    college_name = Column(String(160), default="Anna University Affiliated Colleges")
    grading_system = Column(String(60), default="CBCS 10-Point Grade Scale")
    description = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    system = relationship("AcademicSystem", back_populates="regulations")
    subjects = relationship("Subject", back_populates="regulation")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)  # CSE, IT, ECE, AIDS
    name = Column(String(140), nullable=False)
    hod_name = Column(String(120), default="")
    description = Column(Text, default="")
    total_semesters = Column(Integer, default=8)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    subjects = relationship("Subject", back_populates="department")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(180), unique=True, index=True, nullable=False)
    full_name = Column(String(140), nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(20), nullable=False, default="student")  # admin | faculty | student
    roll_number = Column(String(60), default="")
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    regulation_id = Column(Integer, ForeignKey("regulations.id", ondelete="SET NULL"), nullable=True)
    semester = Column(Integer, default=4)
    college_name = Column(String(160), default="Sri Venkateswara College of Engineering")
    theme_pref = Column(String(30), default="light")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    department = relationship("Department")
    regulation = relationship("Regulation")


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), index=True, nullable=False)  # CS3301, CS3492, etc.
    title = Column(String(180), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    regulation_id = Column(Integer, ForeignKey("regulations.id", ondelete="CASCADE"), nullable=False)
    semester = Column(Integer, nullable=False, default=4)
    credits = Column(Float, default=3.0)
    subject_type = Column(String(40), default="Core Theory")  # Core Theory | Core + Lab | Elective
    description = Column(Text, default="")
    objectives_json = Column(Text, default="[]")
    outcomes_json = Column(Text, default="[]")
    textbooks_json = Column(Text, default="[]")
    faculty_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_published = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    department = relationship("Department", back_populates="subjects")
    regulation = relationship("Regulation", back_populates="subjects")
    faculty = relationship("User")
    units = relationship(
        "SyllabusUnit",
        back_populates="subject",
        cascade="all, delete-orphan",
        order_by="SyllabusUnit.unit_number",
    )
    materials = relationship("Material", back_populates="subject", cascade="all, delete-orphan")


class SyllabusUnit(Base):
    __tablename__ = "syllabus_units"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    unit_number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    hours = Column(Integer, default=9)
    summary = Column(Text, default="")

    subject = relationship("Subject", back_populates="units")
    topics = relationship(
        "Topic",
        back_populates="unit",
        cascade="all, delete-orphan",
        order_by="Topic.order_index",
    )


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(220), nullable=False)
    content_overview = Column(Text, default="")
    key_points_json = Column(Text, default="[]")
    difficulty = Column(String(20), default="Medium")  # Easy | Medium | Hard
    order_index = Column(Integer, default=0)

    unit = relationship("SyllabusUnit", back_populates="topics")


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(220), nullable=False)
    description = Column(Text, default="")
    material_type = Column(String(40), default="notes")  # notes | ppt | pdf | question_paper | reference_book | syllabus | image
    filename = Column(String(255), nullable=False)
    stored_name = Column(String(255), default="")
    mime_type = Column(String(120), default="application/octet-stream")
    size_bytes = Column(Integer, default=0)
    extracted_text = Column(Text, default="")
    is_downloadable = Column(Boolean, default=True)
    downloads = Column(Integer, default=0)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    subject = relationship("Subject", back_populates="materials")
    unit = relationship("SyllabusUnit")
    uploader = relationship("User")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    material_id = Column(Integer, ForeignKey("materials.id", ondelete="CASCADE"), nullable=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="SET NULL"), nullable=True)
    source_title = Column(String(240), nullable=False)
    source_type = Column(String(40), default="notes")  # syllabus | notes | ppt | question_paper | reference_book
    unit_label = Column(String(40), default="")
    chunk_index = Column(Integer, default=0)
    content = Column(Text, nullable=False)
    embedding_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)


class SyllabusUpload(Base):
    __tablename__ = "syllabus_uploads"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(220), nullable=False)
    system_id = Column(Integer, ForeignKey("academic_systems.id", ondelete="SET NULL"), nullable=True)
    regulation_id = Column(Integer, ForeignKey("regulations.id", ondelete="SET NULL"), nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    semester = Column(Integer, default=4)
    filename = Column(String(255), nullable=False)
    stored_name = Column(String(255), default="")
    raw_text = Column(Text, default="")
    parsed_json = Column(Text, default="{}")
    status = Column(String(40), default="pending_verification")  # pending_verification | published | rejected
    published_subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)


class ImportantQuestion(Base):
    __tablename__ = "important_questions"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="SET NULL"), nullable=True)
    question = Column(Text, nullable=False)
    answer_outline = Column(Text, default="")
    marks = Column(Integer, default=13)  # 2 | 13 | 16
    frequency_tag = Column(String(40), default="High Probability")
    exam_year = Column(String(40), default="AU Nov/Dec 2024")
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    due_date = Column(String(40), nullable=False)
    max_marks = Column(Integer, default=20)
    status = Column(String(30), default="Active")
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    time_limit_min = Column(Integer, default=10)
    total_marks = Column(Integer, default=5)
    difficulty = Column(String(20), default="Medium")
    is_ai_generated = Column(Boolean, default=False)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    questions = relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    question = Column(Text, nullable=False)
    options_json = Column(Text, nullable=False)
    correct_index = Column(Integer, nullable=False)
    explanation = Column(Text, default="")
    marks = Column(Integer, default=1)

    quiz = relationship("Quiz", back_populates="questions")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    score = Column(Float, default=0)
    total_marks = Column(Float, default=5)
    percentage = Column(Float, default=0)
    answers_json = Column(Text, default="[]")
    completed_at = Column(DateTime, default=utcnow)


class StudentTopicProgress(Base):
    __tablename__ = "student_topic_progress"
    __table_args__ = (UniqueConstraint("student_id", "topic_id", name="uq_student_topic"),)

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="CASCADE"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    is_completed = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=utcnow)


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), default="New Academic Chat")
    mode = Column(String(40), default="standard")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow)

    messages = relationship(
        "ChatMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    mode = Column(String(40), default="standard")
    citations_json = Column(Text, default="[]")
    grounded = Column(Boolean, default=True)
    ai_engine = Column(String(40), default="local_rag")
    created_at = Column(DateTime, default=utcnow)

    session = relationship("ChatSession", back_populates="messages")


class GeneratedContent(Base):
    __tablename__ = "generated_content"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="SET NULL"), nullable=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True)
    tool_type = Column(String(40), nullable=False)
    title = Column(String(220), nullable=False)
    content = Column(Text, default="")
    metadata_json = Column(Text, default="{}")
    created_at = Column(DateTime, default=utcnow)


class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    unit_id = Column(Integer, ForeignKey("syllabus_units.id", ondelete="SET NULL"), nullable=True)
    front = Column(Text, nullable=False)
    back = Column(Text, nullable=False)
    difficulty = Column(String(20), default="Medium")
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)


class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    exam_date = Column(String(40), nullable=False)
    hours_per_day = Column(Float, default=3.0)
    plan_json = Column(Text, default="{}")
    created_at = Column(DateTime, default=utcnow)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(60), nullable=False)
    details = Column(String(260), default="")
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)
