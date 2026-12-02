import React, { useEffect, useId, useRef, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Eye,
  EyeOff,
  RefreshCw,
  UserPlus,
  Users,
  X,
} from 'lucide-react';
import { apiRequest, storeToken } from '../api/client';

export default function AddUserModal({ open, onClose, currentUser, onUserSwitched }) {
  const dialogRef = useRef(null);
  const titleId = useId();
  const [users, setUsers] = useState([]);
  const [loadingUsers, setLoadingUsers] = useState(false);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const loadUsers = async () => {
    setLoadingUsers(true);
    try {
      const data = await apiRequest('/api/users');
      setUsers(data.users || []);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoadingUsers(false);
    }
  };

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open) {
      if (!dialog.open) dialog.showModal();
      loadUsers();
      setErrorMsg('');
      setSuccessMsg('');
    } else if (dialog.open) {
      dialog.close();
    }
  }, [open]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || 'closedBy' in HTMLDialogElement.prototype) return undefined;
    let pressedOutside = false;
    const outside = (e) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    const onDown = (e) => {
      pressedOutside = outside(e);
    };
    const onUp = (e) => {
      if (pressedOutside && outside(e)) onClose();
    };
    dialog.addEventListener('pointerdown', onDown);
    dialog.addEventListener('pointerup', onUp);
    return () => {
      dialog.removeEventListener('pointerdown', onDown);
      dialog.removeEventListener('pointerup', onUp);
    };
  }, [onClose]);

  const handleAddUser = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setSuccessMsg('');
    setSubmitting(true);
    try {
      const res = await apiRequest('/api/users/add', {
        method: 'POST',
        body: JSON.stringify({
          name,
          email,
          phone_number: phone,
          password,
        }),
      });
      setUsers((prev) => [...prev, res.user]);
      setSuccessMsg(`Added ${res.user.name}.`);
      setName('');
      setEmail('');
      setPhone('');
      setPassword('');
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSwitchProfile = async (userId) => {
    setErrorMsg('');
    try {
      const res = await apiRequest('/api/users/switch', {
        method: 'POST',
        body: JSON.stringify({ user_id: userId }),
      });
      storeToken(res.token, true);
      onUserSwitched(res.user);
      onClose();
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  return (
    <dialog
      ref={dialogRef}
      closedby="any"
      aria-labelledby={titleId}
      onClose={() => {
        if (dialogRef.current) dialogRef.current.returnValue = '';
        onClose();
      }}
      className="w-full max-w-2xl rounded-2xl border border-[#E5E2DC] bg-[#FAF9F6] p-0 text-[#1F2328] shadow-2xl"
    >
      <div className="flex items-center justify-between px-6 py-4 bg-white border-b border-[#E5E2DC]">
        <h1 id={titleId} className="font-serif text-xl font-medium text-[#1F2328]">
          Users &amp; Profiles
        </h1>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close modal"
          className="p-1.5 rounded-lg text-[#656D76] hover:text-[#1F2328] hover:bg-[#F3F1EC]"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="p-6 grid md:grid-cols-2 gap-6">
        <form onSubmit={handleAddUser} className="space-y-3 bg-white p-4 rounded-xl border border-[#E5E2DC]">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#1F2328]">
            <UserPlus className="w-4 h-4 text-[#C85A32]" />
            <span>Add User</span>
          </div>

          {errorMsg && (
            <div role="alert" className="flex items-start gap-2 p-2.5 rounded-lg bg-[#FDF3F1] text-xs text-[#9B2915]">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
          )}
          {successMsg && (
            <div className="flex items-start gap-2 p-2.5 rounded-lg bg-[#EFF8F3] text-xs text-[#2E7D5B]">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{successMsg}</span>
            </div>
          )}

          <div>
            <label htmlFor="add-user-name" className="block text-xs font-medium text-[#656D76] mb-1">
              Name
            </label>
            <input
              id="add-user-name"
              type="text"
              required
              minLength={2}
              autoFocus
              autoComplete="name"
              placeholder="Full name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="editorial-input w-full px-3 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-lg focus:outline-none focus:border-[#C85A32]"
            />
          </div>

          <div>
            <label htmlFor="add-user-email" className="block text-xs font-medium text-[#656D76] mb-1">
              Email
            </label>
            <input
              id="add-user-email"
              type="email"
              required
              spellCheck={false}
              autoComplete="off"
              placeholder="name@domain.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="editorial-input w-full px-3 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-lg focus:outline-none focus:border-[#C85A32]"
            />
          </div>

          <div>
            <label htmlFor="add-user-phone" className="block text-xs font-medium text-[#656D76] mb-1">
              Phone Number
            </label>
            <input
              id="add-user-phone"
              type="tel"
              required
              inputMode="tel"
              placeholder="+1 415 555 0177"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="editorial-input w-full px-3 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-lg focus:outline-none focus:border-[#C85A32]"
            />
          </div>

          <div>
            <label htmlFor="add-user-pw" className="block text-xs font-medium text-[#656D76] mb-1">
              Set Password
            </label>
            <div className="relative">
              <input
                id="add-user-pw"
                type={showPw ? 'text' : 'password'}
                required
                minLength={6}
                autoComplete="new-password"
                placeholder="Min 6 characters"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="editorial-input w-full pl-3 pr-9 py-2 text-sm bg-[#FAF9F6] border border-[#E5E2DC] rounded-lg focus:outline-none focus:border-[#C85A32]"
              />
              <button
                type="button"
                onClick={() => setShowPw((v) => !v)}
                aria-label={showPw ? 'Hide password' : 'Show password'}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1 text-[#656D76]"
              >
                {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2 px-3 rounded-lg bg-[#C85A32] hover:bg-[#B24D27] text-white text-sm font-medium transition-colors disabled:opacity-60"
          >
            {submitting ? 'Adding...' : 'Add User'}
          </button>
        </form>

        <div className="bg-white p-4 rounded-xl border border-[#E5E2DC]">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <Users className="w-4 h-4 text-[#2E7D5B]" />
              <span>All Users ({users.length})</span>
            </div>
            <button
              type="button"
              onClick={loadUsers}
              className="p-1 text-[#656D76] hover:text-[#1F2328]"
              title="Refresh list"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingUsers ? 'animate-spin' : ''}`} />
            </button>
          </div>

          <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
            {users.map((u) => {
              const isActive = currentUser?.id === u.id;
              return (
                <div
                  key={u.id}
                  className={`p-2.5 rounded-lg border flex items-center justify-between gap-2 ${
                    isActive ? 'bg-[#FAF9F6] border-[#C85A32]/50' : 'bg-[#FAF9F6]/40 border-[#E5E2DC]'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="text-sm font-medium truncate">{u.name}</span>
                      {isActive && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#C85A32]/15 text-[#C85A32] font-medium">
                          Active
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-[#656D76] truncate">{u.email}</p>
                    <p className="text-[11px] text-[#656D76]">{u.phone_number}</p>
                  </div>
                  {!isActive && (
                    <button
                      type="button"
                      onClick={() => handleSwitchProfile(u.id)}
                      className="shrink-0 px-2.5 py-1 rounded-md border border-[#E5E2DC] bg-white hover:bg-[#F3F1EC] text-xs font-medium"
                    >
                      Switch
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </dialog>
  );
}
