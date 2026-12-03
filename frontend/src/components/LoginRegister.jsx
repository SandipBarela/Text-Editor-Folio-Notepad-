import React, { useId, useState } from 'react';
import { Eye, EyeOff, FileText, Lock, Mail, Phone, Sparkles, User } from 'lucide-react';
import { apiRequest, storeToken } from '../api/client';

const getPasswordStrength = (pw) => {
  if (!pw) return { label: '', pct: 0, color: '#E5E2DC' };
  let score = (pw.length >= 6) + (pw.length >= 10) + /[A-Z]/.test(pw) + /\d/.test(pw) + /[^A-Za-z0-9]/.test(pw);
  if (score <= 2) return { label: 'Weak', pct: 33, color: '#B93822' };
  if (score <= 3) return { label: 'Fair', pct: 66, color: '#C27803' };
  return { label: 'Strong', pct: 100, color: '#2E7D5B' };
};

const INPUT_CLS =
  'editorial-input w-full rounded-xl border border-[#D8D3C8] bg-[#FAF9F6] pl-10 pr-3.5 py-2.5 text-sm text-[#1F2328] focus:outline-none focus:border-[#2E7D5B] focus:bg-white';

function AuthField({ id, label, icon: Icon, errorText, trailing, ...inputProps }) {
  return (
    <div>
      <label htmlFor={id} className="block text-xs font-medium text-[#57606A] mb-1.5">
        {label}
      </label>
      <div className="relative">
        <Icon className="w-4 h-4 text-[#8B877E] absolute left-3.5 top-3 pointer-events-none" />
        <input id={id} {...inputProps} className={`${INPUT_CLS} ${trailing ? 'pr-10' : ''}`} />
        {errorText && <p className="field-error text-xs text-[#B93822] mt-1">{errorText}</p>}
        {trailing}
      </div>
    </div>
  );
}

