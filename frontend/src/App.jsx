import React, { useEffect, useState } from 'react';
import { apiRequest, clearStoredToken, getStoredToken } from './api/client';
import EditorWorkspace from './components/EditorWorkspace';
import LoginRegister from './components/LoginRegister';

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);

  useEffect(() => {
    (async () => {
      const token = getStoredToken();
      if (!token) {
        setCheckingAuth(false);
        return;
      }
      try {
        const me = await apiRequest('/api/auth/me');
        setUser(me.user);
      } catch {
        clearStoredToken();
        setUser(null);
      } finally {
        setCheckingAuth(false);
      }
    })();
  }, []);

  if (checkingAuth) {
    return (
      <div className="min-h-screen bg-[#FAF9F6] flex items-center justify-center text-sm text-[#656D76]">
        Opening Notepad...
      </div>
    );
  }

  if (!user) {
    return <LoginRegister onAuthenticated={(u) => setUser(u)} />;
  }

  return <EditorWorkspace user={user} setUser={setUser} onLoggedOut={() => setUser(null)} />;
}
