import React, { useEffect, useState } from 'react';
import { CheckCircle2, FileText, Plus, Upload, XCircle } from 'lucide-react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import AppShell from '../components/AppShell';
import { Badge, Button, Card, Spinner, Toast } from '../components/ui';

export default function SyllabusManagerPage() {
  const { user } = useAuth();
  const [meta, setMeta] = useState({ systems: [], regulations: [], departments: [] });
  const [uploads, setUploads] = useState([]);
  const [loading, setLoading] = useState(true);
  const [extracting, setExtracting] = useState(false);
  const [toast, setToast] = useState(null);

  const [form, setForm] = useState({
    title: '',
    system_id: '',
    regulation_id: '',
    department_id: '',
    semester: 4,
    raw_text_input: '',
    file: null,
  });

  const [activeDraft, setActiveDraft] = useState(null);

  const notify = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 4000);
  };

  const load = async () => {
    setLoading(true);
    try {
      const [m, u] = await Promise.all([api.get('/meta'), api.get('/syllabus-uploads')]);
      setMeta(m);
      setUploads(u.uploads || []);
      setForm((p) => ({
        ...p,
        system_id: p.system_id || m.systems?.[0]?.id || '',
        regulation_id: p.regulation_id || m.regulations?.[0]?.id || '',
        department_id: p.department_id || m.departments?.[0]?.id || '',
      }));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleExtract = async (e) => {
    e.preventDefault();
    setExtracting(true);
    try {
      const fd = new FormData();
      fd.append('title', form.title || 'Uploaded Syllabus');
      fd.append('system_id', form.system_id);
      fd.append('regulation_id', form.regulation_id);
      fd.append('department_id', form.department_id);
      fd.append('semester', form.semester);
      fd.append('raw_text_input', form.raw_text_input);
      if (form.file) fd.append('file', form.file);

      const res = await api.post('/syllabus-uploads/extract', fd);
      setActiveDraft({
        id: res.id,
        parsed_data: res.parsed_data,
        regulation_id: Number(form.regulation_id),
        department_id: Number(form.department_id),
        semester: Number(form.semester),
      });
      notify('Syllabus auto-extracted! Review units & topics below before publishing.');
      load();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setExtracting(false);
    }
  };

  const handlePublish = async (draft) => {
    try {
      const res = await api.post(`/syllabus-uploads/${draft.id}/publish`, {
        parsed_data: draft.parsed_data,
        regulation_id: draft.regulation_id,
        department_id: draft.department_id,
        semester: draft.semester,
      });
      notify(`Published ${res.code} to live curriculum & RAG knowledge base!`);
      setActiveDraft(null);
      load();
    } catch (err) {
      notify(err.message, 'error');
    }
  };

  const handleReject = async (uploadId) => {
    await api.post(`/syllabus-uploads/${uploadId}/reject`, {});
    notify('Syllabus draft marked rejected.');
    load();
  };

  const loadSampleSyllabus = () => {
    setForm((p) => ({
      ...p,
      title: 'Cloud Computing',
      raw_text_input: `CCS335 CLOUD COMPUTING
CREDITS: 3
COURSE OBJECTIVES:
1. Understand distributed virtualization and cloud service models.
2. Design scalable microservices using containers and Kubernetes.
COURSE OUTCOMES:
CO1: Compare IaaS, PaaS, and SaaS deployment architectures.
CO2: Deploy containerized cloud apps with load balancing.

UNIT I CLOUD ARCHITECTURE MODELS 9
NIST Cloud Model; Public Private Hybrid Cloud; Virtualization Hypervisors; SLA Management.

UNIT II SERVICE & DEPLOYMENT MODELS 9
IaaS PaaS SaaS; Cloud Storage; Serverless Functions; Multi-tenancy.

UNIT III VIRTUALIZATION & CONTAINERS 9
Type 1 vs Type 2 Hypervisors; Docker Containers; Kubernetes Pods and Services; Auto-scaling.

UNIT IV CLOUD SECURITY 9
IAM Policies; Encryption at Rest and Transit; Zero Trust; Compliance Auditing.

UNIT V CASE STUDIES 9
AWS EC2 & S3; Google Cloud Run; Azure App Service; Disaster Recovery.`,
    }));
  };

  if (loading) return <AppShell title="Syllabus Manager"><Spinner /></AppShell>;

  return (
    <AppShell
      title="Syllabus Management & PDF Auto-Extractor"
      subtitle="Upload Anna University or Autonomous syllabus PDFs, verify extracted units, and publish to RAG"
    >
      <div className="grid xl:grid-cols-12 gap-6">
        {/* Upload & Extract Form */}
        <Card className="xl:col-span-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-base font-bold text-[var(--text)] flex items-center gap-2">
              <Upload className="w-4 h-4 text-[var(--primary)]" /> Upload & Parse Syllabus PDF
            </h2>
            <button onClick={loadSampleSyllabus} className="text-xs font-medium text-[var(--primary)] hover:underline">
              Load Sample Text
            </button>
          </div>
          <form onSubmit={handleExtract} className="space-y-3">
            <input
              placeholder="Syllabus Title (e.g., CCS335 Cloud Computing)"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              className="theme-input w-full px-3.5 py-2 text-sm"
            />
            <div className="grid sm:grid-cols-2 gap-3">
              <select value={form.system_id} onChange={(e) => setForm({ ...form, system_id: e.target.value })} className="theme-input px-3 py-2 text-xs">
                {meta.systems.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
              <select value={form.regulation_id} onChange={(e) => setForm({ ...form, regulation_id: e.target.value })} className="theme-input px-3 py-2 text-xs">
                {meta.regulations.map((r) => <option key={r.id} value={r.id}>{r.code} ({r.academic_year})</option>)}
              </select>
              <select value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })} className="theme-input px-3 py-2 text-xs">
                {meta.departments.map((d) => <option key={d.id} value={d.id}>{d.code} — {d.name}</option>)}
              </select>
              <select value={form.semester} onChange={(e) => setForm({ ...form, semester: e.target.value })} className="theme-input px-3 py-2 text-xs">
                {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => <option key={s} value={s}>Semester {s}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-[var(--text-subtle)] mb-1">Upload PDF / DOCX / TXT file</label>
              <input
                type="file"
                accept=".pdf,.docx,.txt,.md"
                onChange={(e) => setForm({ ...form, file: e.target.files?.[0] || null })}
                className="theme-input w-full px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] text-[var(--text-subtle)] mb-1">Or paste syllabus text directly</label>
              <textarea
                rows={7}
                value={form.raw_text_input}
                onChange={(e) => setForm({ ...form, raw_text_input: e.target.value })}
                placeholder="Paste official Anna University or Autonomous syllabus with UNIT I, UNIT II, COURSE OBJECTIVES..."
                className="theme-input w-full px-3.5 py-2.5 text-xs font-mono"
              />
            </div>
            <Button type="submit" loading={extracting} className="w-full">
              <FileText className="w-4 h-4" /> Auto-Extract Units & Topics
            </Button>
          </form>
        </Card>

        {/* Verification & Preview Queue */}
        <div className="xl:col-span-6 space-y-5">
          {activeDraft && (
            <Card className="border-[var(--primary)] space-y-4">
              <div className="flex items-center justify-between gap-2">
                <Badge tone="warning">Pending Verification</Badge>
                <span className="text-xs text-[var(--text-subtle)]">Editable Preview</span>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <input
                  value={activeDraft.parsed_data.code}
                  onChange={(e) => setActiveDraft({ ...activeDraft, parsed_data: { ...activeDraft.parsed_data, code: e.target.value } })}
                  className="theme-input px-3 py-1.5 text-xs font-bold"
                />
                <input
                  value={activeDraft.parsed_data.title}
                  onChange={(e) => setActiveDraft({ ...activeDraft, parsed_data: { ...activeDraft.parsed_data, title: e.target.value } })}
                  className="theme-input col-span-2 px-3 py-1.5 text-xs font-semibold"
                />
              </div>
              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {(activeDraft.parsed_data.units || []).map((u, idx) => (
                  <div key={idx} className="p-3 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/50 text-xs">
                    <div className="font-bold text-[var(--text)]">Unit {u.unit_number}: {u.title} ({u.hours}h)</div>
                    <p className="text-[var(--text-muted)] mt-1">
                      Topics: {(u.topics || []).map((t) => t.title).join(' · ')}
                    </p>
                  </div>
                ))}
              </div>
              {user?.role === 'admin' ? (
                <div className="flex gap-2">
                  <Button onClick={() => handlePublish(activeDraft)} className="flex-1">
                    <CheckCircle2 className="w-4 h-4" /> Verify & Publish Subject
                  </Button>
                  <Button variant="ghost" onClick={() => setActiveDraft(null)}>Cancel</Button>
                </div>
              ) : (
                <p className="text-xs text-[var(--warning)]">Submitted! An Admin will verify and publish this syllabus.</p>
              )}
            </Card>
          )}

          <Card className="space-y-3">
            <h3 className="text-base font-bold text-[var(--text)]">Syllabus Verification Queue ({uploads.length})</h3>
            {uploads.length === 0 ? (
              <p className="text-xs text-[var(--text-subtle)] py-4">No uploaded syllabus drafts yet. Try "Load Sample Text" on the left!</p>
            ) : (
              <div className="space-y-2.5">
                {uploads.map((u) => (
                  <div key={u.id} className="p-3.5 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40 flex flex-col gap-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-sm text-[var(--text)]">{u.parsed_data?.code} — {u.title}</span>
                      <Badge tone={u.status === 'published' ? 'success' : u.status === 'rejected' ? 'danger' : 'warning'}>
                        {u.status.replace('_', ' ')}
                      </Badge>
                    </div>
                    <div className="text-[11px] text-[var(--text-subtle)]">
                      {u.filename} · {(u.parsed_data?.units || []).length} units extracted · Sem {u.semester}
                    </div>
                    {u.status === 'pending_verification' && user?.role === 'admin' && (
                      <div className="flex gap-2 pt-1">
                        <Button
                          onClick={() => setActiveDraft({ id: u.id, parsed_data: u.parsed_data, regulation_id: u.regulation_id, department_id: u.department_id, semester: u.semester })}
                          className="px-3 py-1 text-xs"
                        >
                          Review & Publish
                        </Button>
                        <Button variant="ghost" onClick={() => handleReject(u.id)} className="px-3 py-1 text-xs">
                          <XCircle className="w-3.5 h-3.5" /> Reject
                        </Button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
      <Toast toast={toast} onClose={() => setToast(null)} />
    </AppShell>
  );
}
