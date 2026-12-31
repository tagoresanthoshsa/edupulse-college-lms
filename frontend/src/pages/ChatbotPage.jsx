import React, { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  AlertTriangle,
  BookOpen,
  Bot,
  CheckCircle2,
  Loader2,
  MessageSquarePlus,
  Send,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { api } from '../api';
import AppShell from '../components/AppShell';
import MarkdownView from '../components/MarkdownView';
import { Badge, Button, Card } from '../components/ui';

const MODES = [
  { id: 'standard', label: 'Standard' },
  { id: 'simple', label: 'Simple English' },
  { id: 'step_by_step', label: 'Step-by-Step' },
  { id: 'examples', label: 'Examples' },
  { id: '2_mark', label: '2-Mark' },
  { id: '13_mark', label: '13-Mark' },
  { id: '16_mark', label: '16-Mark' },
  { id: 'exam_notes', label: 'Exam Notes' },
  { id: 'summarize_pdf', label: 'PDF Summary' },
];

const QUICK_PROMPTS = [
  'Explain AVL tree rotations for 13 marks',
  'Compare 3NF vs BCNF with an example',
  'What is TCP congestion control AIMD?',
  'Explain A* admissible heuristic simply',
  'What is the revaluation fee and hostel timing?',
];

export default function ChatbotPage() {
  const [searchParams] = useSearchParams();
  const [subjects, setSubjects] = useState([]);
  const [units, setUnits] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [aiStatus, setAiStatus] = useState(null);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [subjectId, setSubjectId] = useState(searchParams.get('subject') || '');
  const [unitId, setUnitId] = useState(searchParams.get('unit') || '');
  const [mode, setMode] = useState(searchParams.get('mode') || 'standard');
  const [input, setInput] = useState(searchParams.get('q') || '');
  const [sending, setSending] = useState(false);
  const bottomRef = useRef(null);

  const loadSessions = async () => {
    const d = await api.get('/chat/sessions');
    setSessions(d.sessions || []);
    setAiStatus(d.ai_status || null);
  };

  useEffect(() => {
    api.get('/subjects').then((d) => setSubjects(d.subjects || [])).catch(() => {});
    loadSessions().catch(() => {});
  }, []);

  useEffect(() => {
    if (!subjectId) {
      setUnits([]);
      setUnitId('');
      return;
    }
    api.get(`/subjects/${subjectId}`)
      .then((d) => setUnits(d.units || []))
      .catch(() => setUnits([]));
  }, [subjectId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const openSession = async (sid) => {
    setActiveSessionId(sid);
    const data = await api.get(`/chat/sessions/${sid}`);
    setMessages(data.messages || []);
    if (data.subject_id) setSubjectId(String(data.subject_id));
    if (data.unit_id) setUnitId(String(data.unit_id));
    if (data.mode) setMode(data.mode);
  };

  const newChat = () => {
    setActiveSessionId(null);
    setMessages([]);
  };

  const deleteSession = async (e, sid) => {
    e.stopPropagation();
    await api.delete(`/chat/sessions/${sid}`);
    if (activeSessionId === sid) newChat();
    loadSessions();
  };

  const sendMessage = async (textOverride) => {
    const question = (textOverride ?? input).trim();
    if (!question || sending) return;
    setInput('');
    setSending(true);
    const tempUser = { id: `tmp-${Date.now()}`, role: 'user', content: question, mode };
    setMessages((prev) => [...prev, tempUser]);

    try {
      const res = await api.post('/chat/ask', {
        session_id: activeSessionId,
        subject_id: subjectId ? Number(subjectId) : null,
        unit_id: unitId ? Number(unitId) : null,
        mode,
        question,
      });
      setActiveSessionId(res.session_id);
      setMessages((prev) => [...prev, res.message]);
      loadSessions();
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `**Error:** ${err.message}`,
          grounded: false,
          citations: [],
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <AppShell
      title="AI Education Chatbot"
      subtitle="Grounded in official syllabus units & faculty-uploaded PDFs with Anna University exam formatting"
    >
      <div className="grid lg:grid-cols-12 gap-5 h-[calc(100vh-140px)] min-h-[600px]">
        {/* Left: Chat History */}
        <Card className="hidden lg:flex lg:col-span-3 flex-col p-4 overflow-hidden">
          <Button onClick={newChat} className="w-full mb-3">
            <MessageSquarePlus className="w-4 h-4" /> New Conversation
          </Button>
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-subtle)] mb-2 px-1">
            Recent Chats
          </div>
          <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
            {sessions.length === 0 ? (
              <p className="text-xs text-[var(--text-subtle)] p-2">Your academic chat history appears here.</p>
            ) : (
              sessions.map((s) => (
                <div
                  key={s.id}
                  onClick={() => openSession(s.id)}
                  className={`group p-2.5 rounded-xl cursor-pointer flex items-center justify-between gap-2 text-xs transition-colors ${
                    activeSessionId === s.id
                      ? 'bg-[var(--primary-soft)] text-[var(--primary)] font-semibold'
                      : 'hover:bg-[var(--surface-2)] text-[var(--text-muted)]'
                  }`}
                >
                  <div className="min-w-0 flex-1">
                    <div className="truncate">{s.title}</div>
                    <div className="text-[10px] opacity-70">{s.message_count} msgs · {s.mode.replace('_', ' ')}</div>
                  </div>
                  <button
                    onClick={(e) => deleteSession(e, s.id)}
                    className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-[var(--danger-soft)] hover:text-[var(--danger)]"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
          {aiStatus && (
            <div className="mt-3 pt-3 border-t border-[var(--border)] text-[11px] text-[var(--text-subtle)]">
              <div className="font-semibold text-[var(--text)] flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-[var(--primary)]" />
                {aiStatus.gemini_configured ? 'Live Gemini + RAG' : 'Local Grounded RAG'}
              </div>
              <p className="mt-0.5 text-[10px] leading-snug">
                {aiStatus.gemini_configured ? `Model: ${aiStatus.model}` : 'Set GEMINI_API_KEY in backend/.env for live Gemini LLM.'}
              </p>
            </div>
          )}
        </Card>

        {/* Main Chat Panel */}
        <Card className="lg:col-span-9 flex flex-col p-0 overflow-hidden">
          {/* Scope & Mode Controls */}
          <div className="p-3.5 border-b border-[var(--border)] space-y-2.5 bg-[var(--surface-2)]/40">
            <div className="flex flex-wrap items-center gap-2.5">
              <select
                value={subjectId}
                onChange={(e) => setSubjectId(e.target.value)}
                className="theme-input px-3 py-1.5 text-xs flex-1 min-w-[180px]"
              >
                <option value="">All Subjects (Global RAG Search)</option>
                {subjects.map((s) => (
                  <option key={s.id} value={s.id}>{s.code} — {s.title}</option>
                ))}
              </select>
              <select
                value={unitId}
                onChange={(e) => setUnitId(e.target.value)}
                disabled={!units.length}
                className="theme-input px-3 py-1.5 text-xs min-w-[160px] disabled:opacity-50"
              >
                <option value="">All Units</option>
                {units.map((u) => (
                  <option key={u.id} value={u.id}>Unit {u.unit_number}: {u.title}</option>
                ))}
              </select>
              <Button variant="ghost" onClick={newChat} className="lg:hidden px-3 py-1.5 text-xs">
                New
              </Button>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {MODES.map((m) => (
                <button
                  key={m.id}
                  onClick={() => setMode(m.id)}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-medium transition-colors ${
                    mode === m.id
                      ? 'bg-[var(--primary)] text-[var(--primary-text)]'
                      : 'bg-[var(--surface)] border border-[var(--border)] text-[var(--text-muted)] hover:border-[var(--primary)]'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          {/* Messages Feed */}
          <div className="flex-1 overflow-y-auto p-5 space-y-5">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-xl mx-auto gap-4">
                <div className="w-14 h-14 rounded-2xl bg-[var(--primary-soft)] text-[var(--primary)] flex items-center justify-center">
                  <Bot className="w-7 h-7" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-[var(--text)]">Ask anything from your syllabus or notes</h2>
                  <p className="text-xs text-[var(--text-muted)] mt-1">
                    I cite verified syllabus units and faculty uploads, format 2/13/16-mark answers, and honestly flag missing university-specific info.
                  </p>
                </div>
                <div className="flex flex-wrap justify-center gap-2 pt-1">
                  {QUICK_PROMPTS.map((q) => (
                    <button
                      key={q}
                      onClick={() => sendMessage(q)}
                      className="text-xs px-3 py-1.5 rounded-full border border-[var(--border)] bg-[var(--surface-2)]/70 hover:border-[var(--primary)] text-[var(--text-muted)] transition-colors"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  {m.role === 'user' ? (
                    <div
                      className="max-w-[82%] px-4 py-3 rounded-2xl rounded-tr-sm text-sm shadow-sm"
                      style={{ background: 'var(--primary)', color: 'var(--primary-text)' }}
                    >
                      {m.content}
                    </div>
                  ) : (
                    <div className="max-w-[92%] space-y-2">
                      <div className="flex flex-wrap items-center gap-2 text-[11px]">
                        <span className="font-semibold text-[var(--text)] inline-flex items-center gap-1">
                          <Bot className="w-3.5 h-3.5 text-[var(--primary)]" /> EduPulse AI
                        </span>
                        {m.grounded ? (
                          <Badge tone="success"><CheckCircle2 className="w-3 h-3" /> Grounded in Sources</Badge>
                        ) : (
                          <Badge tone="warning"><AlertTriangle className="w-3 h-3" /> Not in Uploaded Sources</Badge>
                        )}
                        {m.mode && <Badge tone="neutral">{m.mode.replace('_', ' ')}</Badge>}
                      </div>
                      <div className="p-4 rounded-2xl rounded-tl-sm border border-[var(--border)] bg-[var(--surface-2)]/50">
                        <MarkdownView content={m.content} />
                      </div>
                      {m.citations?.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 pl-1">
                          {m.citations.map((c, idx) => (
                            <span
                              key={idx}
                              title={c.excerpt}
                              className="inline-flex items-center gap-1 text-[10px] px-2.5 py-1 rounded-full bg-[var(--primary-soft)] text-[var(--primary)] border border-[var(--primary)]/20"
                            >
                              <BookOpen className="w-3 h-3" />
                              {c.source_title} ({c.unit_label})
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))
            )}
            {sending && (
              <div className="flex items-center gap-2 text-xs text-[var(--text-subtle)]">
                <Loader2 className="w-4 h-4 animate-spin text-[var(--primary)]" />
                Retrieving syllabus chunks & generating answer...
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input Area */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="p-3.5 border-t border-[var(--border)] flex items-center gap-2.5 bg-[var(--surface)]"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={`Ask a question (${mode.replace('_', '-')} mode)...`}
              className="theme-input flex-1 px-4 py-2.5 text-sm"
            />
            <Button type="submit" loading={sending} disabled={!input.trim()} className="px-5 py-2.5">
              <Send className="w-4 h-4" />
              <span className="hidden sm:inline">Send</span>
            </Button>
          </form>
        </Card>
      </div>
    </AppShell>
  );
}
