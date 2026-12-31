import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookOpen,
  Bot,
  Building2,
  Database,
  FileText,
  GraduationCap,
  Plus,
  UserCheck,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api';
import AppShell from '../components/AppShell';
import { Badge, Button, Card, Modal, Spinner, StatCard, Toast } from '../components/ui';

export default function AdminDashboard() {
  const [data, setData] = useState(null);
  const [users, setUsers] = useState([]);
  const [meta, setMeta] = useState({ departments: [], regulations: [], systems: [] });
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState('analytics');
  const [userModal, setUserModal] = useState(false);
  const [deptModal, setDeptModal] = useState(false);
  const [regModal, setRegModal] = useState(false);
  const [toast, setToast] = useState(null);

  const [userForm, setUserForm] = useState({ full_name: '', email: '', role: 'student', roll_number: '', semester: 4, department_id: '', regulation_id: '' });
  const [deptForm, setDeptForm] = useState({ code: '', name: '', hod_name: '', description: '' });
  const [regForm, setRegForm] = useState({ system_id: '', code: '', name: '', academic_year: '2025-2029', college_name: '' });

  const notify = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  const load = async () => {
    setLoading(true);
    try {
      const [dash, uRes, mRes] = await Promise.all([
        api.get('/dashboard/admin'),
        api.get('/admin/users'),
        api.get('/meta'),
      ]);
      setData(dash);
      setUsers(uRes.users || []);
      setMeta(mRes);
      setUserForm((p) => ({
        ...p,
        department_id: p.department_id || mRes.departments?.[0]?.id || '',
        regulation_id: p.regulation_id || mRes.regulations?.[0]?.id || '',
      }));
      setRegForm((p) => ({ ...p, system_id: p.system_id || mRes.systems?.[0]?.id || '' }));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createUser = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/users', {
        ...userForm,
        department_id: Number(userForm.department_id) || null,
        regulation_id: Number(userForm.regulation_id) || null,
        semester: Number(userForm.semester),
      });
      notify('User account created!');
      setUserModal(false);
      setUserForm((p) => ({ ...p, full_name: '', email: '', roll_number: '' }));
      load();
    } catch (err) {
      notify(err.message, 'error');
    }
  };

  const toggleUser = async (uid) => {
    try {
      await api.patch(`/admin/users/${uid}/toggle-active`, {});
      notify('Account status updated');
      load();
    } catch (err) {
      notify(err.message, 'error');
    }
  };

  const createDept = async (e) => {
    e.preventDefault();
    try {
      await api.post('/departments', deptForm);
      notify('Department added!');
      setDeptModal(false);
      setDeptForm({ code: '', name: '', hod_name: '', description: '' });
      load();
    } catch (err) {
      notify(err.message, 'error');
    }
  };

  const createReg = async (e) => {
    e.preventDefault();
    try {
      await api.post('/regulations', { ...regForm, system_id: Number(regForm.system_id) });
      notify('Regulation added!');
      setRegModal(false);
      setRegForm((p) => ({ ...p, code: '', name: '', college_name: '' }));
      load();
    } catch (err) {
      notify(err.message, 'error');
    }
  };

  if (loading) return <AppShell title="Admin Command Center"><Spinner /></AppShell>;
  const { stats, engagement_trend, chatbot_modes, department_distribution, recent_activity, ai_status } = data;

  return (
    <AppShell title="Admin Command Center" subtitle="Analytics, Anna University & Autonomous regulations, user & department control">
      <div className="space-y-6">
        {/* KPIs */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard icon={GraduationCap} label="Total Students" value={stats.total_students} tone="primary" />
          <StatCard icon={UserCheck} label="Total Faculty" value={stats.total_faculty} tone="success" />
          <StatCard icon={Building2} label="Departments" value={stats.total_departments} hint={`${stats.total_subjects} subjects`} tone="warning" />
          <StatCard icon={Bot} label="Chatbot Queries" value={stats.chatbot_queries} hint={`${stats.total_rag_chunks} RAG chunks indexed`} tone="primary" />
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard icon={BookOpen} label="Total Subjects" value={stats.total_subjects} tone="primary" />
          <StatCard icon={FileText} label="Study Materials" value={stats.total_materials} tone="success" />
          <StatCard icon={Database} label="Vector Index Chunks" value={stats.total_rag_chunks} hint={ai_status?.vector_backend} tone="warning" />
          <StatCard icon={Users} label="Pending Syllabi" value={stats.pending_syllabi} hint="Awaiting verification" tone={stats.pending_syllabi > 0 ? 'danger' : 'success'} />
        </div>

        {/* Navigation Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {[
              { id: 'analytics', label: 'Analytics & Usage' },
              { id: 'users', label: `Users & Faculty (${users.length})` },
              { id: 'academics', label: 'Departments & Regulations' },
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`px-4 py-2 rounded-xl text-xs font-semibold transition-colors ${
                  tab === t.id ? 'bg-[var(--primary)] text-[var(--primary-text)]' : 'bg-[var(--surface-2)] text-[var(--text-muted)]'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
          <Link to="/syllabus-manager">
            <Button><FileText className="w-4 h-4" /> Open Syllabus Manager</Button>
          </Link>
        </div>

        {tab === 'analytics' && (
          <div className="grid xl:grid-cols-12 gap-6">
            <Card className="xl:col-span-7">
              <h3 className="text-base font-bold text-[var(--text)] mb-4">Weekly Student Engagement & AI Usage</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={engagement_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="day" tick={{ fill: 'var(--text-subtle)', fontSize: 12 }} />
                    <YAxis tick={{ fill: 'var(--text-subtle)', fontSize: 12 }} />
                    <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: '10px', color: 'var(--text)' }} />
                    <Area type="monotone" dataKey="active_students" name="Active Students" stroke="var(--primary)" fill="var(--primary-soft)" strokeWidth={2} />
                    <Area type="monotone" dataKey="chatbot_queries" name="AI Queries" stroke="var(--success)" fill="var(--success-soft)" strokeWidth={2} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="xl:col-span-5">
              <h3 className="text-base font-bold text-[var(--text)] mb-4">Chatbot Mode Popularity</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chatbot_modes} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis type="number" tick={{ fill: 'var(--text-subtle)', fontSize: 11 }} />
                    <YAxis dataKey="mode" type="category" width={100} tick={{ fill: 'var(--text-subtle)', fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: '10px', color: 'var(--text)' }} />
                    <Bar dataKey="count" name="Queries" fill="var(--primary)" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="xl:col-span-6">
              <h3 className="text-base font-bold text-[var(--text)] mb-4">Department Distribution</h3>
              <div className="space-y-3">
                {department_distribution.map((d) => (
                  <div key={d.department} className="p-3 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40 flex items-center justify-between">
                    <span className="font-semibold text-sm text-[var(--text)]">{d.department}</span>
                    <div className="flex gap-2">
                      <Badge tone="primary">{d.subjects} Subjects</Badge>
                      <Badge tone="success">{d.students} Students</Badge>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="xl:col-span-6">
              <h3 className="text-base font-bold text-[var(--text)] mb-4">System Audit Activity</h3>
              <div className="space-y-2.5 max-h-60 overflow-y-auto pr-1">
                {recent_activity.map((a) => (
                  <div key={a.id} className="text-xs flex items-center justify-between gap-2 py-1.5 border-b last:border-0 border-[var(--border)]">
                    <span className="text-[var(--text-muted)] truncate">{a.details}</span>
                    <Badge tone="neutral">{a.action}</Badge>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        )}

        {tab === 'users' && (
          <Card className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-[var(--text)]">User & Faculty Directory</h3>
              <Button onClick={() => setUserModal(true)}><Plus className="w-4 h-4" /> Add User</Button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-[var(--surface-2)] text-[var(--text)]">
                  <tr>
                    <th className="px-3 py-2.5 font-semibold">Name</th>
                    <th className="px-3 py-2.5 font-semibold">Email</th>
                    <th className="px-3 py-2.5 font-semibold">Role</th>
                    <th className="px-3 py-2.5 font-semibold">Dept / Reg</th>
                    <th className="px-3 py-2.5 font-semibold">Status</th>
                    <th className="px-3 py-2.5 font-semibold">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="px-3 py-2.5 font-medium text-[var(--text)]">{u.full_name}</td>
                      <td className="px-3 py-2.5 text-[var(--text-subtle)]">{u.email}</td>
                      <td className="px-3 py-2.5"><Badge tone={u.role === 'admin' ? 'danger' : u.role === 'faculty' ? 'warning' : 'primary'}>{u.role}</Badge></td>
                      <td className="px-3 py-2.5">{u.department_code || '—'} · {u.regulation_code || '—'}</td>
                      <td className="px-3 py-2.5"><Badge tone={u.is_active ? 'success' : 'danger'}>{u.is_active ? 'Active' : 'Disabled'}</Badge></td>
                      <td className="px-3 py-2.5">
                        <button onClick={() => toggleUser(u.id)} className="text-[var(--primary)] hover:underline font-medium">
                          {u.is_active ? 'Disable' : 'Activate'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}

        {tab === 'academics' && (
          <div className="grid lg:grid-cols-2 gap-6">
            <Card className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-[var(--text)]">Departments</h3>
                <Button onClick={() => setDeptModal(true)}><Plus className="w-4 h-4" /> Add Dept</Button>
              </div>
              <div className="space-y-2.5">
                {meta.departments.map((d) => (
                  <div key={d.id} className="p-3.5 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-[var(--text)]">{d.code} — {d.name}</span>
                      <Badge tone="primary">{d.subject_count} subjects</Badge>
                    </div>
                    <p className="text-xs text-[var(--text-subtle)] mt-1">HOD: {d.hod_name || 'TBA'}</p>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-[var(--text)]">Academic Regulations</h3>
                <Button onClick={() => setRegModal(true)}><Plus className="w-4 h-4" /> Add Regulation</Button>
              </div>
              <div className="space-y-2.5">
                {meta.regulations.map((r) => (
                  <div key={r.id} className="p-3.5 rounded-xl border border-[var(--border)] bg-[var(--surface-2)]/40">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-sm text-[var(--text)]">{r.code} — {r.name}</span>
                      <Badge tone={r.system_code === 'autonomous' ? 'warning' : 'success'}>{r.academic_year}</Badge>
                    </div>
                    <p className="text-xs text-[var(--text-subtle)] mt-1">{r.system_name} · {r.grading_system}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        )}
      </div>

      {/* Modals */}
      <Modal open={userModal} onClose={() => setUserModal(false)} title="Create User / Faculty Account">
        <form onSubmit={createUser} className="space-y-3">
          <input required placeholder="Full Name" value={userForm.full_name} onChange={(e) => setUserForm({ ...userForm, full_name: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <input required type="email" placeholder="Email" value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <select value={userForm.role} onChange={(e) => setUserForm({ ...userForm, role: e.target.value })} className="theme-input px-3 py-2 text-sm">
              <option value="student">Student</option>
              <option value="faculty">Faculty</option>
              <option value="admin">Admin</option>
            </select>
            <input placeholder="Roll / Emp ID" value={userForm.roll_number} onChange={(e) => setUserForm({ ...userForm, roll_number: e.target.value })} className="theme-input px-3 py-2 text-sm" />
          </div>
          <Button type="submit" className="w-full">Create Account (Default pass: welcome123)</Button>
        </form>
      </Modal>

      <Modal open={deptModal} onClose={() => setDeptModal(false)} title="Add Department">
        <form onSubmit={createDept} className="space-y-3">
          <input required placeholder="Code (e.g., MECH, CYBER)" value={deptForm.code} onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <input required placeholder="Full Department Name" value={deptForm.name} onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <input placeholder="Head of Department" value={deptForm.hod_name} onChange={(e) => setDeptForm({ ...deptForm, hod_name: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <Button type="submit" className="w-full">Save Department</Button>
        </form>
      </Modal>

      <Modal open={regModal} onClose={() => setRegModal(false)} title="Add Academic Regulation">
        <form onSubmit={createReg} className="space-y-3">
          <select value={regForm.system_id} onChange={(e) => setRegForm({ ...regForm, system_id: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
            {meta.systems.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <input required placeholder="Regulation Code (e.g., R2025 or AUT-R2026)" value={regForm.code} onChange={(e) => setRegForm({ ...regForm, code: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <input required placeholder="Regulation Name" value={regForm.name} onChange={(e) => setRegForm({ ...regForm, name: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <input placeholder="Academic Year (e.g., 2025-2029)" value={regForm.academic_year} onChange={(e) => setRegForm({ ...regForm, academic_year: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          <Button type="submit" className="w-full">Save Regulation</Button>
        </form>
      </Modal>

      <Toast toast={toast} onClose={() => setToast(null)} />
    </AppShell>
  );
}