export default function LoginRegister({ onAuthenticated }) {
  const [tab, setTab] = useState('login');
  const [remember, setRemember] = useState(true);
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const [regForm, setRegForm] = useState({ name: '', email: '', phone_number: '', password: '' });

  const baseId = useId();
  const strength = getPasswordStrength(regForm.password);

  const runAuth = async (endpoint, body, rememberToken = remember) => {
    setError('');
    setLoading(true);
    try {
      const data = await apiRequest(endpoint, { method: 'POST', body: JSON.stringify(body) });
      storeToken(data.token, rememberToken);
      onAuthenticated(data.user);
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleLoginSubmit = (e) => {
    e.preventDefault();
    runAuth('/api/auth/login', { email: loginForm.email.trim(), password: loginForm.password, remember_me: remember });
  };

  const handleRegisterSubmit = (e) => {
    e.preventDefault();
    runAuth('/api/auth/register', {
      name: regForm.name.trim(),
      email: regForm.email.trim(),
      phone_number: regForm.phone_number.trim(),
      password: regForm.password,
    });
  };

  const pwToggle = (
    <button
      type="button"
      onClick={() => setShowPw((v) => !v)}
      aria-label={showPw ? 'Hide password' : 'Show password'}
      className="absolute right-3 top-2.5 p-0.5 text-[#8B877E] hover:text-[#1F2328]"
    >
      {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
    </button>
  );

  return (
    <div className="min-h-screen bg-[#FAF9F6] flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md rounded-2xl border border-[#E5E2DC] bg-white shadow-sm p-7 sm:p-8">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-xl bg-[#EAF4EF] text-[#2E7D5B] flex items-center justify-center">
            <FileText className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-serif text-2xl font-semibold text-[#1F2328] leading-tight">Notepad Workspace</h1>
            <p className="text-xs text-[#6E6A63]">Clean writing, OCR snap &amp; cloud-synced notes</p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-1 p-1 rounded-xl bg-[#F3F1EC] mb-6" role="tablist">
          {['login', 'register'].map((mode) => (
            <button
              key={mode}
              type="button"
              role="tab"
              aria-selected={tab === mode}
              onClick={() => {
                setTab(mode);
                setError('');
              }}
              className={`py-2 rounded-lg text-sm font-medium transition ${
                tab === mode ? 'bg-white text-[#1F2328] shadow-xs' : 'text-[#6E6A63] hover:text-[#1F2328]'
              }`}
            >
              {mode === 'login' ? 'Sign In' : 'Create Account'}
            </button>
          ))}
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-[#F2C6BF] bg-[#FDF3F1] px-3.5 py-2.5 text-xs text-[#B93822]">
            {error}
          </div>
        )}

        {tab === 'login' ? (
          <form onSubmit={handleLoginSubmit} className="space-y-4">
            <AuthField
              id={`${baseId}-ident`}
              name="email"
              type="email"
              label="Email"
              icon={Mail}
              required
              autoComplete="email"
              spellCheck={false}
              placeholder="you@example.com"
              value={loginForm.email}
              onChange={(e) => setLoginForm((p) => ({ ...p, email: e.target.value }))}
              errorText="Please enter a valid email address."
            />
            <AuthField
              id={`${baseId}-lpw`}
              name="password"
              type={showPw ? 'text' : 'password'}
              label="Password"
              icon={Lock}
              required
              minLength={6}
              autoComplete="current-password"
              placeholder="Enter password"
              value={loginForm.password}
              onChange={(e) => setLoginForm((p) => ({ ...p, password: e.target.value }))}
              trailing={pwToggle}
              errorText="Password must be at least 6 characters."
            />
            <label className="flex items-center gap-2 text-xs text-[#57606A] select-none cursor-pointer">
              <input
                type="checkbox"
                checked={remember}
                onChange={(e) => setRemember(e.target.checked)}
                className="rounded border-[#D8D3C8] accent-[#2E7D5B]"
              />
              Keep me signed in
            </label>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-xl bg-[#2E7D5B] hover:bg-[#25664A] text-white text-sm font-medium transition disabled:opacity-60"
            >
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleRegisterSubmit} className="space-y-3.5">
            <AuthField
              id={`${baseId}-name`}
              name="name"
              type="text"
              label="Full Name"
              icon={User}
              required
              autoComplete="name"
              placeholder="Your name"
              value={regForm.name}
              onChange={(e) => setRegForm((p) => ({ ...p, name: e.target.value }))}
              errorText="Please enter your name."
            />
            <AuthField
              id={`${baseId}-email`}
              name="email"
              type="email"
              label="Email"
              icon={Mail}
              required
              autoComplete="email"
              spellCheck={false}
              placeholder="you@example.com"
              value={regForm.email}
              onChange={(e) => setRegForm((p) => ({ ...p, email: e.target.value }))}
              errorText="Enter a valid email address."
            />
            <AuthField
              id={`${baseId}-phone`}
              name="phone_number"
              type="tel"
              label="Phone Number"
              icon={Phone}
              required
              inputMode="tel"
              autoComplete="tel"
              placeholder="+91 98765 43210"
              value={regForm.phone_number}
              onChange={(e) => setRegForm((p) => ({ ...p, phone_number: e.target.value }))}
              errorText="Enter your phone number."
            />
            <div>
              <AuthField
                id={`${baseId}-rpw`}
                name="password"
                type={showPw ? 'text' : 'password'}
                label="Password"
                icon={Lock}
                required
                minLength={6}
                autoComplete="new-password"
                placeholder="At least 6 characters"
                value={regForm.password}
                onChange={(e) => setRegForm((p) => ({ ...p, password: e.target.value }))}
                trailing={pwToggle}
                errorText="Password must be at least 6 characters."
              />
              {regForm.password && (
                <div className="mt-1.5 flex items-center gap-2">
                  <div className="flex-1 h-1.5 rounded-full bg-[#EFECE6] overflow-hidden">
                    <div
                      className="h-full transition-all"
                      style={{ width: `${strength.pct}%`, backgroundColor: strength.color }}
                    />
                  </div>
                  <span className="text-[11px] font-medium" style={{ color: strength.color }}>
                    {strength.label}
                  </span>
                </div>
              )}
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-xl bg-[#2E7D5B] hover:bg-[#25664A] text-white text-sm font-medium transition disabled:opacity-60"
            >
              {loading ? 'Creating account...' : 'Create Account'}
            </button>
          </form>
        )}

        <div className="mt-5 pt-4 border-t border-[#EEECE6]">
          <button
            type="button"
            disabled={loading}
            onClick={() => runAuth('/api/auth/demo', {}, true)}
            className="w-full py-2.5 rounded-xl border border-[#D8D3C8] bg-[#FAF9F6] hover:bg-[#F2EFE9] text-sm font-medium text-[#1F2328] flex items-center justify-center gap-2 transition disabled:opacity-60"
          >
            <Sparkles className="w-4 h-4 text-[#2E7D5B]" />
            Quick Demo Login
          </button>
        </div>
      </div>
    </div>
  );
}
