import React, { useEffect, useState } from 'react';
import { Check, Cpu, Lock, Palette, User } from 'lucide-react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import AppShell from '../components/AppShell';
import { Badge, Button, Card, Toast } from '../components/ui';

export default function SettingsPage() {
  const { user, aiStatus, updatePreferences } = useAuth();
  const { theme, setTheme, themes } = useTheme();
  const [meta, setMeta] = useState({ departments: [], regulations: [] });
  const [deptId, setDeptId] = useState(user?.department_id || '');
  const [regId, setRegId] = useState(user?.regulation_id || '');
  const [semester, setSemester] = useState(user?.semester || 4);
  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '', confirm_password: '' });
  const [pwLoading, setPwLoading] = useState(false);
  const [toast, setToast] = useState(null);

  useEffect(() => {
    api.get('/meta').then(setMeta).catch(() => {});
  }, []);

  const notify = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3000);
  };

  const selectTheme = async (themeId) => {
    setTheme(themeId);
    try {
      await updatePreferences({ theme_pref: themeId });
      notify(`Switched theme to ${themes.find((t) => t.id === themeId)?.name}!`);
    } catch {
      notify('Theme applied locally.');
    }
  };

  const saveAcademic = async (e) => {
    e.preventDefault();
    try {
      await updatePreferences({
        theme_pref: theme,
        department_id: Number(deptId) || null,
        regulation_id: Number(regId) || null,
        semester: Number(semester),
      });
      notify('Academic preferences saved!');
    } catch (err) {
      notify(err.message, 'error');
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    if (pwForm.new_password !== pwForm.confirm_password) {
      notify('New password and confirm password do not match.', 'error');
      return;
    }
    setPwLoading(true);
    try {
      const res = await api.post('/auth/change-password', {
        current_password: pwForm.current_password,
        new_password: pwForm.new_password,
      });
      setPwForm({ current_password: '', new_password: '', confirm_password: '' });
      notify(res.message || 'Password changed successfully!');
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setPwLoading(false);
    }
  };

  return (
    <AppShell title="Settings & Themes" subtitle="Personalize your 5 visual themes, academic regulation & inspect AI status">
      <div className="space-y-6 max-w-5xl">
        {/* 5 Switchable UI Themes */}
        <Card className="space-y-4">
          <h2 className="text-base font-bold text-[var(--text)] flex items-center gap-2">
            <Palette className="w-4 h-4 text-[var(--primary)]" /> Visual Theme Selector (5 Modes)
          </h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
            {themes.map((t) => {
              const active = theme === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => selectTheme(t.id)}
                  className={`p-4 rounded-xl border text-left transition-all ${
                    active
                      ? 'border-[var(--primary)] bg-[var(--primary-soft)]/50 ring-2 ring-[var(--primary-soft)]'
                      : 'border-[var(--border)] hover:border-[var(--primary)]/50'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-sm font-bold text-[var(--text)]">{t.name}</span>
                    {active && (
                      <span className="w-5 h-5 rounded-full bg-[var(--primary)] text-[var(--primary-text)] flex items-center justify-center">
                        <Check className="w-3 h-3" />
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-[var(--text-subtle)] mb-3">{t.subtitle}</p>
                  <div className="flex gap-1.5">
                    {t.swatches.map((hex) => (
                      <span key={hex} className="w-6 h-6 rounded-full border border-black/15" style={{ background: hex }} />
                    ))}
                  </div>
                </button>
              );
            })}
          </div>
        </Card>

        {/* Academic Profile */}
        <Card className="space-y-4">
          <h2 className="text-base font-bold text-[var(--text)] flex items-center gap-2">
            <User className="w-4 h-4 text-[var(--primary)]" /> Academic Profile & Preferences
          </h2>
          <form onSubmit={saveAcademic} className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-[var(--text-subtle)] mb-1">Department</label>
              <select value={deptId} onChange={(e) => setDeptId(e.target.value)} className="theme-input w-full px-3 py-2 text-sm">
                {meta.departments.map((d) => <option key={d.id} value={d.id}>{d.code} — {d.name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-subtle)] mb-1">Regulation</label>
              <select value={regId} onChange={(e) => setRegId(e.target.value)} className="theme-input w-full px-3 py-2 text-sm">
                {meta.regulations.map((r) => <option key={r.id} value={r.id}>{r.code} ({r.system_name})</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-subtle)] mb-1">Semester</label>
              <select value={semester} onChange={(e) => setSemester(e.target.value)} className="theme-input w-full px-3 py-2 text-sm">
                {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => <option key={s} value={s}>Semester {s}</option>)}
              </select>
            </div>
            <div className="sm:col-span-3">
              <Button type="submit">Save Academic Preferences</Button>
            </div>
          </form>
        </Card>

        {/* Change Password */}
        <Card className="space-y-4">
          <h2 className="text-base font-bold text-[var(--text)] flex items-center gap-2">
            <Lock className="w-4 h-4 text-[var(--primary)]" /> Change Password
          </h2>
          <form onSubmit={handleChangePassword} className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-[var(--text-subtle)] mb-1">Current Password</label>
              <input
                type="password"
                required
                value={pwForm.current_password}
                onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
                placeholder="Enter current password"
                className="theme-input w-full px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-subtle)] mb-1">New Password (min 6 chars)</label>
              <input
                type="password"
                required
                minLength={6}
                value={pwForm.new_password}
                onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
                placeholder="Enter new password"
                className="theme-input w-full px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-subtle)] mb-1">Confirm New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={pwForm.confirm_password}
                onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
                placeholder="Re-enter new password"
                className="theme-input w-full px-3 py-2 text-sm"
              />
            </div>
            <div className="sm:col-span-3">
              <Button type="submit" loading={pwLoading}>Update Password</Button>
            </div>
          </form>
        </Card>

        {/* AI / RAG Status */}
        <Card className="space-y-3">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <h2 className="text-base font-bold text-[var(--text)] flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[var(--primary)]" /> AI & Vector RAG Engine Status
            </h2>
            <Badge tone={aiStatus?.gemini_configured ? 'success' : 'warning'}>
              {aiStatus?.gemini_configured ? 'Google Gemini Live' : 'Local Grounded RAG'}
            </Badge>
          </div>
          <p className="text-xs text-[var(--text-muted)] leading-relaxed">
            {aiStatus?.engine_label || 'Hybrid TF-IDF + Gemini Embedding cosine RAG backend ready.'}
          </p>
          <p className="text-[11px] text-[var(--text-subtle)]">
            To enable live Google Gemini generation & embeddings, add <code>GEMINI_API_KEY=your_key</code> to <code>backend/.env</code> and restart the backend server.
          </p>
        </Card>
      </div>
      <Toast toast={toast} onClose={() => setToast(null)} />
    </AppShell>
  );
}
