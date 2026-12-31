import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Award, BookOpen, Calendar, Sparkles, TrendingUp } from 'lucide-react';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api';
import AppShell from '../components/AppShell';
import MarkdownView from '../components/MarkdownView';
import { Badge, Card, ProgressBar, Spinner, StatCard } from '../components/ui';

export default function ProgressPage() {
  const [data, setData] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get('/progress'), api.get('/ai-tools/history')])
      .then(([p, h]) => {
        setData(p);
        setHistory(h.history || []);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <AppShell title="Learning Progress"><Spinner /></AppShell>;

  const totalTopics = data.subjects.reduce((acc, s) => acc + s.topic_count, 0);
  const doneTopics = data.subjects.reduce((acc, s) => acc + s.completed_topics, 0);
  const overall = totalTopics ? Math.round((doneTopics / totalTopics) * 100) : 0;

  return (
    <AppShell title="Student Progress Tracker" subtitle="Syllabus completion matrix, quiz trends, study plans & saved AI notes">
      <div className="space-y-6">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard icon={BookOpen} label="Overall Mastery" value={`${overall}%`} hint={`${doneTopics}/${totalTopics} topics`} tone="primary" />
          <StatCard icon={Award} label="Quizzes Completed" value={data.score_trend.length} tone="success" />
          <StatCard icon={Sparkles} label="AI Notes & Artifacts" value={data.generated_count} tone="warning" />
          <StatCard icon={Calendar} label="Saved Study Plans" value={data.study_plans.length} tone="primary" />
        </div>

        <div className="grid xl:grid-cols-12 gap-6">
          <Card className="xl:col-span-6 space-y-3">
            <h3 className="text-base font-bold text-[var(--text)]">Subject-Wise Completion</h3>
            <div className="space-y-3">
              {data.subjects.map((s) => (
                <Link key={s.id} to={`/subjects/${s.id}`} className="block space-y-1 hover:opacity-85">
                  <div className="flex justify-between text-xs">
                    <span className="font-semibold text-[var(--text)]">{s.code} — {s.title}</span>
                    <span className="text-[var(--primary)] font-bold">{s.progress_pct}%</span>
                  </div>
                  <ProgressBar value={s.progress_pct} />
                </Link>
              ))}
            </div>
          </Card>

          <Card className="xl:col-span-6">
            <h3 className="text-base font-bold text-[var(--text)] mb-4 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-[var(--primary)]" /> Quiz Performance Trend
            </h3>
            {data.score_trend.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.score_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="date" tick={{ fill: 'var(--text-subtle)', fontSize: 12 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: 'var(--text-subtle)', fontSize: 12 }} />
                    <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: '10px', color: 'var(--text)' }} />
                    <Line type="monotone" dataKey="percentage" name="Score %" stroke="var(--primary)" strokeWidth={3} dot={{ r: 5 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-sm text-[var(--text-subtle)] py-10 text-center">Complete a quiz to track your improvement curve.</p>
            )}
          </Card>
        </div>

        {/* Saved AI Notes History */}
        <Card className="space-y-3">
          <h3 className="text-base font-bold text-[var(--text)]">Saved AI Notes, Summaries & Evaluations ({history.length})</h3>
          {history.length === 0 ? (
            <p className="text-xs text-[var(--text-subtle)]">Use the AI Learning Tools suite to save notes, summaries, and evaluations here.</p>
          ) : (
            <div className="grid md:grid-cols-2 gap-4">
              {history.slice(0, 6).map((h) => (
                <div key={h.id} className="p-4 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40 space-y-2 max-h-60 overflow-y-auto">
                  <div className="flex items-center justify-between gap-2">
                    <Badge tone="primary">{h.tool_type.replace('_', ' ')}</Badge>
                    <span className="text-[10px] text-[var(--text-subtle)]">{h.created_at?.slice(0, 10)}</span>
                  </div>
                  <h4 className="text-xs font-bold text-[var(--text)]">{h.title}</h4>
                  <div className="text-xs"><MarkdownView content={h.content} /></div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
