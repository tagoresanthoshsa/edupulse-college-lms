import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  BookOpen,
  Bot,
  Check,
  ClipboardCheck,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Menu,
  Palette,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { Modal } from './ui';

export default function AppShell({ children, title, subtitle }) {
  const { user, logout, updatePreferences } = useAuth();
  const { theme, setTheme, themes } = useTheme();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [themeOpen, setThemeOpen] = useState(false);

  const navItems = [];
  if (user?.role === 'admin') {
    navItems.push(
      { to: '/admin', label: 'Admin Dashboard', icon: ShieldCheck },
      { to: '/syllabus-manager', label: 'Syllabus Manager', icon: FileText },
      { to: '/subjects', label: 'All Subjects', icon: BookOpen },
      { to: '/faculty', label: 'Faculty Hub', icon: Users },
      { to: '/chatbot', label: 'AI Chatbot', icon: Bot },
      { to: '/ai-tools', label: 'AI Learning Tools', icon: Sparkles },
      { to: '/quizzes', label: 'Quizzes', icon: ClipboardCheck },
      { to: '/settings', label: 'Settings', icon: Settings },
    );
  } else if (user?.role === 'faculty') {
    navItems.push(
      { to: '/faculty', label: 'Faculty Dashboard', icon: Users },
      { to: '/subjects', label: 'Subjects & Notes', icon: BookOpen },
      { to: '/syllabus-manager', label: 'Syllabus Manager', icon: FileText },
      { to: '/quizzes', label: 'Quizzes & Tests', icon: ClipboardCheck },
      { to: '/chatbot', label: 'AI Chatbot', icon: Bot },
      { to: '/ai-tools', label: 'AI Learning Tools', icon: Sparkles },
      { to: '/settings', label: 'Settings', icon: Settings },
    );
  } else {
    navItems.push(
      { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
      { to: '/subjects', label: 'My Subjects', icon: BookOpen },
      { to: '/chatbot', label: 'AI Education Bot', icon: Bot },
      { to: '/ai-tools', label: 'AI Learning Tools', icon: Sparkles },
      { to: '/quizzes', label: 'Quizzes & Practice', icon: ClipboardCheck },
      { to: '/progress', label: 'Progress Tracker', icon: BarChart3 },
      { to: '/settings', label: 'Settings', icon: Settings },
    );
  }

  const handleThemeSelect = async (themeId) => {
    setTheme(themeId);
    if (user) {
      try {
        await updatePreferences({ theme_pref: themeId });
      } catch {
        // local persistence already updated
      }
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const SidebarContent = () => (
    <div className="flex flex-col h-full">
      <div className="px-5 py-5 flex items-center gap-3 border-b border-[var(--border)]/60">
        <div
          className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 font-bold shadow-sm"
          style={{ background: 'var(--primary)', color: 'var(--primary-text)' }}
        >
          <GraduationCap className="w-5 h-5" />
        </div>
        <div className="min-w-0">
          <div className="font-bold text-base tracking-tight truncate">EduPulse AI</div>
          <div className="text-[11px] sidebar-muted opacity-70 truncate">Smart College LMS</div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `sidebar-link flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? 'sidebar-link-active bg-[var(--primary-soft)] text-[var(--primary)] font-semibold'
                    : 'opacity-80 hover:opacity-100 hover:bg-[var(--surface-2)]'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-3 border-t border-[var(--border)]/60 space-y-2">
        <button
          onClick={() => setThemeOpen(true)}
          className="w-full flex items-center gap-3 px-3.5 py-2 rounded-xl text-xs font-medium hover:bg-[var(--surface-2)] transition-colors"
        >
          <Palette className="w-4 h-4 shrink-0" />
          <span className="flex-1 text-left">Theme: {themes.find((t) => t.id === theme)?.name}</span>
        </button>

        <div className="px-3 py-2.5 rounded-xl bg-black/5 flex items-center gap-2.5">
          <div
            className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold shrink-0"
            style={{ background: 'var(--primary)', color: 'var(--primary-text)' }}
          >
            {(user?.full_name || 'U').charAt(0)}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xs font-semibold truncate">{user?.full_name}</p>
            <p className="text-[11px] sidebar-muted opacity-70 capitalize truncate">
              {user?.role} · {user?.department_code || 'CSE'}
            </p>
          </div>
          <button
            onClick={handleLogout}
            title="Sign out"
            className="p-1.5 rounded-lg hover:bg-black/10 transition-colors"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen theme-sidebar z-30">
        <SidebarContent />
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-64 max-w-[80vw] h-full theme-sidebar z-10">
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute top-4 right-3 p-1.5 rounded-lg"
            >
              <X className="w-5 h-5" />
            </button>
            <SidebarContent />
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 px-4 lg:px-8 py-3.5 flex items-center justify-between gap-4 border-b border-[var(--border)] bg-[var(--surface)]/80 backdrop-blur-md">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg btn-ghost"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-lg lg:text-xl font-bold truncate text-[var(--text)]">{title}</h1>
              {subtitle && <p className="text-xs text-[var(--text-subtle)] truncate">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <span className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-[var(--primary-soft)] text-[var(--primary)]">
              {user?.regulation_code || 'R2021'} · Sem {user?.semester || 4}
            </span>
            <button
              onClick={() => setThemeOpen(true)}
              className="btn-ghost px-3 py-1.5 text-xs font-medium inline-flex items-center gap-1.5"
            >
              <Palette className="w-3.5 h-3.5" />
              <span className="hidden md:inline">Themes</span>
            </button>
            <NavLink
              to="/chatbot"
              className="btn-primary px-3 py-1.5 text-xs font-medium inline-flex items-center gap-1.5"
            >
              <Bot className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Ask AI</span>
            </NavLink>
          </div>
        </header>

        <main className="flex-1 px-4 lg:px-8 py-6 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>

      {/* 5-Theme Switcher Modal */}
      <Modal open={themeOpen} onClose={() => setThemeOpen(false)} title="Choose Visual Theme (5 Modes)">
        <div className="grid sm:grid-cols-2 gap-3">
          {themes.map((t) => {
            const active = theme === t.id;
            return (
              <button
                key={t.id}
                onClick={() => handleThemeSelect(t.id)}
                className={`p-4 rounded-xl border text-left transition-all ${
                  active
                    ? 'border-[var(--primary)] ring-2 ring-[var(--primary-soft)] bg-[var(--primary-soft)]/40'
                    : 'border-[var(--border)] hover:border-[var(--primary)]/50'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="font-semibold text-sm text-[var(--text)]">{t.name}</span>
                  {active && (
                    <span className="w-5 h-5 rounded-full bg-[var(--primary)] text-[var(--primary-text)] flex items-center justify-center">
                      <Check className="w-3 h-3" />
                    </span>
                  )}
                </div>
                <p className="text-xs text-[var(--text-subtle)] mb-3">{t.subtitle}</p>
                <div className="flex items-center gap-1.5">
                  {t.swatches.map((hex) => (
                    <span
                      key={hex}
                      className="w-6 h-6 rounded-full border border-black/15"
                      style={{ background: hex }}
                    />
                  ))}
                </div>
              </button>
            );
          })}
        </div>
      </Modal>
    </div>
  );
}
