import React from 'react';
import { Loader2, X } from 'lucide-react';

export function Card({ children, className = '', ...props }) {
  return (
    <div className={`theme-card p-5 ${className}`} {...props}>
      {children}
    </div>
  );
}

export function StatCard({ icon: Icon, label, value, hint, tone = 'primary' }) {
  const tones = {
    primary: 'bg-[var(--primary-soft)] text-[var(--primary)]',
    success: 'bg-[var(--success-soft)] text-[var(--success)]',
    warning: 'bg-[var(--warning-soft)] text-[var(--warning)]',
    danger: 'bg-[var(--danger-soft)] text-[var(--danger)]',
  };
  return (
    <div className="theme-card p-5 flex items-start justify-between gap-3">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-[var(--text-subtle)]">{label}</p>
        <p className="text-2xl font-bold mt-1.5 text-[var(--text)] truncate">{value}</p>
        {hint && <p className="text-xs mt-1 text-[var(--text-muted)]">{hint}</p>}
      </div>
      {Icon && (
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${tones[tone] || tones.primary}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  );
}

export function Badge({ children, tone = 'neutral', className = '' }) {
  const tones = {
    neutral: 'bg-[var(--surface-2)] text-[var(--text-muted)] border border-[var(--border)]',
    primary: 'bg-[var(--primary-soft)] text-[var(--primary)]',
    success: 'bg-[var(--success-soft)] text-[var(--success)]',
    warning: 'bg-[var(--warning-soft)] text-[var(--warning)]',
    danger: 'bg-[var(--danger-soft)] text-[var(--danger)]',
  };
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${tones[tone] || tones.neutral} ${className}`}>
      {children}
    </span>
  );
}

export function Button({ children, variant = 'primary', className = '', loading = false, disabled, ...props }) {
  const cls =
    variant === 'primary'
      ? 'btn-primary'
      : variant === 'danger'
        ? 'bg-[var(--danger)] text-white rounded-xl hover:opacity-90'
        : 'btn-ghost';
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed ${cls} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin" />}
      {children}
    </button>
  );
}

export function Spinner({ label = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-3 text-[var(--text-subtle)]">
      <Loader2 className="w-7 h-7 animate-spin text-[var(--primary)]" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="theme-card p-10 text-center flex flex-col items-center gap-3">
      {Icon && (
        <div className="w-12 h-12 rounded-2xl bg-[var(--primary-soft)] text-[var(--primary)] flex items-center justify-center">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <h3 className="text-base font-semibold text-[var(--text)]">{title}</h3>
      {description && <p className="text-sm text-[var(--text-muted)] max-w-md">{description}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function Modal({ open, onClose, title, children, maxWidth = 'max-w-xl' }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className={`theme-card w-full ${maxWidth} max-h-[90vh] flex flex-col overflow-hidden p-0`}>
        <div className="flex items-center justify-between px-5 py-4 border-b border-[var(--border)]">
          <h3 className="text-base font-semibold text-[var(--text)]">{title}</h3>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-[var(--surface-2)] text-[var(--text-muted)]">
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}

export function ProgressBar({ value = 0, className = '' }) {
  const pct = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className={`w-full h-2 rounded-full bg-[var(--surface-2)] overflow-hidden ${className}`}>
      <div
        className="h-full rounded-full transition-all duration-500"
        style={{ width: `${pct}%`, background: 'var(--primary)' }}
      />
    </div>
  );
}

export function Toast({ toast, onClose }) {
  if (!toast) return null;
  const tone =
    toast.type === 'error'
      ? 'border-[var(--danger)] bg-[var(--danger-soft)] text-[var(--danger)]'
      : 'border-[var(--success)] bg-[var(--success-soft)] text-[var(--success)]';
  return (
    <div className={`fixed bottom-5 right-5 z-[60] px-4 py-3 rounded-xl border shadow-lg flex items-center gap-3 text-sm font-medium ${tone}`}>
      <span>{toast.message}</span>
      <button onClick={onClose} className="opacity-70 hover:opacity-100">
        <X className="w-4 h-4" />
      </button>
    </div>
  );
}
