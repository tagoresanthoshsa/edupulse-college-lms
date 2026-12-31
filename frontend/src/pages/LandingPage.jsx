import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Bot,
  Brain,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  FileSearch,
  GraduationCap,
  Palette,
  ShieldCheck,
  Sparkles,
  Zap,
} from 'lucide-react';
import { api } from '../api';
import { useTheme } from '../context/ThemeContext';
import { Badge } from '../components/ui';

const FEATURES = [
  { icon: Bot, title: 'RAG Education Chatbot', desc: 'Grounded in official Anna University & Autonomous syllabi with 2, 13 & 16-mark answer modes and strict citation checks.' },
  { icon: FileSearch, title: 'PDF Syllabus Extraction', desc: 'Upload syllabus PDFs and auto-parse course codes, outcomes, units, and topics with Admin verification before publishing.' },
  { icon: Sparkles, title: '10 AI Learning Tools', desc: 'Notes, Explainer, PDF Summarizer, Flashcards, Quiz Generator, Study Planner, Answer Evaluator & Exam Prep Assistant.' },
  { icon: ClipboardCheck, title: 'Interactive Quizzes', desc: 'Timed MCQ practice tests, AI-generated quizzes, instant answer review, and persistent progress analytics.' },
  { icon: ShieldCheck, title: 'Role-Based Dashboards', desc: 'Dedicated Admin, Faculty, and Student experiences secured with salted scrypt password hashing and JWT RBAC.' },
];

