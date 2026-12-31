import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  BookOpen,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  FileText,
  GraduationCap,
  HelpCircle,
  Layers,
  Lightbulb,
  RotateCcw,
  Sparkles,
  Target,
} from 'lucide-react';
import { api } from '../api';
import AppShell from '../components/AppShell';
import MarkdownView from '../components/MarkdownView';
import { Badge, Button, Card, Spinner, Toast } from '../components/ui';

const TOOLS = [
  { id: 'notes', name: 'Notes Generator', icon: FileText, desc: 'Structured university exam notes' },
  { id: 'explainer', name: 'Topic Explainer', icon: Lightbulb, desc: 'Simple intuition to deep theory' },
  { id: 'pdf_summarizer', name: 'PDF Summarizer', icon: BookOpen, desc: 'Executive summary of notes/PDFs' },
  { id: 'question_gen', name: 'Question Generator', icon: HelpCircle, desc: 'Analytical & practice questions' },
  { id: 'important_questions', name: 'Important Questions', icon: Target, desc: '2, 13 & 16-mark high-yield Qs' },
  { id: 'flashcards', name: 'Flashcard Generator', icon: Layers, desc: 'Interactive 3D flip revision cards' },
  { id: 'quiz', name: 'Quiz Generator', icon: ClipboardCheck, desc: 'Auto-generate MCQ practice tests' },
  { id: 'exam_prep', name: 'Exam Prep Assistant', icon: GraduationCap, desc: 'Diagrams, mistakes & rapid Q&A' },
  { id: 'study_planner', name: 'Study Planner', icon: Calendar, desc: 'Day-by-day exam countdown plan' },
  { id: 'answer_evaluator', name: 'Answer Evaluator', icon: CheckCircle2, desc: 'Graded 10-mark rubric feedback' },
];

