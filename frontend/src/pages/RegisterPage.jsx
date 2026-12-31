import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowLeft, GraduationCap } from 'lucide-react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [meta, setMeta] = useState({ departments: [], regulations: [], systems: [] });
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'student',
    roll_number: '',
    department_id: '',
    regulation_id: '',
    semester: 4,
    college_name: 'Sri Venkateswara College of Engineering',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get('/meta').then((d) => {
      setMeta(d);
      setForm((prev) => ({
        ...prev,
        department_id: d.departments?.[0]?.id || '',
        regulation_id: d.regulations?.[0]?.id || '',
      }));
    }).catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await register({
        ...form,
        department_id: form.department_id ? Number(form.department_id) : null,
        regulation_id: form.regulation_id ? Number(form.regulation_id) : null,
        semester: Number(form.semester),
      });
      navigate(user.role === 'faculty' ? '/faculty' : '/dashboard');
    } catch (err) {
      setError(err.message || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 py-10">
      <div className="w-full max-w-2xl theme-card p-6 sm:p-8">
        <Link to="/" className="inline-flex items-center gap-1.5 text-xs text-[var(--text-subtle)] hover:text-[var(--primary)] mb-5">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Home
        </Link>
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'var(--primary)', color: 'var(--primary-text)' }}>
            <GraduationCap className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-[var(--text)]">Create your account</h1>
            <p className="text-xs text-[var(--text-subtle)]">Join for Anna University or Autonomous college learning</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-[var(--danger-soft)] text-[var(--danger)] text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Full Name</label>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Priya Dharshini" className="theme-input w-full px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Email</label>
            <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@college.edu" className="theme-input w-full px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Password (min 6 chars)</label>
            <input type="password" required minLength={6} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="••••••••" className="theme-input w-full px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Role</label>
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
              <option value="student">Student</option>
              <option value="faculty">Faculty</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Register No. / Employee ID</label>
            <input value={form.roll_number} onChange={(e) => setForm({ ...form, roll_number: e.target.value })} placeholder="312222104099" className="theme-input w-full px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Department</label>
            <select value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
              {meta.departments.map((d) => <option key={d.id} value={d.id}>{d.code} — {d.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Regulation / Academic System</label>
            <select value={form.regulation_id} onChange={(e) => setForm({ ...form, regulation_id: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
              {meta.regulations.map((r) => <option key={r.id} value={r.id}>{r.code} ({r.system_name})</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">Semester</label>
            <select value={form.semester} onChange={(e) => setForm({ ...form, semester: e.target.value })} className="theme-input w-full px-3 py-2 text-sm">
              {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => <option key={s} value={s}>Semester {s}</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-[var(--text-muted)] mb-1">College Name</label>
            <input value={form.college_name} onChange={(e) => setForm({ ...form, college_name: e.target.value })} className="theme-input w-full px-3 py-2 text-sm" />
          </div>
          <div className="sm:col-span-2 pt-2">
            <Button type="submit" loading={loading} className="w-full py-2.5">Create Account</Button>
          </div>
        </form>

        <p className="text-xs text-[var(--text-subtle)] text-center mt-5">
          Already registered? <Link to="/login" className="font-semibold text-[var(--primary)] hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
