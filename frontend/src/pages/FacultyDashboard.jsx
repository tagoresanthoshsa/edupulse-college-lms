import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookOpen,
  ClipboardCheck,
  FileText,
  HelpCircle,
  Plus,
  Upload,
  Users,
} from 'lucide-react';
import { api } from '../api';
import AppShell from '../components/AppShell';
import { Badge, Button, Card, Modal, Spinner, StatCard, Toast } from '../components/ui';

export default function FacultyDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState(null);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [iqOpen, setIqOpen] = useState(false);
  const [assignOpen, setAssignOpen] = useState(false);
  const [quizOpen, setQuizOpen] = useState(false);

  const [uploadForm, setUploadForm] = useState({ subject_id: '', title: '', material_type: 'notes', description: '', manual_text: '', file: null });
  const [iqForm, setIqForm] = useState({ subject_id: '', marks: 13, question: '', answer_outline: '', frequency_tag: 'High Probability' });
  const [assignForm, setAssignForm] = useState({ subject_id: '', title: '', description: '', due_date: '', max_marks: 20 });
  const [quizForm, setQuizForm] = useState({
    subject_id: '', title: '', time_limit_min: 10, difficulty: 'Medium',
    qText: '', optA: '', optB: '', optC: '', optD: '', correct_index: 0, explanation: '',
  });
  const [saving, setSaving] = useState(false);

  const notify = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  const load = async () => {
    setLoading(true);
    try {
      const d = await api.get('/dashboard/faculty');
      setData(d);
      const firstId = d.subjects?.[0]?.id ? String(d.subjects[0].id) : '';
      if (firstId) {
        setUploadForm((p) => ({ ...p, subject_id: p.subject_id || firstId }));
        setIqForm((p) => ({ ...p, subject_id: p.subject_id || firstId }));
        setAssignForm((p) => ({ ...p, subject_id: p.subject_id || firstId }));
        setQuizForm((p) => ({ ...p, subject_id: p.subject_id || firstId }));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const fd = new FormData();
      fd.append('subject_id', uploadForm.subject_id);
      fd.append('title', uploadForm.title);
      fd.append('material_type', uploadForm.material_type);
      fd.append('description', uploadForm.description);
      fd.append('manual_text', uploadForm.manual_text);
      if (uploadForm.file) fd.append('file', uploadForm.file);
      const res = await api.post('/materials/upload', fd);
      notify(`Uploaded & indexed ${res.chunks_indexed} RAG chunks!`);
      setUploadOpen(false);
      setUploadForm((p) => ({ ...p, title: '', description: '', manual_text: '', file: null }));
      load();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleAddIQ = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.post('/important-questions', { ...iqForm, subject_id: Number(iqForm.subject_id), marks: Number(iqForm.marks) });
      notify('Important question published!');
      setIqOpen(false);
      setIqForm((p) => ({ ...p, question: '', answer_outline: '' }));
      load();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleAddAssignment = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.post('/assignments', { ...assignForm, subject_id: Number(assignForm.subject_id), max_marks: Number(assignForm.max_marks) });
      notify('Assignment created!');
      setAssignOpen(false);
      setAssignForm((p) => ({ ...p, title: '', description: '' }));
      load();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleAddQuiz = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.post('/quizzes', {
        subject_id: Number(quizForm.subject_id),
        title: quizForm.title,
        time_limit_min: Number(quizForm.time_limit_min),
        difficulty: quizForm.difficulty,
        questions: [{
          question: quizForm.qText,
          options: [quizForm.optA, quizForm.optB, quizForm.optC, quizForm.optD],
          correct_index: Number(quizForm.correct_index),
          explanation: quizForm.explanation,
          marks: 1,
        }],
      });
      notify('Quiz published for students!');
      setQuizOpen(false);
      setQuizForm((p) => ({ ...p, title: '', qText: '', optA: '', optB: '', optC: '', optD: '', explanation: '' }));
      load();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <AppShell title="Faculty Workspace"><Spinner /></AppShell>;
  const { stats, subjects, student_progress, recent_uploads } = data;

  return (
    <AppShell title="Faculty Workspace" subtitle="Upload notes, index RAG materials, manage quizzes & monitor student progress">
      <div className="space-y-6">
        {/* Action Bar */}
        <div className="flex flex-wrap gap-2.5">
          <Button onClick={() => setUploadOpen(true)}><Upload className="w-4 h-4" /> Upload Material (PDF/PPT/DOCX)</Button>
          <Button variant="ghost" onClick={() => setIqOpen(true)}><HelpCircle className="w-4 h-4" /> Add Important Question</Button>
          <Button variant="ghost" onClick={() => setAssignOpen(true)}><Plus className="w-4 h-4" /> Create Assignment</Button>
          <Button variant="ghost" onClick={() => setQuizOpen(true)}><ClipboardCheck className="w-4 h-4" /> Create Quiz</Button>
        </div>

        {/* KPIs */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard icon={BookOpen} label="Assigned Subjects" value={stats.assigned_subjects} tone="primary" />
          <StatCard icon={FileText} label="Uploaded Materials" value={stats.total_materials} tone="success" />
          <StatCard icon={ClipboardCheck} label="Active Quizzes" value={stats.total_quizzes} tone="warning" />
          <StatCard icon={Users} label="Students Monitored" value={stats.students_monitored} tone="primary" />
        </div>

        <div className="grid xl:grid-cols-12 gap-6">
          {/* Student Progress Table */}
          <Card className="xl:col-span-7 overflow-hidden">
            <h3 className="text-base font-bold text-[var(--text)] mb-4">Student Learning Progress</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-[var(--surface-2)] text-[var(--text)]">
                  <tr>
                    <th className="px-3 py-2.5 font-semibold">Student</th>
                    <th className="px-3 py-2.5 font-semibold">Reg No</th>
                    <th className="px-3 py-2.5 font-semibold">Dept / Sem</th>
                    <th className="px-3 py-2.5 font-semibold">Topics Done</th>
                    <th className="px-3 py-2.5 font-semibold">Avg Quiz</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {student_progress.map((st) => (
                    <tr key={st.id} className="hover:bg-[var(--surface-2)]/40">
                      <td className="px-3 py-2.5 font-medium text-[var(--text)]">{st.name}</td>
                      <td className="px-3 py-2.5 text-[var(--text-subtle)]">{st.roll_number || '—'}</td>
                      <td className="px-3 py-2.5 text-[var(--text-muted)]">{st.department} · S{st.semester}</td>
                      <td className="px-3 py-2.5">{st.topics_completed}</td>
                      <td className="px-3 py-2.5">
                        <Badge tone={st.avg_quiz_score >= 75 ? 'success' : st.avg_quiz_score >= 50 ? 'warning' : 'neutral'}>
                          {st.avg_quiz_score}%
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {/* Recent Uploads */}
          <Card className="xl:col-span-5">
            <h3 className="text-base font-bold text-[var(--text)] mb-4">Recent Study Materials</h3>
            <div className="space-y-2.5">
              {recent_uploads.map((m) => (
                <div key={m.id} className="p-3 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-[var(--text)] truncate">{m.title}</div>
                    <div className="text-[11px] text-[var(--text-subtle)]">{m.subject_code} · {m.material_type.replace('_', ' ')}</div>
                  </div>
                  <Badge tone="neutral">{m.downloads} dl</Badge>
                </div>
              ))}
            </div>
            <Link to="/subjects" className="inline-block text-xs font-semibold text-[var(--primary)] mt-4 hover:underline">
              Manage all subject pages →
            </Link>
          </Card>
        </div>
      </div>

      {/* Upload Material Modal */}
      <Modal open={uploadOpen} onClose={() => setUploadOpen(false)} title="Upload Study Material (Auto-Indexed for AI RAG)">
        <form onSubmit={handleUpload} className="space-y-3">
          <select value={uploadForm.subject_id} onChange={(e) => setUploadForm({ ...uploadForm, subject_id: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
            {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} — {s.title}</option>)}
          </select>
          <input required placeholder="Material Title" value={uploadForm.title} onChange={(e) => setUploadForm({ ...uploadForm, title: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <select value={uploadForm.material_type} onChange={(e) => setUploadForm({ ...uploadForm, material_type: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
            <option value="notes">Lecture Notes</option>
            <option value="pdf">PDF Document</option>
            <option value="ppt">PPT / Slides</option>
            <option value="question_paper">Previous-Year Question Paper</option>
            <option value="reference_book">Reference Book</option>
            <option value="image">Diagram / Notes Image</option>
          </select>
          <input type="file" accept=".pdf,.ppt,.pptx,.doc,.docx,.txt,.md,.png,.jpg,.jpeg" onChange={(e) => setUploadForm({ ...uploadForm, file: e.target.files?.[0] || null })} className="theme-input w-full px-3 py-2 text-xs" />
          <textarea rows={3} placeholder="Optional: Paste notes/key summary text for instant RAG indexing" value={uploadForm.manual_text} onChange={(e) => setUploadForm({ ...uploadForm, manual_text: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <Button type="submit" loading={saving} className="w-full">Upload & Index for Chatbot</Button>
        </form>
      </Modal>

      {/* Important Question Modal */}
      <Modal open={iqOpen} onClose={() => setIqOpen(false)} title="Add Important Exam Question">
        <form onSubmit={handleAddIQ} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <select value={iqForm.subject_id} onChange={(e) => setIqForm({ ...iqForm, subject_id: e.target.value })} className="theme-input px-3 py-2 text-sm">
              {subjects.map((s) => <option key={s.id} value={s.id}>{s.code}</option>)}
            </select>
            <select value={iqForm.marks} onChange={(e) => setIqForm({ ...iqForm, marks: e.target.value })} className="theme-input px-3 py-2 text-sm">
              <option value={2}>2 Marks (Part-A)</option>
              <option value={13}>13 Marks (Part-B)</option>
              <option value={16}>16 Marks (Part-C)</option>
            </select>
          </div>
          <textarea required rows={3} placeholder="Question text..." value={iqForm.question} onChange={(e) => setIqForm({ ...iqForm, question: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <textarea rows={2} placeholder="Key answer outline / marking rubric" value={iqForm.answer_outline} onChange={(e) => setIqForm({ ...iqForm, answer_outline: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <Button type="submit" loading={saving} className="w-full">Publish Question</Button>
        </form>
      </Modal>

      {/* Assignment Modal */}
      <Modal open={assignOpen} onClose={() => setAssignOpen(false)} title="Create Assignment">
        <form onSubmit={handleAddAssignment} className="space-y-3">
          <select value={assignForm.subject_id} onChange={(e) => setAssignForm({ ...assignForm, subject_id: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
            {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} — {s.title}</option>)}
          </select>
          <input required placeholder="Assignment Title" value={assignForm.title} onChange={(e) => setAssignForm({ ...assignForm, title: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <textarea rows={2} placeholder="Instructions" value={assignForm.description} onChange={(e) => setAssignForm({ ...assignForm, description: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <input required type="date" value={assignForm.due_date} onChange={(e) => setAssignForm({ ...assignForm, due_date: e.target.value })} className="theme-input px-3 py-2 text-sm" />
            <input type="number" value={assignForm.max_marks} onChange={(e) => setAssignForm({ ...assignForm, max_marks: e.target.value })} className="theme-input px-3 py-2 text-sm" />
          </div>
          <Button type="submit" loading={saving} className="w-full">Create Assignment</Button>
        </form>
      </Modal>

      {/* Quiz Modal */}
      <Modal open={quizOpen} onClose={() => setQuizOpen(false)} title="Quick Quiz Builder">
        <form onSubmit={handleAddQuiz} className="space-y-3">
          <select value={quizForm.subject_id} onChange={(e) => setQuizForm({ ...quizForm, subject_id: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
            {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} — {s.title}</option>)}
          </select>
          <input required placeholder="Quiz Title" value={quizForm.title} onChange={(e) => setQuizForm({ ...quizForm, title: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <textarea required rows={2} placeholder="Question 1" value={quizForm.qText} onChange={(e) => setQuizForm({ ...quizForm, qText: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-2">
            <input required placeholder="Option A" value={quizForm.optA} onChange={(e) => setQuizForm({ ...quizForm, optA: e.target.value })} className="theme-input px-3 py-1.5 text-xs" />
            <input required placeholder="Option B" value={quizForm.optB} onChange={(e) => setQuizForm({ ...quizForm, optB: e.target.value })} className="theme-input px-3 py-1.5 text-xs" />
            <input required placeholder="Option C" value={quizForm.optC} onChange={(e) => setQuizForm({ ...quizForm, optC: e.target.value })} className="theme-input px-3 py-1.5 text-xs" />
            <input required placeholder="Option D" value={quizForm.optD} onChange={(e) => setQuizForm({ ...quizForm, optD: e.target.value })} className="theme-input px-3 py-1.5 text-xs" />
          </div>
          <select value={quizForm.correct_index} onChange={(e) => setQuizForm({ ...quizForm, correct_index: e.target.value })} className="theme-input w-full px-3 py-2 text-xs">
            <option value={0}>Correct: Option A</option>
            <option value={1}>Correct: Option B</option>
            <option value={2}>Correct: Option C</option>
            <option value={3}>Correct: Option D</option>
          </select>
          <input placeholder="Explanation" value={quizForm.explanation} onChange={(e) => setQuizForm({ ...quizForm, explanation: e.target.value })} className="theme-input w-full px-3 py-2 text-xs" />
          <Button type="submit" loading={saving} className="w-full">Publish Quiz</Button>
        </form>
      </Modal>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </AppShell>
  );
}