export default function AIToolsPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [activeTool, setActiveTool] = useState('notes');
  const [subjects, setSubjects] = useState([]);
  const [units, setUnits] = useState([]);
  const [subjectId, setSubjectId] = useState(searchParams.get('subject') || '');
  const [unitId, setUnitId] = useState('');
  const [topicId, setTopicId] = useState('');
  const [difficulty, setDifficulty] = useState('Medium');
  const [numItems, setNumItems] = useState(5);
  const [customText, setCustomText] = useState('');
  const [questionPrompt, setQuestionPrompt] = useState('');
  const [studentAnswer, setStudentAnswer] = useState('');
  const [examDate, setExamDate] = useState('');
  const [hoursPerDay, setHoursPerDay] = useState(3);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [flipped, setFlipped] = useState({});
  const [toast, setToast] = useState(null);

  useEffect(() => {
    api.get('/subjects').then((d) => {
      const list = d.subjects || [];
      setSubjects(list);
      if (!subjectId && list.length) setSubjectId(String(list[0].id));
    });
  }, []);

  useEffect(() => {
    if (!subjectId) {
      setUnits([]);
      return;
    }
    api.get(`/subjects/${subjectId}`).then((d) => {
      setUnits(d.units || []);
      setUnitId('');
      setTopicId('');
    });
  }, [subjectId]);

  const selectedUnit = units.find((u) => String(u.id) === String(unitId));
  const topics = selectedUnit?.topics || [];

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  const runTool = async () => {
    setLoading(true);
    setResult(null);
    setFlipped({});
    try {
      const data = await api.post('/ai-tools/run', {
        tool_type: activeTool,
        subject_id: subjectId ? Number(subjectId) : null,
        unit_id: unitId ? Number(unitId) : null,
        topic_id: topicId ? Number(topicId) : null,
        difficulty,
        num_items: Number(numItems),
        custom_text: customText,
        question_prompt: questionPrompt,
        student_answer: studentAnswer,
        exam_date: examDate,
        hours_per_day: Number(hoursPerDay),
      });
      setResult(data);
      showToast('Generated successfully and saved to your history!');
    } catch (e) {
      showToast(e.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  const saveGeneratedQuiz = async () => {
    if (!result?.questions?.length || !subjectId) return;
    try {
      const qz = await api.post('/quizzes', {
        subject_id: Number(subjectId),
        unit_id: unitId ? Number(unitId) : null,
        title: result.title || 'AI Practice Quiz',
        description: 'Generated automatically from syllabus by EduPulse AI.',
        time_limit_min: 10,
        difficulty,
        is_ai_generated: true,
        questions: result.questions,
      });
      showToast('Quiz saved! Opening runner...');
      navigate(`/quizzes?run=${qz.id}`);
    } catch (e) {
      showToast(e.message, 'error');
    }
  };

  const currentToolMeta = TOOLS.find((t) => t.id === activeTool);

  return (
    <AppShell
      title="AI Learning Tools Suite"
      subtitle="10 syllabus-grounded tools for notes, summaries, flashcards, quizzes, study plans & answer grading"
    >
      <div className="grid xl:grid-cols-12 gap-6">
        {/* Tool Picker */}
        <div className="xl:col-span-3 grid grid-cols-2 xl:grid-cols-1 gap-2 h-fit">
          {TOOLS.map((t) => {
            const Icon = t.icon;
            const active = activeTool === t.id;
            return (
              <button
                key={t.id}
                onClick={() => {
                  setActiveTool(t.id);
                  setResult(null);
                }}
                className={`p-3 rounded-xl border text-left transition-all flex items-center gap-3 ${
                  active
                    ? 'bg-[var(--primary)] text-[var(--primary-text)] border-[var(--primary)] shadow-sm'
                    : 'theme-card hover:border-[var(--primary)]/60 p-3'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <div className="min-w-0">
                  <div className="text-xs font-semibold truncate">{t.name}</div>
                  <div className={`text-[10px] truncate hidden sm:block ${active ? 'opacity-85' : 'text-[var(--text-subtle)]'}`}>
                    {t.desc}
                  </div>
                </div>
              </button>
            );
          })}
        </div>

        {/* Workspace */}
        <div className="xl:col-span-9 space-y-5">
          <Card className="space-y-4">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <h2 className="text-lg font-bold text-[var(--text)] flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-[var(--primary)]" /> {currentToolMeta?.name}
                </h2>
                <p className="text-xs text-[var(--text-subtle)]">{currentToolMeta?.desc}</p>
              </div>
              <Badge tone="primary">Syllabus Grounded</Badge>
            </div>

            <div className="grid sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-[11px] font-medium text-[var(--text-subtle)] mb-1">Subject</label>
                <select value={subjectId} onChange={(e) => setSubjectId(e.target.value)} className="theme-input w-full px-3 py-2 text-xs">
                  {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} — {s.title}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[var(--text-subtle)] mb-1">Unit (optional)</label>
                <select value={unitId} onChange={(e) => setUnitId(e.target.value)} className="theme-input w-full px-3 py-2 text-xs">
                  <option value="">All Units</option>
                  {units.map((u) => <option key={u.id} value={u.id}>Unit {u.unit_number}: {u.title}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-medium text-[var(--text-subtle)] mb-1">Topic (optional)</label>
                <select value={topicId} onChange={(e) => setTopicId(e.target.value)} disabled={!topics.length} className="theme-input w-full px-3 py-2 text-xs disabled:opacity-50">
                  <option value="">All Topics</option>
                  {topics.map((tp) => <option key={tp.id} value={tp.id}>{tp.title}</option>)}
                </select>
              </div>
            </div>

            {/* Tool-specific inputs */}
            {activeTool === 'answer_evaluator' && (
              <div className="space-y-3">
                <input
                  value={questionPrompt}
                  onChange={(e) => setQuestionPrompt(e.target.value)}
                  placeholder="Enter the exam question (e.g., Explain BCNF vs 3NF)"
                  className="theme-input w-full px-3.5 py-2 text-sm"
                />
                <textarea
                  rows={4}
                  value={studentAnswer}
                  onChange={(e) => setStudentAnswer(e.target.value)}
                  placeholder="Paste your written answer here for AI rubric grading (0-10 marks)..."
                  className="theme-input w-full px-3.5 py-2.5 text-sm"
                />
              </div>
            )}

            {activeTool === 'study_planner' && (
              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-medium text-[var(--text-subtle)] mb-1">Target Exam Date</label>
                  <input type="date" value={examDate} onChange={(e) => setExamDate(e.target.value)} className="theme-input w-full px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-[var(--text-subtle)] mb-1">Study Hours / Day</label>
                  <input type="number" min="1" max="12" step="0.5" value={hoursPerDay} onChange={(e) => setHoursPerDay(e.target.value)} className="theme-input w-full px-3 py-2 text-sm" />
                </div>
              </div>
            )}

            {activeTool === 'pdf_summarizer' && (
              <textarea
                rows={4}
                value={customText}
                onChange={(e) => setCustomText(e.target.value)}
                placeholder="Optional: Paste PDF/lecture notes text here, or leave blank to summarize the selected subject/unit's uploaded materials..."
                className="theme-input w-full px-3.5 py-2.5 text-sm"
              />
            )}

            {['question_gen', 'flashcards', 'quiz', 'notes'].includes(activeTool) && (
              <div className="flex flex-wrap items-center gap-4">
                <div>
                  <label className="block text-[11px] font-medium text-[var(--text-subtle)] mb-1">Difficulty</label>
                  <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="theme-input px-3 py-1.5 text-xs">
                    <option>Easy</option>
                    <option>Medium</option>
                    <option>Hard</option>
                  </select>
                </div>
                {['question_gen', 'flashcards', 'quiz'].includes(activeTool) && (
                  <div>
                    <label className="block text-[11px] font-medium text-[var(--text-subtle)] mb-1">Number of Items</label>
                    <input type="number" min={2} max={10} value={numItems} onChange={(e) => setNumItems(e.target.value)} className="theme-input w-24 px-3 py-1.5 text-xs" />
                  </div>
                )}
              </div>
            )}

            <Button onClick={runTool} loading={loading}>
              <Sparkles className="w-4 h-4" /> Generate with EduPulse AI
            </Button>
          </Card>

          {/* Output Area */}
          {loading && <Card><Spinner label="Generating syllabus-grounded learning content..." /></Card>}

          {result && !loading && (
            <Card className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
                <h3 className="text-base font-bold text-[var(--text)]">{result.title}</h3>
                <div className="flex items-center gap-2">
                  <Badge tone="success">{result.ai_engine === 'gemini' ? 'Google Gemini' : 'Local RAG Engine'}</Badge>
                  {result.score !== undefined && <Badge tone="primary">Score: {result.score}/10</Badge>}
                </div>
              </div>

              {/* Interactive 3D Flashcards */}
              {activeTool === 'flashcards' && result.flashcards?.length > 0 && (
                <div className="grid sm:grid-cols-2 gap-4">
                  {result.flashcards.map((fc, idx) => {
                    const isFlip = !!flipped[idx];
                    return (
                      <div
                        key={idx}
                        onClick={() => setFlipped((p) => ({ ...p, [idx]: !p[idx] }))}
                        className="perspective h-44 cursor-pointer"
                      >
                        <div className={`preserve-3d relative w-full h-full ${isFlip ? 'rotate-y-180' : ''}`}>
                          <div className="backface-hidden absolute inset-0 rounded-2xl border border-[var(--border)] bg-[var(--primary-soft)]/55 p-5 flex flex-col justify-between">
                            <div className="flex justify-between text-[10px] font-semibold text-[var(--primary)]">
                              <span>CARD {idx + 1} · QUESTION</span>
                              <span>{fc.difficulty}</span>
                            </div>
                            <p className="text-sm font-bold text-[var(--text)] text-center">{fc.front}</p>
                            <div className="text-[10px] text-center text-[var(--text-subtle)] inline-flex items-center justify-center gap-1">
                              <RotateCcw className="w-3 h-3" /> Click to flip
                            </div>
                          </div>
                          <div className="backface-hidden rotate-y-180 absolute inset-0 rounded-2xl border border-[var(--primary)] bg-[var(--surface-2)] p-5 flex flex-col justify-between overflow-y-auto">
                            <span className="text-[10px] font-semibold text-[var(--success)]">ANSWER</span>
                            <p className="text-xs text-[var(--text)] leading-relaxed">{fc.back}</p>
                            <span className="text-[10px] text-[var(--text-subtle)]">Click to flip back</span>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Quiz Preview + Save & Start */}
              {activeTool === 'quiz' && result.questions?.length > 0 && (
                <div className="space-y-3">
                  <div className="flex justify-end">
                    <Button onClick={saveGeneratedQuiz}>
                      <ClipboardCheck className="w-4 h-4" /> Save & Start Interactive Quiz
                    </Button>
                  </div>
                  {result.questions.map((q, idx) => (
                    <div key={idx} className="p-4 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40 space-y-2">
                      <p className="text-sm font-semibold text-[var(--text)]">{idx + 1}. {q.question}</p>
                      <div className="grid sm:grid-cols-2 gap-2">
                        {q.options.map((opt, oi) => (
                          <div
                            key={oi}
                            className={`text-xs px-3 py-2 rounded-lg border ${
                              oi === q.correct_index
                                ? 'border-[var(--success)] bg-[var(--success-soft)] text-[var(--success)] font-medium'
                                : 'border-[var(--border)] text-[var(--text-muted)]'
                            }`}
                          >
                            {String.fromCharCode(65 + oi)}. {opt}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Standard Markdown Output */}
              {!['flashcards', 'quiz'].includes(activeTool) && <MarkdownView content={result.content} />}

              {result.citations?.length > 0 && (
                <div className="pt-3 border-t border-[var(--border)] flex flex-wrap gap-1.5">
                  <span className="text-[11px] font-semibold text-[var(--text-subtle)] mr-1">Sources:</span>
                  {result.citations.map((c, i) => (
                    <Badge key={i} tone="neutral">{c.source_title} · {c.unit_label}</Badge>
                  ))}
                </div>
              )}
            </Card>
          )}
        </div>
      </div>
      <Toast toast={toast} onClose={() => setToast(null)} />
    </AppShell>
  );
}
