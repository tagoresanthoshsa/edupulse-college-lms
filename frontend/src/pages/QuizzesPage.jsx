import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Award, CheckCircle2, ClipboardCheck, Clock, XCircle } from 'lucide-react';
import { api } from '../api';
import AppShell from '../components/AppShell';
import { Badge, Button, Card, Spinner } from '../components/ui';

export default function QuizzesPage() {
  const [searchParams] = useSearchParams();
  const [quizzes, setQuizzes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [answers, setAnswers] = useState([]);
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const loadList = async () => {
    setLoading(true);
    try {
      const d = await api.get('/quizzes');
      setQuizzes(d.quizzes || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadList();
    const runId = searchParams.get('run');
    if (runId) startQuiz(Number(runId));
  }, []);

  const startQuiz = async (quizId) => {
    setResult(null);
    const q = await api.get(`/quizzes/${quizId}`);
    setActiveQuiz(q);
    setAnswers(new Array(q.questions.length).fill(-1));
  };

  const submitQuiz = async () => {
    if (!activeQuiz) return;
    setSubmitting(true);
    try {
      const res = await api.post(`/quizzes/${activeQuiz.id}/submit`, { answers });
      setResult(res);
      loadList();
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !activeQuiz) return <AppShell title="Quizzes & Practice Tests"><Spinner /></AppShell>;

  return (
    <AppShell
      title="Quizzes & Practice Assessments"
      subtitle="Test your mastery across CSE units with instant rubric feedback and score tracking"
    >
      {!activeQuiz ? (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
          {quizzes.map((qz) => (
            <Card key={qz.id} className="flex flex-col gap-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex gap-1.5">
                  <Badge tone="primary">{qz.subject_code}</Badge>
                  <Badge tone="neutral">{qz.difficulty}</Badge>
                </div>
                {qz.is_ai_generated && <Badge tone="success">AI Generated</Badge>}
              </div>
              <h3 className="text-base font-bold text-[var(--text)]">{qz.title}</h3>
              <p className="text-xs text-[var(--text-muted)] flex-1">{qz.description}</p>
              <div className="flex items-center justify-between text-xs text-[var(--text-subtle)]">
                <span className="inline-flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> {qz.time_limit_min} min · {qz.question_count} Qs</span>
                {qz.best_score !== null && (
                  <span className="inline-flex items-center gap-1 font-semibold text-[var(--success)]">
                    <Award className="w-3.5 h-3.5" /> Best: {qz.best_score}%
                  </span>
                )}
              </div>
              <Button onClick={() => startQuiz(qz.id)} className="w-full mt-1">
                <ClipboardCheck className="w-4 h-4" /> {qz.attempts_count > 0 ? 'Retake Quiz' : 'Start Quiz'}
              </Button>
            </Card>
          ))}
        </div>
      ) : (
        <div className="max-w-3xl mx-auto space-y-5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-bold text-[var(--text)]">{activeQuiz.title}</h2>
              <p className="text-xs text-[var(--text-subtle)]">{activeQuiz.questions.length} Questions · {activeQuiz.time_limit_min} min suggested</p>
            </div>
            <Button variant="ghost" onClick={() => { setActiveQuiz(null); setResult(null); }}>
              Back to Quizzes
            </Button>
          </div>

          {result ? (
            <div className="space-y-4">
              <Card className="p-6 text-center space-y-2 border-[var(--primary)]">
                <Badge tone={result.percentage >= 70 ? 'success' : 'warning'} className="mx-auto">
                  {result.percentage >= 70 ? 'Great Performance!' : 'Keep Practicing!'}
                </Badge>
                <div className="text-4xl font-extrabold text-[var(--primary)]">{result.percentage}%</div>
                <p className="text-sm text-[var(--text-muted)]">You scored <strong>{result.score} / {result.total_marks}</strong> marks.</p>
                <div className="pt-2 flex justify-center gap-3">
                  <Button onClick={() => startQuiz(activeQuiz.id)}>Retry Quiz</Button>
                  <Button variant="ghost" onClick={() => { setActiveQuiz(null); setResult(null); }}>All Quizzes</Button>
                </div>
              </Card>

              {result.review.map((item, idx) => (
                <Card key={item.question_id} className="space-y-2.5">
                  <div className="flex items-start gap-2.5">
                    {item.is_correct ? (
                      <CheckCircle2 className="w-5 h-5 text-[var(--success)] shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="w-5 h-5 text-[var(--danger)] shrink-0 mt-0.5" />
                    )}
                    <p className="text-sm font-semibold text-[var(--text)]">{idx + 1}. {item.question}</p>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2 pl-7">
                    {item.options.map((opt, oi) => {
                      const isCorrect = oi === item.correct_index;
                      const isChosenWrong = oi === item.chosen_index && !isCorrect;
                      return (
                        <div
                          key={oi}
                          className={`text-xs px-3 py-2 rounded-lg border ${
                            isCorrect
                              ? 'border-[var(--success)] bg-[var(--success-soft)] text-[var(--success)] font-medium'
                              : isChosenWrong
                                ? 'border-[var(--danger)] bg-[var(--danger-soft)] text-[var(--danger)]'
                                : 'border-[var(--border)] text-[var(--text-muted)]'
                          }`}
                        >
                          {String.fromCharCode(65 + oi)}. {opt}
                        </div>
                      );
                    })}
                  </div>
                  {item.explanation && (
                    <p className="text-xs text-[var(--text-muted)] pl-7 pt-1 italic">Explanation: {item.explanation}</p>
                  )}
                </Card>
              ))}
            </div>
          ) : (
            <div className="space-y-4">
              {activeQuiz.questions.map((q, qi) => (
                <Card key={q.id} className="space-y-3">
                  <p className="text-sm font-semibold text-[var(--text)]">{qi + 1}. {q.question}</p>
                  <div className="grid sm:grid-cols-2 gap-2.5">
                    {q.options.map((opt, oi) => {
                      const selected = answers[qi] === oi;
                      return (
                        <button
                          key={oi}
                          onClick={() => setAnswers((prev) => prev.map((v, i) => (i === qi ? oi : v)))}
                          className={`text-left text-xs px-3.5 py-2.5 rounded-xl border transition-all ${
                            selected
                              ? 'border-[var(--primary)] bg-[var(--primary-soft)] text-[var(--primary)] font-semibold'
                              : 'border-[var(--border)] hover:border-[var(--primary)]/50 text-[var(--text-muted)]'
                          }`}
                        >
                          {String.fromCharCode(65 + oi)}. {opt}
                        </button>
                      );
                    })}
                  </div>
                </Card>
              ))}
              <Button onClick={submitQuiz} loading={submitting} className="w-full py-3">
                Submit Quiz & View Explanations
              </Button>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
