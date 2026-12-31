import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  BookOpen,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Circle,
  ClipboardCheck,
  Download,
  FileText,
  HelpCircle,
  Sparkles,
} from 'lucide-react';
import { api } from '../api';
import AppShell from '../components/AppShell';
import MarkdownView from '../components/MarkdownView';
import { Badge, Button, Card, Modal, ProgressBar, Spinner } from '../components/ui';

export default function SubjectDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [subject, setSubject] = useState(null);
  const [tab, setTab] = useState('syllabus');
  const [openUnit, setOpenUnit] = useState(null);
  const [loading, setLoading] = useState(true);
  const [aiModal, setAiModal] = useState({ open: false, loading: false, title: '', content: '' });

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.get(`/subjects/${id}`);
      setSubject(data);
      if (data.units?.length && openUnit === null) setOpenUnit(data.units[0].id);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const toggleTopic = async (topicId) => {
    await api.post(`/topics/${topicId}/toggle-complete`, {});
    await load();
  };

  const explainWithAI = async (topic, unit) => {
    setAiModal({ open: true, loading: true, title: `AI Explanation: ${topic.title}`, content: '' });
    try {
      const res = await api.post('/ai-tools/run', {
        tool_type: 'explainer',
        subject_id: subject.id,
        unit_id: unit.id,
        topic_id: topic.id,
      });
      setAiModal({ open: true, loading: false, title: res.title, content: res.content });
    } catch (e) {
      setAiModal({ open: true, loading: false, title: 'Error', content: e.message });
    }
  };

  if (loading) return <AppShell title="Subject"><Spinner label="Loading subject syllabus & resources..." /></AppShell>;
  if (!subject) return <AppShell title="Subject"><Card>Subject not found.</Card></AppShell>;

  const tabs = [
    { id: 'syllabus', label: `Syllabus (${subject.units.length} Units)` },
    { id: 'materials', label: `Notes & Materials (${subject.materials.length})` },
    { id: 'important', label: `Important Questions (${subject.important_questions.length})` },
    { id: 'quizzes', label: `Practice Quizzes (${subject.quizzes.length})` },
  ];

  return (
    <AppShell
      title={`${subject.code} — ${subject.title}`}
      subtitle={`${subject.system_name} · ${subject.regulation_code} · Semester ${subject.semester} · ${subject.credits} Credits`}
    >
      <div className="space-y-6">
        <Link to="/subjects" className="inline-flex items-center gap-1.5 text-xs text-[var(--text-subtle)] hover:text-[var(--primary)]">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Subjects
        </Link>

        {/* Subject Hero */}
        <Card className="p-6">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-5">
            <div className="space-y-2 max-w-3xl">
              <div className="flex flex-wrap gap-2">
                <Badge tone="primary">{subject.code}</Badge>
                <Badge tone="success">{subject.regulation_code}</Badge>
                <Badge tone="neutral">{subject.subject_type}</Badge>
                <Badge tone="neutral">Faculty: {subject.faculty_name}</Badge>
              </div>
              <p className="text-sm text-[var(--text-muted)] leading-relaxed">{subject.description}</p>
              <div className="max-w-md pt-1 space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="text-[var(--text-subtle)]">Course Completion</span>
                  <span className="font-semibold text-[var(--primary)]">{subject.completed_topics}/{subject.topic_count} topics ({subject.progress_pct}%)</span>
                </div>
                <ProgressBar value={subject.progress_pct} />
              </div>
            </div>
            <div className="flex flex-wrap gap-2.5 shrink-0">
              <Button onClick={() => navigate(`/chatbot?subject=${subject.id}`)}>
                <Bot className="w-4 h-4" /> Ask AI About Subject
              </Button>
              <Button variant="ghost" onClick={() => navigate(`/ai-tools?subject=${subject.id}`)}>
                <Sparkles className="w-4 h-4" /> Generate Notes
              </Button>
            </div>
          </div>
        </Card>

        {/* Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-[var(--border)] pb-3">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`px-4 py-2 rounded-xl text-xs font-semibold transition-colors ${
                tab === t.id
                  ? 'bg-[var(--primary)] text-[var(--primary-text)]'
                  : 'bg-[var(--surface-2)] text-[var(--text-muted)] hover:text-[var(--text)]'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Tab: Syllabus */}
        {tab === 'syllabus' && (
          <div className="grid xl:grid-cols-12 gap-6">
            <div className="xl:col-span-8 space-y-3">
              {subject.units.map((u) => {
                const isOpen = openUnit === u.id;
                return (
                  <Card key={u.id} className="p-0 overflow-hidden">
                    <button
                      onClick={() => setOpenUnit(isOpen ? null : u.id)}
                      className="w-full px-5 py-4 flex items-center justify-between gap-4 text-left hover:bg-[var(--surface-2)]/50 transition-colors"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <Badge tone="primary">Unit {u.unit_number}</Badge>
                          <span className="text-[11px] text-[var(--text-subtle)]">{u.hours} Hours · {u.completed_count}/{u.total_count} done</span>
                        </div>
                        <h3 className="text-base font-bold text-[var(--text)] mt-1">{u.title}</h3>
                      </div>
                      {isOpen ? <ChevronUp className="w-5 h-5 text-[var(--text-subtle)]" /> : <ChevronDown className="w-5 h-5 text-[var(--text-subtle)]" />}
                    </button>
                    {isOpen && (
                      <div className="px-5 pb-5 border-t border-[var(--border)] space-y-3 pt-4">
                        {u.summary && <p className="text-xs text-[var(--text-muted)] italic">{u.summary}</p>}
                        {u.topics.map((topic) => (
                          <div key={topic.id} className="p-4 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/35 space-y-2">
                            <div className="flex items-start justify-between gap-3">
                              <button
                                onClick={() => toggleTopic(topic.id)}
                                className="flex items-start gap-2.5 text-left group flex-1"
                              >
                                {topic.is_completed ? (
                                  <CheckCircle2 className="w-5 h-5 text-[var(--success)] shrink-0 mt-0.5" />
                                ) : (
                                  <Circle className="w-5 h-5 text-[var(--text-subtle)] group-hover:text-[var(--primary)] shrink-0 mt-0.5" />
                                )}
                                <div>
                                  <h4 className={`text-sm font-semibold ${topic.is_completed ? 'line-through opacity-75' : 'text-[var(--text)]'}`}>
                                    {topic.title}
                                  </h4>
                                  <p className="text-xs text-[var(--text-muted)] mt-1 leading-relaxed">{topic.content_overview}</p>
                                </div>
                              </button>
                              <Badge tone="neutral">{topic.difficulty}</Badge>
                            </div>
                            {topic.key_points?.length > 0 && (
                              <div className="flex flex-wrap gap-1.5 pl-7">
                                {topic.key_points.map((kp) => (
                                  <span key={kp} className="text-[10px] px-2 py-0.5 rounded-full bg-[var(--primary-soft)] text-[var(--primary)]">
                                    {kp}
                                  </span>
                                ))}
                              </div>
                            )}
                            <div className="flex flex-wrap gap-2 pl-7 pt-1">
                              <button
                                onClick={() => explainWithAI(topic, u)}
                                className="text-xs font-medium text-[var(--primary)] hover:underline inline-flex items-center gap-1"
                              >
                                <Sparkles className="w-3.5 h-3.5" /> AI Explain
                              </button>
                              <button
                                onClick={() =>
                                  navigate(`/chatbot?subject=${subject.id}&unit=${u.id}&q=${encodeURIComponent(`Explain ${topic.title}`)}`)
                                }
                                className="text-xs font-medium text-[var(--text-muted)] hover:text-[var(--primary)] inline-flex items-center gap-1"
                              >
                                <Bot className="w-3.5 h-3.5" /> Ask AI
                              </button>
                              <button
                                onClick={() =>
                                  navigate(`/chatbot?subject=${subject.id}&unit=${u.id}&mode=13_mark&q=${encodeURIComponent(topic.title)}`)
                                }
                                className="text-xs font-medium text-[var(--text-muted)] hover:text-[var(--primary)]"
                              >
                                13-Mark Answer
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </Card>
                );
              })}
            </div>

            <div className="xl:col-span-4 space-y-4">
              <Card>
                <h3 className="text-sm font-bold text-[var(--text)] mb-2 flex items-center gap-2">
                  <BookOpen className="w-4 h-4 text-[var(--primary)]" /> Course Objectives
                </h3>
                <ul className="list-disc pl-4 space-y-1.5 text-xs text-[var(--text-muted)]">
                  {(subject.objectives || []).map((o, i) => <li key={i}>{o}</li>)}
                </ul>
              </Card>
              <Card>
                <h3 className="text-sm font-bold text-[var(--text)] mb-2">Course Outcomes (COs)</h3>
                <ul className="space-y-1.5 text-xs text-[var(--text-muted)]">
                  {(subject.outcomes || []).map((o, i) => <li key={i}>{o}</li>)}
                </ul>
              </Card>
              {subject.textbooks?.length > 0 && (
                <Card>
                  <h3 className="text-sm font-bold text-[var(--text)] mb-2">Prescribed Textbooks</h3>
                  <ul className="list-disc pl-4 space-y-1.5 text-xs text-[var(--text-muted)]">
                    {subject.textbooks.map((tb, i) => <li key={i}>{tb}</li>)}
                  </ul>
                </Card>
              )}
            </div>
          </div>
        )}

        {/* Tab: Materials */}
        {tab === 'materials' && (
          <div className="grid md:grid-cols-2 gap-4">
            {subject.materials.map((m) => (
              <Card key={m.id} className="flex flex-col gap-2.5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex gap-1.5">
                    <Badge tone="primary">{m.material_type.replace('_', ' ')}</Badge>
                    <Badge tone="neutral">{m.unit_label}</Badge>
                  </div>
                  <span className="text-[11px] text-[var(--text-subtle)]">{m.downloads} downloads</span>
                </div>
                <h3 className="text-sm font-bold text-[var(--text)]">{m.title}</h3>
                <p className="text-xs text-[var(--text-muted)] line-clamp-2">{m.text_preview || m.description}</p>
                <div className="pt-2 mt-auto border-t border-[var(--border)] flex items-center justify-between">
                  <span className="text-[11px] text-[var(--text-subtle)] inline-flex items-center gap-1">
                    <FileText className="w-3.5 h-3.5" /> {m.filename}
                  </span>
                  <div className="flex gap-2">
                    <a
                      href={`/api/materials/${m.id}/download`}
                      className="btn-primary px-3 py-1.5 text-xs font-medium inline-flex items-center gap-1"
                    >
                      <Download className="w-3.5 h-3.5" /> Download
                    </a>
                    <button
                      onClick={() =>
                        navigate(`/chatbot?subject=${subject.id}&unit=${m.unit_id || ''}&mode=summarize_pdf&q=${encodeURIComponent(`Summarize ${m.title}`)}`)
                      }
                      className="btn-ghost px-2.5 py-1.5 text-xs"
                    >
                      Summarize
                    </button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}

        {/* Tab: Important Questions */}
        {tab === 'important' && (
          <div className="space-y-3">
            {subject.important_questions.map((iq) => (
              <Card key={iq.id} className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex gap-2">
                    <Badge tone={iq.marks === 16 ? 'danger' : iq.marks === 13 ? 'warning' : 'primary'}>
                      {iq.marks} Marks
                    </Badge>
                    <Badge tone="success">{iq.frequency_tag}</Badge>
                    <Badge tone="neutral">{iq.exam_year}</Badge>
                  </div>
                  <button
                    onClick={() =>
                      navigate(`/chatbot?subject=${subject.id}&unit=${iq.unit_id || ''}&mode=${iq.marks}_mark&q=${encodeURIComponent(iq.question)}`)
                    }
                    className="text-xs font-semibold text-[var(--primary)] hover:underline inline-flex items-center gap-1"
                  >
                    <HelpCircle className="w-3.5 h-3.5" /> Generate Full {iq.marks}-Mark Answer
                  </button>
                </div>
                <p className="text-sm font-semibold text-[var(--text)]">{iq.question}</p>
                {iq.answer_outline && <p className="text-xs text-[var(--text-muted)]">Key Hint: {iq.answer_outline}</p>}
              </Card>
            ))}
          </div>
        )}

        {/* Tab: Quizzes */}
        {tab === 'quizzes' && (
          <div className="grid md:grid-cols-2 gap-4">
            {subject.quizzes.map((qz) => (
              <Card key={qz.id} className="flex flex-col gap-2.5">
                <div className="flex items-center justify-between">
                  <Badge tone="primary">{qz.difficulty}</Badge>
                  <span className="text-xs text-[var(--text-subtle)]">{qz.question_count} Qs · {qz.time_limit_min} min</span>
                </div>
                <h3 className="text-base font-bold text-[var(--text)]">{qz.title}</h3>
                <p className="text-xs text-[var(--text-muted)]">{qz.description}</p>
                <div className="pt-2">
                  <Link to={`/quizzes?run=${qz.id}`} className="btn-primary px-4 py-2 text-xs font-medium inline-flex items-center gap-1.5">
                    <ClipboardCheck className="w-4 h-4" /> Start Practice Quiz
                  </Link>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Inline AI Explanation Modal */}
      <Modal open={aiModal.open} onClose={() => setAiModal({ ...aiModal, open: false })} title={aiModal.title} maxWidth="max-w-2xl">
        {aiModal.loading ? <Spinner label="Generating grounded AI explanation..." /> : <MarkdownView content={aiModal.content} />}
      </Modal>
    </AppShell>
  );
}
