import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  BookOpen,
  Bot,
  CalendarClock,
  CheckCircle2,
  Clock,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api';
import AppShell from '../components/AppShell';
import { Badge, Button, Card, ProgressBar, Spinner, StatCard } from '../components/ui';

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get('/dashboard/student')
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <AppShell title="Student Dashboard"><Spinner label="Loading your academic dashboard..." /></AppShell>;
  if (error) return <AppShell title="Student Dashboard"><Card className="text-[var(--danger)]">{error}</Card></AppShell>;

  const { user, stats, enrolled_subjects, upcoming_assignments, recent_scores, recommended_topics, recent_activities } = data;

  return (
    <AppShell
      title={`Welcome back, ${user.full_name.split(' ')[0]} 👋`}
      subtitle={`${user.department_name || 'CSE'} · ${user.regulation_name || 'R2021'} · Semester ${user.semester}`}
    >
      <div className="space-y-6">
        {/* Hero Quick Bar */}
        <div className="theme-card p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-5"
             style={{ background: 'linear-gradient(135deg, var(--primary-soft) 0%, var(--surface) 70%)' }}>
          <div className="space-y-1.5">
            <div className="flex flex-wrap gap-2">
              <Badge tone="primary">{user.system_name || 'Anna University Affiliated'}</Badge>
              <Badge tone="neutral">Reg No: {user.roll_number || 'Not Set'}</Badge>
            </div>
            <h2 className="text-xl font-bold text-[var(--text)]">Ready to ace your upcoming semester exams?</h2>
            <p className="text-sm text-[var(--text-muted)]">
              You have completed <strong>{stats.completed_topics} of {stats.total_topics}</strong> syllabus topics ({stats.syllabus_completion_pct}%).
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5 shrink-0">
            <Link to="/chatbot"><Button><Bot className="w-4 h-4" /> Ask AI Tutor</Button></Link>
            <Link to="/ai-tools"><Button variant="ghost"><Sparkles className="w-4 h-4" /> AI Notes & Tools</Button></Link>
          </div>
        </div>

        {/* KPI Grid */}
        <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <StatCard icon={BookOpen} label="Enrolled Subjects" value={stats.enrolled_subjects} hint={`${user.department_code || 'CSE'} Curriculum`} tone="primary" />
          <StatCard icon={Target} label="Syllabus Completion" value={`${stats.syllabus_completion_pct}%`} hint={`${stats.completed_topics}/${stats.total_topics} topics done`} tone="success" />
          <StatCard icon={Award} label="Average Quiz Score" value={`${stats.avg_quiz_score}%`} hint={`${stats.quizzes_taken} attempts recorded`} tone="warning" />
          <StatCard icon={Bot} label="AI Questions Asked" value={stats.ai_questions_asked} hint="RAG-grounded answers" tone="primary" />
        </div>

        {/* Main 2-column layout */}
        <div className="grid xl:grid-cols-12 gap-6">
          {/* Enrolled Subjects */}
          <div className="xl:col-span-8 space-y-6">
            <Card>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-base font-bold text-[var(--text)]">Enrolled Subjects</h3>
                <Link to="/subjects" className="text-xs font-semibold text-[var(--primary)] inline-flex items-center gap-1 hover:underline">
                  View all <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                {enrolled_subjects.map((subj) => (
                  <Link
                    key={subj.id}
                    to={`/subjects/${subj.id}`}
                    className="p-4 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40 hover:border-[var(--primary)] transition-all flex flex-col gap-2.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone="primary">{subj.code}</Badge>
                      <span className="text-[11px] text-[var(--text-subtle)]">Sem {subj.semester} · {subj.credits} Cr</span>
                    </div>
                    <h4 className="font-semibold text-sm text-[var(--text)]">{subj.title}</h4>
                    <div className="space-y-1.5 mt-auto">
                      <div className="flex justify-between text-[11px] text-[var(--text-subtle)]">
                        <span>{subj.completed_topics}/{subj.topic_count} topics</span>
                        <span className="font-semibold text-[var(--primary)]">{subj.progress_pct}%</span>
                      </div>
                      <ProgressBar value={subj.progress_pct} />
                    </div>
                  </Link>
                ))}
              </div>
            </Card>

            {/* Quiz Score Trend */}
            <Card>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-base font-bold text-[var(--text)] flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-[var(--primary)]" /> Recent Quiz Scores
                </h3>
                <Link to="/quizzes" className="text-xs font-semibold text-[var(--primary)] hover:underline">Take a quiz</Link>
              </div>
              {recent_scores.length ? (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={recent_scores}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                      <XAxis dataKey="date" tick={{ fill: 'var(--text-subtle)', fontSize: 12 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: 'var(--text-subtle)', fontSize: 12 }} />
                      <Tooltip
                        contentStyle={{
                          background: 'var(--surface)',
                          border: '1px solid var(--border)',
                          borderRadius: '10px',
                          color: 'var(--text)',
                        }}
                      />
                      <Bar dataKey="percentage" name="Score %" fill="var(--primary)" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="text-sm text-[var(--text-subtle)] py-6 text-center">No quiz attempts yet. Start a practice quiz to see your score analytics.</p>
              )}
            </Card>
          </div>

          {/* Right Column */}
          <div className="xl:col-span-4 space-y-6">
            {/* Recommended Topics */}
            <Card>
              <h3 className="text-base font-bold text-[var(--text)] mb-3">Recommended Next Topics</h3>
              <div className="space-y-2.5">
                {recommended_topics.map((rt) => (
                  <Link
                    key={rt.topic_id}
                    to={`/chatbot?subject=${rt.subject_id}&unit=${rt.unit_id}&q=${encodeURIComponent(`Explain ${rt.topic_title} in simple English`)}`}
                    className="block p-3 rounded-xl border border-[var(--border)] hover:border-[var(--primary)] transition-colors"
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <Badge tone="primary">{rt.subject_code} · U{rt.unit_number}</Badge>
                      <span className="text-[10px] text-[var(--text-subtle)]">{rt.difficulty}</span>
                    </div>
                    <p className="text-xs font-semibold text-[var(--text)]">{rt.topic_title}</p>
                    <p className="text-[11px] text-[var(--primary)] mt-1">Click to learn with AI →</p>
                  </Link>
                ))}
              </div>
            </Card>

            {/* Upcoming Assignments */}
            <Card>
              <h3 className="text-base font-bold text-[var(--text)] mb-3 flex items-center gap-2">
                <CalendarClock className="w-4 h-4 text-[var(--warning)]" /> Upcoming Assignments
              </h3>
              <div className="space-y-2.5">
                {upcoming_assignments.map((a) => (
                  <div key={a.id} className="p-3 rounded-xl bg-[var(--surface-2)]/60 border border-[var(--border)]">
                    <div className="flex items-center justify-between text-[11px] mb-1">
                      <span className="font-semibold text-[var(--primary)]">{a.subject_code}</span>
                      <span className="text-[var(--warning)] font-medium">Due {a.due_date}</span>
                    </div>
                    <p className="text-xs font-medium text-[var(--text)]">{a.title}</p>
                    <p className="text-[11px] text-[var(--text-subtle)] mt-1">Max Marks: {a.max_marks}</p>
                  </div>
                ))}
              </div>
            </Card>

            {/* Recent Activity */}
            <Card>
              <h3 className="text-base font-bold text-[var(--text)] mb-3 flex items-center gap-2">
                <Clock className="w-4 h-4 text-[var(--text-subtle)]" /> Recent Activity
              </h3>
              <div className="space-y-2.5">
                {recent_activities.slice(0, 5).map((act) => (
                  <div key={act.id} className="flex items-start gap-2.5 text-xs">
                    <CheckCircle2 className="w-4 h-4 text-[var(--success)] shrink-0 mt-0.5" />
                    <span className="text-[var(--text-muted)]">{act.details}</span>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
