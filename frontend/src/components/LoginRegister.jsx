import React, { useId, useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  Eye,
  EyeOff,
  KeyRound,
  Mail,
  Phone,
  Sparkles,
  User,
} from 'lucide-react';
import { apiRequest, storeToken } from '../api/client';

function getPasswordStrength(pw) {
  let score = 0;
  if (pw.length >= 8) score += 1;
  if (/[A-Z]/.test(pw)) score += 1;
  if (/[a-z]/.test(pw)) score += 1;
  if (/\d/.test(pw)) score += 1;
  if (/[\W_]/.test(pw)) score += 1;
  if (score <= 1) return { label: 'Weak', width: '25%', color: 'bg-[#B93822]' };
  if (score <= 3) return { label: 'Fair', width: '55%', color: 'bg-[#C85A32]' };
  if (score === 4) return { label: 'Good', width: '80%', color: 'bg-[#2E7D5B]' };
  return { label: 'Strong', width: '100%', color: 'bg-[#2E7D5B]' };
}

export default function LoginRegister({ onAuthenticated }) {
  const [tab, setTab] = useState('login');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');

  const [regName, setRegName] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regPhone, setRegPhone] = useState('');
  const [regPassword, setRegPassword] = useState('');

  const formId = useId();
  const strength = getPasswordStrength(regPassword);

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          email: loginEmail,
          password: loginPassword,
          remember_me: rememberMe,
        }),
      });
      storeToken(data.token, rememberMe);
      onAuthenticated(data.user);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          name: regName,
          email: regEmail,
          phone_number: regPhone,
          password: regPassword,
        }),
      });
      storeToken(data.token, true);
      onAuthenticated(data.user);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setErrorMsg('');
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/demo', { method: 'POST' });
      storeToken(data.token, true);
      onAuthenticated(data.user);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#FAF9F6] text-[#1F2328] flex flex-col justify-between px-4 py-8 sm:px-6">
      <header className="max-w-5xl w-full mx-auto flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#C85A32] text-[#FAF9F6] flex items-center justify-center shadow-sm">
            <BookOpen className="w-4 h-4" />
          </div>
          <span className="font-serif text-xl font-semibold tracking-tight">Folio Notepad</span>
        </div>
      </header>

      <main className="max-w-md w-full mx-auto my-8">
        <div className="bg-white border border-[#E5E2DC] rounded-2xl shadow-[0_12px_36px_rgba(31,35,40,0.06)] overflow-hidden">
          <div className="px-7 pt-7 pb-5 border-b border-[#E5E2DC] bg-[#FAF9F6]/60">
            <h1 className="font-serif text-3xl font-medium text-[#1F2328] leading-tight">
              {tab === 'login' ? 'Sign in to your notes' : 'Create your account'}
            </h1>
            <p className="text-sm text-[#656D76] mt-1.5">
              A quiet, distraction-free notepad for writing, editing, and organizing notes.
            </p>

            <div className="grid grid-cols-2 gap-1.5 mt-5 p-1 bg-[#F3F1EC] rounded-xl border border-[#E5E2DC]">
              <button
                type="button"
                onClick={() => {
                  setTab('login');
                  setErrorMsg('');
                }}
                className={`py-2 text-sm font-medium rounded-lg transition-colors ${
                  tab === 'login'
                    ? 'bg-white text-[#1F2328] shadow-sm border border-[#E5E2DC]/80'
                    : 'text-[#656D76] hover:text-[#1F2328]'
                }`}
              >
                Login
              </button>
              <button
                type="button"
                onClick={() => {
                  setTab('register');
                  setErrorMsg('');
                }}
                className={`py-2 text-sm font-medium rounded-lg transition-colors ${
                  tab === 'register'
                    ? 'bg-white text-[#1F2328] shadow-sm border border-[#E5E2DC]/80'
                    : 'text-[#656D76] hover:text-[#1F2328]'
                }`}
              >
                Register
              </button>
            </div>
          </div>

          <div className="p-7">
            {errorMsg && (
              <div
                role="alert"
                className="mb-4 flex items-start gap-2.5 p-3 rounded-xl bg-[#FDF3F1] border border-[#B93822]/30 text-sm text-[#9B2915]"
              >
                <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            {tab === 'login' ? (
              <form onSubmit={handleLoginSubmit} className="space-y-4">
                <div>
                  <label htmlFor={`${formId}-login-email`} className="block text-xs font-semibold text-[#1F2328] mb-1.5">
                    Email
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-[#656D76] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      id={`${formId}-login-email`}
                      name="email"
                      type="email"
                      required
                      autoComplete="username"
                      spellCheck={false}
                      placeholder="you@editor.dev"
                      value={loginEmail}
                      onChange={(e) => setLoginEmail(e.target.value)}
                      className="editorial-input w-full pl-9 pr-3 py-2.5 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-xl focus:outline-none focus:border-[#C85A32] focus:bg-white"
                    />
                    <p className="field-error text-xs text-[#B93822] mt-1">
                      Enter a valid email address.
                    </p>
                  </div>
                </div>

                <div>
                  <label htmlFor={`${formId}-login-pw`} className="block text-xs font-semibold text-[#1F2328] mb-1.5">
                    Password
                  </label>
                  <div className="relative">
                    <KeyRound className="w-4 h-4 text-[#656D76] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      id={`${formId}-login-pw`}
                      name="password"
                      type={showPassword ? 'text' : 'password'}
                      required
                      autoComplete="current-password"
                      placeholder="Enter your password"
                      value={loginPassword}
                      onChange={(e) => setLoginPassword(e.target.value)}
                      className="editorial-input w-full pl-9 pr-10 py-2.5 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-xl focus:outline-none focus:border-[#C85A32] focus:bg-white"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 text-[#656D76] hover:text-[#1F2328]"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between pt-0.5">
                  <label className="inline-flex items-center gap-2 text-xs text-[#656D76] cursor-pointer select-none">
                    <input
                      type="checkbox"
                      checked={rememberMe}
                      onChange={(e) => setRememberMe(e.target.checked)}
                      className="rounded border-[#E5E2DC] text-[#C85A32] focus:ring-[#C85A32]"
                    />
                    Remember me
                  </label>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 rounded-xl bg-[#C85A32] hover:bg-[#B24D27] text-white font-medium text-sm flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
                >
                  <span>{loading ? 'Signing in...' : 'Sign In'}</span>
                  <ArrowRight className="w-4 h-4" />
                </button>

                <div className="relative py-2">
                  <div className="absolute inset-0 flex items-center">
                    <div className="w-full border-t border-[#E5E2DC]" />
                  </div>
                  <div className="relative flex justify-center text-xs">
                    <span className="bg-white px-2.5 text-[#656D76]">or</span>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleDemoLogin}
                  disabled={loading}
                  className="w-full py-2.5 px-4 rounded-xl bg-[#F3F1EC] hover:bg-[#EAE6DD] border border-[#E5E2DC] text-[#1F2328] font-medium text-sm flex items-center justify-center gap-2 transition-colors"
                >
                  <Sparkles className="w-4 h-4 text-[#C85A32]" />
                  <span>Quick Demo Login</span>
                </button>
              </form>
            ) : (
              <form onSubmit={handleRegisterSubmit} className="space-y-3.5">
                <div>
                  <label htmlFor={`${formId}-reg-name`} className="block text-xs font-semibold text-[#1F2328] mb-1">
                    Name
                  </label>
                  <div className="relative">
                    <User className="w-4 h-4 text-[#656D76] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      id={`${formId}-reg-name`}
                      name="name"
                      type="text"
                      required
                      minLength={2}
                      autoComplete="name"
                      placeholder="Your full name"
                      value={regName}
                      onChange={(e) => setRegName(e.target.value)}
                      className="editorial-input w-full pl-9 pr-3 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-xl focus:outline-none focus:border-[#C85A32] focus:bg-white"
                    />
                    <p className="field-error text-xs text-[#B93822] mt-1">Please enter your full name.</p>
                  </div>
                </div>

                <div>
                  <label htmlFor={`${formId}-reg-email`} className="block text-xs font-semibold text-[#1F2328] mb-1">
                    Email
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-[#656D76] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      id={`${formId}-reg-email`}
                      name="email"
                      type="email"
                      required
                      autoComplete="username"
                      spellCheck={false}
                      placeholder="name@domain.com"
                      value={regEmail}
                      onChange={(e) => setRegEmail(e.target.value)}
                      className="editorial-input w-full pl-9 pr-3 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-xl focus:outline-none focus:border-[#C85A32] focus:bg-white"
                    />
                    <p className="field-error text-xs text-[#B93822] mt-1">Enter a valid email address.</p>
                  </div>
                </div>

                <div>
                  <label htmlFor={`${formId}-reg-phone`} className="block text-xs font-semibold text-[#1F2328] mb-1">
                    Phone Number
                  </label>
                  <div className="relative">
                    <Phone className="w-4 h-4 text-[#656D76] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      id={`${formId}-reg-phone`}
                      name="phone"
                      type="tel"
                      required
                      autoComplete="tel"
                      inputMode="tel"
                      placeholder="+1 415 555 0142"
                      value={regPhone}
                      onChange={(e) => setRegPhone(e.target.value)}
                      className="editorial-input w-full pl-9 pr-3 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-xl focus:outline-none focus:border-[#C85A32] focus:bg-white"
                    />
                    <p className="field-error text-xs text-[#B93822] mt-1">Enter a valid phone number.</p>
                  </div>
                </div>

                <div>
                  <label htmlFor={`${formId}-reg-pw`} className="block text-xs font-semibold text-[#1F2328] mb-1">
                    Set Password
                  </label>
                  <div className="relative">
                    <KeyRound className="w-4 h-4 text-[#656D76] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      id={`${formId}-reg-pw`}
                      name="new-password"
                      type={showPassword ? 'text' : 'password'}
                      required
                      minLength={6}
                      autoComplete="new-password"
                      placeholder="At least 6 characters"
                      value={regPassword}
                      onChange={(e) => setRegPassword(e.target.value)}
                      className="editorial-input w-full pl-9 pr-10 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-xl focus:outline-none focus:border-[#C85A32] focus:bg-white"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 text-[#656D76] hover:text-[#1F2328]"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                  {regPassword && (
                    <div className="mt-1.5 flex items-center gap-2">
                      <div className="flex-1 h-1.5 bg-[#F3F1EC] rounded-full overflow-hidden">
                        <div className={`h-full ${strength.color} transition-all`} style={{ width: strength.width }} />
                      </div>
                      <span className="text-[11px] font-mono text-[#656D76]">{strength.label}</span>
                    </div>
                  )}
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full mt-2 py-2.5 px-4 rounded-xl bg-[#C85A32] hover:bg-[#B24D27] text-white font-medium text-sm flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
                >
                  <span>{loading ? 'Creating account...' : 'Create Account'}</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </form>
            )}
          </div>
        </div>
      </main>

      <footer className="max-w-5xl w-full mx-auto text-center text-xs text-[#656D76]">
        Folio Notepad
      </footer>
    </div>
  );
}
