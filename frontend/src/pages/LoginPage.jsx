import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowLeft, CheckCircle2, GraduationCap, KeyRound } from 'lucide-react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { Button, Modal } from '../components/ui';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // Forgot password modal state
  const [forgotOpen, setForgotOpen] = useState(false);
  const [forgotStep, setForgotStep] = useState(1);
  const [forgotEmail, setForgotEmail] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [forgotLoading, setForgotLoading] = useState(false);
  const [forgotMsg, setForgotMsg] = useState('');
  const [forgotErr, setForgotErr] = useState('');

  const routeByRole = (role) => {
    if (role === 'admin') navigate('/admin');
    else if (role === 'faculty') navigate('/faculty');
    else navigate('/dashboard');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      routeByRole(user.role);
    } catch (err) {
      setError(err.message || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  const openForgotModal = () => {
    setForgotEmail(email);
    setResetToken('');
    setNewPassword('');
    setConfirmPassword('');
    setForgotMsg('');
    setForgotErr('');
    setForgotStep(1);
    setForgotOpen(true);
  };

  const requestResetToken = async (e) => {
    e.preventDefault();
    setForgotErr('');
    setForgotMsg('');
    setForgotLoading(true);
    try {
      const res = await api.post('/auth/forgot-password', { email: forgotEmail });
      setResetToken(res.reset_token);
      setForgotMsg(res.message);
      setForgotStep(2);
    } catch (err) {
      setForgotErr(err.message || 'Unable to request password reset.');
    } finally {
      setForgotLoading(false);
    }
  };

  const submitResetPassword = async (e) => {
    e.preventDefault();
    setForgotErr('');
    setForgotMsg('');
    if (newPassword !== confirmPassword) {
      setForgotErr('New password and confirm password do not match.');
      return;
    }
    setForgotLoading(true);
    try {
      const res = await api.post('/auth/reset-password', {
        token: resetToken,
        new_password: newPassword,
      });
      setForgotMsg(res.message);
      setEmail(forgotEmail);
      setPassword('');
      setForgotStep(3);
    } catch (err) {
      setForgotErr(err.message || 'Failed to reset password.');
    } finally {
      setForgotLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-center items-center p-4">
      <div className="w-full max-w-md">
        {/* Form Card */}
        <div className="theme-card p-6 sm:p-8 flex flex-col justify-center">
          <Link to="/" className="inline-flex items-center gap-1.5 text-xs text-[var(--text-subtle)] hover:text-[var(--primary)] mb-6">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Home
          </Link>
          <div className="flex items-center gap-3 mb-6">
            <div
              className="w-10 h-10 rounded-xl flex items-center justify-center"
              style={{ background: 'var(--primary)', color: 'var(--primary-text)' }}
            >
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[var(--text)]">Welcome back</h1>
              <p className="text-xs text-[var(--text-subtle)]">Sign in to EduPulse AI Smart College LMS</p>
            </div>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-[var(--danger-soft)] text-[var(--danger)] text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-[var(--text-muted)] mb-1.5">College Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@college.edu"
                className="theme-input w-full px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-medium text-[var(--text-muted)]">Password</label>
                <button
                  type="button"
                  onClick={openForgotModal}
                  className="text-xs font-medium text-[var(--primary)] hover:underline"
                >
                  Forgot password?
                </button>
              </div>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="theme-input w-full px-3.5 py-2.5 text-sm"
              />
            </div>
            <Button type="submit" loading={loading} className="w-full py-2.5">
              Sign In
            </Button>
          </form>

          <p className="text-xs text-[var(--text-subtle)] text-center mt-6">
            New student or faculty?{' '}
            <Link to="/register" className="font-semibold text-[var(--primary)] hover:underline">
              Create an account
            </Link>
          </p>
          <p className="text-[11px] text-[var(--text-subtle)] text-center border-t border-[var(--border)] pt-3 mt-5">
            Secured with salted <code>scrypt</code> password hashing & JWT role-based access control.
          </p>
        </div>
      </div>

      {/* Forgot / Reset Password Modal */}
      <Modal open={forgotOpen} onClose={() => setForgotOpen(false)} title="Reset Your Password">
        <div className="space-y-4">
          {forgotErr && (
            <div className="p-3 rounded-xl bg-[var(--danger-soft)] text-[var(--danger)] text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{forgotErr}</span>
            </div>
          )}
          {forgotMsg && (
            <div className="p-3 rounded-xl bg-[var(--success-soft)] text-[var(--success)] text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{forgotMsg}</span>
            </div>
          )}

          {forgotStep === 1 && (
            <form onSubmit={requestResetToken} className="space-y-3">
              <p className="text-xs text-[var(--text-muted)]">
                Enter your registered college email address to generate a 15-minute password reset token.
              </p>
              <input
                type="email"
                required
                value={forgotEmail}
                onChange={(e) => setForgotEmail(e.target.value)}
                placeholder="you@college.edu"
                className="theme-input w-full px-3.5 py-2.5 text-sm"
              />
              <Button type="submit" loading={forgotLoading} className="w-full">
                <KeyRound className="w-4 h-4" /> Send Reset Token
              </Button>
            </form>
          )}

          {forgotStep === 2 && (
            <form onSubmit={submitResetPassword} className="space-y-3">
              <div>
                <label className="block text-xs text-[var(--text-subtle)] mb-1">Reset Token (15 min expiry)</label>
                <input
                  required
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  className="theme-input w-full px-3 py-2 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block text-xs text-[var(--text-subtle)] mb-1">New Password (min 6 chars)</label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Enter new password"
                  className="theme-input w-full px-3.5 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs text-[var(--text-subtle)] mb-1">Confirm New Password</label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter new password"
                  className="theme-input w-full px-3.5 py-2 text-sm"
                />
              </div>
              <Button type="submit" loading={forgotLoading} className="w-full">
                Update Password
              </Button>
            </form>
          )}

          {forgotStep === 3 && (
            <div className="text-center space-y-3 py-2">
              <p className="text-sm text-[var(--text-muted)]">
                Your password has been updated. Sign in with your new password now.
              </p>
              <Button onClick={() => setForgotOpen(false)} className="w-full">
                Back to Sign In
              </Button>
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
}
