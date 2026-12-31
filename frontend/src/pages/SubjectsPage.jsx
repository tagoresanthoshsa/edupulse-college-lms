import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, BookOpen, Bot, FileText, Search } from 'lucide-react';
import { api } from '../api';
import AppShell from '../components/AppShell';
import { Badge, Card, EmptyState, ProgressBar, Spinner } from '../components/ui';

export default function SubjectsPage() {
  const [meta, setMeta] = useState({ systems: [], regulations: [], departments: [] });
  const [subjects, setSubjects] = useState([]);
  const [filters, setFilters] = useState({ system_code: '', regulation_id: '', department_id: '', semester: '', search: '' });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/meta').then(setMeta).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v) params.set(k, v);
    });
    api.get(`/subjects?${params.toString()}`)
      .then((d) => setSubjects(d.subjects || []))
      .finally(() => setLoading(false));
  }, [filters]);

  return (
    <AppShell title="Subjects & Official Syllabi" subtitle="Browse Anna University affiliated and Autonomous college curricula">
      <div className="space-y-6">
        {/* Filter Bar */}
        <Card className="p-4">
          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <div className="relative lg:col-span-2">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-subtle)]" />
              <input
                value={filters.search}
                onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                placeholder="Search course code or subject name..."
                className="theme-input w-full pl-9 pr-3 py-2 text-sm"
              />
            </div>
            <select
              value={filters.system_code}
              onChange={(e) => setFilters({ ...filters, system_code: e.target.value })}
              className="theme-input px-3 py-2 text-sm"
            >
              <option value="">All Systems</option>
              {meta.systems.map((s) => <option key={s.id} value={s.code}>{s.name}</option>)}
            </select>
            <select
              value={filters.regulation_id}
              onChange={(e) => setFilters({ ...filters, regulation_id: e.target.value })}
              className="theme-input px-3 py-2 text-sm"
            >
              <option value="">All Regulations</option>
              {meta.regulations.map((r) => <option key={r.id} value={r.id}>{r.code} ({r.academic_year})</option>)}
            </select>
            <select
              value={filters.semester}
              onChange={(e) => setFilters({ ...filters, semester: e.target.value })}
              className="theme-input px-3 py-2 text-sm"
            >
              <option value="">All Semesters</option>
              {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => <option key={s} value={s}>Semester {s}</option>)}
            </select>
          </div>
        </Card>

        {loading ? (
          <Spinner label="Loading subjects..." />
        ) : subjects.length === 0 ? (
          <EmptyState
            icon={BookOpen}
            title="No subjects match your filters"
            description="Try clearing the semester or regulation filter to view all available CSE courses."
          />
        ) : (
          <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
            {subjects.map((s) => (
              <Card key={s.id} className="flex flex-col gap-3 hover:border-[var(--primary)]/60 transition-colors">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge tone="primary">{s.code}</Badge>
                    <Badge tone={s.system_code === 'autonomous' ? 'warning' : 'success'}>
                      {s.regulation_code}
                    </Badge>
                  </div>
                  <span className="text-xs text-[var(--text-subtle)]">Sem {s.semester} · {s.credits} Cr</span>
                </div>
                <div>
                  <h3 className="text-base font-bold text-[var(--text)]">{s.title}</h3>
                  <p className="text-xs text-[var(--text-muted)] mt-1 line-clamp-2">{s.description}</p>
                </div>
                <div className="flex items-center gap-4 text-xs text-[var(--text-subtle)]">
                  <span className="inline-flex items-center gap-1"><FileText className="w-3.5 h-3.5" /> {s.unit_count} Units · {s.topic_count} Topics</span>
                  <span>{s.material_count} Files</span>
                </div>
                <div className="space-y-1">
                  <div className="flex justify-between text-[11px]">
                    <span className="text-[var(--text-subtle)]">Your Progress</span>
                    <span className="font-semibold text-[var(--primary)]">{s.progress_pct}%</span>
                  </div>
                  <ProgressBar value={s.progress_pct} />
                </div>
                <div className="pt-3 mt-auto border-t border-[var(--border)] flex items-center justify-between gap-2">
                  <Link
                    to={`/subjects/${s.id}`}
                    className="btn-primary px-3.5 py-1.5 text-xs font-medium inline-flex items-center gap-1.5"
                  >
                    Open Subject <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                  <Link
                    to={`/chatbot?subject=${s.id}`}
                    className="btn-ghost px-3 py-1.5 text-xs font-medium inline-flex items-center gap-1"
                  >
                    <Bot className="w-3.5 h-3.5" /> Ask AI
                  </Link>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
