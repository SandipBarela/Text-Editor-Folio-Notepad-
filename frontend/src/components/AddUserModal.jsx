import React, { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Check, Loader2, UserPlus, Users, X } from 'lucide-react';
import { apiRequest, storeToken } from '../api/client';

const FIELDS = [
  { key: 'name', label: 'Name', type: 'text', placeholder: 'Full name', autoComplete: 'name' },
  { key: 'email', label: 'Email', type: 'email', placeholder: 'user@example.com', autoComplete: 'email', spellCheck: false },
  { key: 'phone', label: 'Phone Number', type: 'tel', placeholder: '+91 98765 43210', inputMode: 'tel', autoComplete: 'tel' },
  { key: 'password', label: 'Set Password', type: 'password', placeholder: 'Min 6 characters', minLength: 6, autoComplete: 'new-password' },
];

const EMPTY_FORM = { name: '', email: '', phone: '', password: '' };

export default function AddUserModal({ open, onClose, currentUser, onUserSwitched }) {
  const dialogRef = useRef(null);
  const titleId = useId();
  const baseId = useId();

  const [users, setUsers] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [loadingUsers, setLoadingUsers] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [switchingId, setSwitchingId] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadUsers = useCallback(async () => {
    setLoadingUsers(true);
    try {
      const res = await apiRequest('/api/users');
      setUsers(res.users || []);
    } catch (err) {
      setError(err.message || 'Unable to load users.');
    } finally {
      setLoadingUsers(false);
    }
  }, []);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open) {
      if (!dialog.open) dialog.showModal();
      setError('');
      setNotice('');
      loadUsers();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [open, loadUsers]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || 'closedBy' in HTMLDialogElement.prototype) return undefined;
    let pressedOutside = false;
    const isOutside = (e) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    const onDown = (e) => {
      pressedOutside = isOutside(e);
    };
    const onUp = (e) => {
      if (pressedOutside && isOutside(e)) onClose();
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
    setError('');
    setNotice('');
    setSubmitting(true);
    try {
      const res = await apiRequest('/api/users/add', {
        method: 'POST',
        body: JSON.stringify({
          name: form.name.trim(),
          email: form.email.trim(),
          phone_number: form.phone.trim(),
          password: form.password,
        }),
      });
      setForm(EMPTY_FORM);
      setNotice(`Added user ${res.user?.name || 'profile'} to workspace.`);
      await loadUsers();
    } catch (err) {
      setError(err.message || 'Failed to add user.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSwitchProfile = async (userId) => {
    setError('');
    setSwitchingId(userId);
    try {
      const res = await apiRequest('/api/users/switch', {
        method: 'POST',
        body: JSON.stringify({ user_id: userId }),
      });
      if (res.token) storeToken(res.token, true);
      onUserSwitched?.(res.user);
      onClose();
    } catch (err) {
      setError(err.message || 'Failed to switch user.');
    } finally {
      setSwitchingId('');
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
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#EAF4EF] text-[#2E7D5B] flex items-center justify-center">
            <Users className="w-4 h-4" />
          </div>
          <div>
            <h1 id={titleId} className="font-serif text-lg font-medium text-[#1F2328]">
              Workspace Users
            </h1>
            <p className="text-xs text-[#6E6A63]">Add a new user profile or switch active user</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close modal"
          className="p-1.5 rounded-lg text-[#6E6A63] hover:bg-[#F3F1EC] hover:text-[#1F2328]"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="p-6 space-y-5 max-h-[80vh] overflow-y-auto">
        {error && (
          <div className="rounded-xl border border-[#F2C6BF] bg-[#FDF3F1] px-3.5 py-2.5 text-xs text-[#B93822]">
            {error}
          </div>
        )}
        {notice && (
          <div className="rounded-xl border border-[#BFE3D1] bg-[#EAF4EF] px-3.5 py-2.5 text-xs text-[#2E7D5B]">
            {notice}
          </div>
        )}

        <form onSubmit={handleAddUser} className="rounded-xl border border-[#E5E2DC] bg-white p-4 space-y-3">
          <div className="flex items-center gap-2 text-sm font-medium text-[#1F2328]">
            <UserPlus className="w-4 h-4 text-[#2E7D5B]" />
            <span>Add New User</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {FIELDS.map(({ key, label, ...props }) => (
              <div key={key}>
                <label htmlFor={`${baseId}-${key}`} className="block text-xs text-[#57606A] mb-1">
                  {label}
                </label>
                <input
                  id={`${baseId}-${key}`}
                  name={key}
                  required
                  {...props}
                  value={form[key]}
                  onChange={(e) => setForm((prev) => ({ ...prev, [key]: e.target.value }))}
                  className="editorial-input w-full rounded-lg border border-[#D8D3C8] bg-[#FAF9F6] px-3 py-2 text-sm focus:outline-none focus:border-[#2E7D5B] focus:bg-white"
                />
              </div>
            ))}
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2E7D5B] hover:bg-[#25664A] text-white text-xs font-medium transition disabled:opacity-60"
            >
              {submitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <UserPlus className="w-3.5 h-3.5" />}
              Add User
            </button>
          </div>
        </form>

        <div className="rounded-xl border border-[#E5E2DC] bg-white p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-medium text-[#1F2328]">Registered Users ({users.length})</h2>
            {loadingUsers && <Loader2 className="w-4 h-4 animate-spin text-[#6E6A63]" />}
          </div>
          <div className="space-y-2">
            {users.map((u) => {
              const isCurrent = currentUser?.id === u.id;
              return (
                <div
                  key={u.id}
                  className="flex items-center justify-between gap-3 rounded-lg border border-[#EEECE6] bg-[#FAF9F6] px-3.5 py-2.5"
                >
                  <div className="min-w-0">
                    <div className="text-sm font-medium text-[#1F2328] truncate">
                      {u.name} {isCurrent && <span className="text-xs text-[#2E7D5B]">(Active)</span>}
                    </div>
                    <div className="text-xs text-[#6E6A63] truncate">
                      {u.email} · {u.phone}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={isCurrent || switchingId === u.id}
                    onClick={() => handleSwitchProfile(u.id)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-medium inline-flex items-center gap-1.5 transition ${
                      isCurrent
                        ? 'bg-[#EAF4EF] text-[#2E7D5B] cursor-default'
                        : 'border border-[#D8D3C8] bg-white hover:bg-[#F3F1EC] text-[#1F2328]'
                    }`}
                  >
                    {switchingId === u.id ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : isCurrent ? (
                      <Check className="w-3.5 h-3.5" />
                    ) : null}
                    {isCurrent ? 'Current' : 'Switch'}
                  </button>
                </div>
              );
            })}
            {!loadingUsers && users.length === 0 && (
              <p className="text-xs text-[#6E6A63] py-3 text-center">No users found.</p>
            )}
          </div>
        </div>
      </div>
    </dialog>
  );
}