export default function LandingPage() {
  const { theme, setTheme, themes } = useTheme();
  const [subjects, setSubjects] = useState([]);

  useEffect(() => {
    api.get('/subjects/public')
      .then((d) => setSubjects((d.subjects || []).slice(0, 8)))
      .catch(() => {});
  }, []);

  return (
    <div className="min-h-screen">
      {/* Top Navbar */}
      <nav className="sticky top-0 z-30 border-b border-[var(--border)] bg-[var(--surface)]/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div
              className="w-9 h-9 rounded-xl flex items-center justify-center shadow-sm"
              style={{ background: 'var(--primary)', color: 'var(--primary-text)' }}
            >
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-base tracking-tight text-[var(--text)]">EduPulse AI</span>
              <span className="hidden sm:inline text-xs text-[var(--text-subtle)] ml-2">Smart College LMS</span>
            </div>
          </Link>

          <div className="hidden md:flex items-center gap-6 text-sm font-medium text-[var(--text-muted)]">
            <a href="#features" className="hover:text-[var(--primary)]">Features</a>
            <a href="#subjects" className="hover:text-[var(--primary)]">CSE Curriculum</a>
            <a href="#themes" className="hover:text-[var(--primary)]">5 Themes</a>
            <a href="#roles" className="hover:text-[var(--primary)]">Roles</a>
          </div>

          <div className="flex items-center gap-2">
            <Link to="/login" className="btn-ghost px-4 py-2 text-sm font-medium">Sign In</Link>
            <Link to="/register" className="btn-primary px-4 py-2 text-sm font-medium">Get Started</Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-14 pb-16 lg:pt-20 lg:pb-24">
        <div className="grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="flex flex-wrap gap-2">
              <Badge tone="primary"><Zap className="w-3 h-3" /> Google Gemini + Hybrid RAG</Badge>
              <Badge tone="success"><Building2 className="w-3 h-3" /> Anna University & Autonomous</Badge>
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.1] text-[var(--text)]">
              The Smart AI College LMS Built for{' '}
              <span style={{ color: 'var(--primary)' }}>Engineering Excellence</span>
            </h1>
            <p className="text-base sm:text-lg text-[var(--text-muted)] max-w-2xl leading-relaxed">
              Access regulation-wise university syllabi, generate 2/13/16-mark exam-ready answers from
              verified PDFs, take interactive quizzes, and track semester mastery — across 5 stunning UI themes.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link to="/login" className="btn-primary px-6 py-3 text-sm font-semibold inline-flex items-center gap-2">
                Launch Demo Portal <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/register" className="btn-ghost px-6 py-3 text-sm font-semibold">
                Create Student / Faculty Account
              </Link>
            </div>
            <div className="grid grid-cols-3 gap-4 pt-4 max-w-lg">
              {[
                ['8+ CSE', 'Full 5-Unit Subjects'],
                ['10 Tools', 'AI Learning Suite'],
                ['5 Themes', 'Live Switchable UI'],
              ].map(([num, lbl]) => (
                <div key={lbl} className="theme-card p-3.5 text-center">
                  <div className="text-xl font-bold text-[var(--primary)]">{num}</div>
                  <div className="text-[11px] text-[var(--text-subtle)] mt-0.5">{lbl}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="theme-card p-6 space-y-4">
              <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 rounded-lg bg-[var(--primary-soft)] text-[var(--primary)] flex items-center justify-center">
                    <Brain className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-[var(--text)]">EduPulse AI Tutor</div>
                    <div className="text-[11px] text-[var(--text-subtle)]">CS3492 · DBMS · Unit 2</div>
                  </div>
                </div>
                <Badge tone="success">RAG Grounded</Badge>
              </div>
              <div className="theme-surface-2 rounded-xl p-3 text-xs text-[var(--text)] ml-6">
                Explain BCNF vs 3NF for a 13-mark Anna University question with an example.
              </div>
              <div className="p-3.5 rounded-xl border border-[var(--border)] bg-[var(--primary-soft)]/50 space-y-2">
                <div className="text-xs font-bold text-[var(--primary)]">13-Mark Answer (Part-B Structure)</div>
                <p className="text-xs text-[var(--text-muted)] leading-relaxed">
                  <strong>1. Introduction (2m):</strong> 3NF removes transitive dependencies; BCNF enforces
                  that every determinant <code>X</code> in <code>X → Y</code> is a superkey...
                </p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  <Badge tone="neutral">Source: Normalization Guide · Unit 2</Badge>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center text-[11px] font-medium">
                {['2-Mark', '13-Mark', '16-Mark'].map((m) => (
                  <div key={m} className="py-1.5 rounded-lg bg-[var(--surface-2)] text-[var(--text-muted)] border border-[var(--border)]">
                    {m} Mode
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <Badge tone="primary">Platform Capabilities</Badge>
          <h2 className="text-3xl font-bold mt-3 text-[var(--text)]">Everything an Engineering College Needs</h2>
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="theme-card p-6 hover:border-[var(--primary)]/50 transition-colors">
                <div className="w-11 h-11 rounded-xl bg-[var(--primary-soft)] text-[var(--primary)] flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-bold text-[var(--text)]">{f.title}</h3>
                <p className="text-sm text-[var(--text-muted)] mt-2 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Sample CSE Subjects */}
      <section id="subjects" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <Badge tone="success">Pre-Loaded CSE Curriculum</Badge>
            <h2 className="text-3xl font-bold mt-2 text-[var(--text)]">Sample Computer Science Subjects</h2>
            <p className="text-sm text-[var(--text-muted)] mt-1">Easily configurable for IT, ECE, AI&DS, and any Autonomous regulation.</p>
          </div>
          <Link to="/login" className="text-sm font-semibold text-[var(--primary)] inline-flex items-center gap-1 hover:underline">
            Explore full syllabi <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {subjects.map((s) => (
            <div key={s.id} className="theme-card p-5 flex flex-col gap-2">
              <div className="flex items-center justify-between gap-2">
                <Badge tone="primary">{s.code}</Badge>
                <span className="text-[11px] text-[var(--text-subtle)]">{s.regulation_code} · Sem {s.semester}</span>
              </div>
              <h3 className="font-bold text-sm text-[var(--text)] mt-1">{s.title}</h3>
              <p className="text-xs text-[var(--text-muted)] line-clamp-2 flex-1">{s.description}</p>
              <div className="pt-2 border-t border-[var(--border)] flex items-center justify-between text-[11px] text-[var(--text-subtle)]">
                <span>{s.unit_count} Units · {s.topic_count} Topics</span>
                <span>{s.credits} Cr</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Live 5-Theme Switcher Preview */}
      <section id="themes" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="theme-card p-6 lg:p-10">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
            <div>
              <Badge tone="primary"><Palette className="w-3 h-3" /> Interactive Preview</Badge>
              <h2 className="text-2xl sm:text-3xl font-bold mt-2 text-[var(--text)]">Try All 5 Switchable UI Themes</h2>
            </div>
            <span className="text-xs text-[var(--text-subtle)]">Click any theme card to preview instantly</span>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {themes.map((t) => {
              const active = theme === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => setTheme(t.id)}
                  className={`p-4 rounded-xl border text-left transition-all ${
                    active
                      ? 'border-[var(--primary)] bg-[var(--primary-soft)]/50 ring-2 ring-[var(--primary-soft)]'
                      : 'border-[var(--border)] hover:border-[var(--primary)]/50'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-bold text-[var(--text)]">{t.name}</span>
                    {active && <CheckCircle2 className="w-4 h-4 text-[var(--primary)]" />}
                  </div>
                  <p className="text-[11px] text-[var(--text-subtle)] mt-1 mb-3">{t.subtitle}</p>
                  <div className="flex gap-1.5">
                    {t.swatches.map((hex) => (
                      <span key={hex} className="w-5 h-5 rounded-full border border-black/15" style={{ background: hex }} />
                    ))}
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {/* Roles */}
      <section id="roles" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 pb-20">
        <div className="grid md:grid-cols-3 gap-5">
          {[
            { role: 'Student Portal', color: 'primary', pts: ['View official syllabus & unit notes', 'AI Chatbot with 2/13/16-mark answers', '10 AI tools including flashcards & planner', 'Quizzes, progress tracking & streaks'] },
            { role: 'Faculty Workspace', color: 'success', pts: ['Manage assigned CSE subjects', 'Upload PDF, PPT, DOCX & study notes', 'Add important questions & assignments', 'Create quizzes & monitor students'] },
            { role: 'Admin Command Center', color: 'warning', pts: ['Manage Anna Univ & Autonomous regulations', 'PDF syllabus extraction & verification', 'Departments, subjects & user management', 'Chatbot usage & engagement analytics'] },
          ].map((r) => (
            <div key={r.role} className="theme-card p-6 space-y-3">
              <Badge tone={r.color}>{r.role}</Badge>
              <ul className="space-y-2 pt-1">
                {r.pts.map((p) => (
                  <li key={p} className="flex items-start gap-2 text-sm text-[var(--text-muted)]">
                    <CheckCircle2 className="w-4 h-4 text-[var(--primary)] shrink-0 mt-0.5" />
                    <span>{p}</span>
                  </li>
                ))}
              </ul>
              <Link to="/login" className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--primary)] pt-2 hover:underline">
                Try {r.role} <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-[var(--border)] py-8 text-center text-xs text-[var(--text-subtle)]">
        EduPulse AI — Smart College Learning Management System · Supporting Anna University & Autonomous Regulations
      </footer>
    </div>
  );
}
