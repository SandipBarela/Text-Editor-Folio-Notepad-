import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  BookOpen,
  Download,
  FilePlus2,
  FileText,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Redo2,
  Save,
  Search,
  Trash2,
  Undo2,
  UserPlus,
  X,
} from 'lucide-react';
import { apiRequest, clearStoredToken } from '../api/client';
import AddUserModal from './AddUserModal';

export default function EditorWorkspace({ user, setUser, onLoggedOut }) {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [addUserOpen, setAddUserOpen] = useState(false);

  const [documents, setDocuments] = useState([]);
  const [activeDoc, setActiveDoc] = useState(null);
  const [lines, setLines] = useState([]);
  const [stats, setStats] = useState({ line_count: 1, word_count: 0, char_count: 0 });
  const [undoCount, setUndoCount] = useState(0);
  const [redoCount, setRedoCount] = useState(0);
  const [cursorPos, setCursorPos] = useState({ line: 1, col: 1 });
  const [saveStatus, setSaveStatus] = useState('Saved');

  const [newDocTitle, setNewDocTitle] = useState('');
  const [creatingDoc, setCreatingDoc] = useState(false);

  const [findOpen, setFindOpen] = useState(false);
  const [findPattern, setFindPattern] = useState('');
  const [replaceText, setReplaceText] = useState('');
  const [findInfo, setFindInfo] = useState(null);

  const lineRefs = useRef({});
  const updateTimers = useRef({});

  const applyDocPayload = useCallback((payload) => {
    if (payload.document) setActiveDoc(payload.document);
    if (payload.lines) setLines(payload.lines);
    if (payload.stats) setStats(payload.stats);
    if (payload.undo_redo) {
      setUndoCount(payload.undo_redo.undo_count || 0);
      setRedoCount(payload.undo_redo.redo_count || 0);
    }
  }, []);

  const fetchDocuments = useCallback(async () => {
    const data = await apiRequest('/api/workspace/overview');
    setDocuments(data.documents || []);
    return data.documents || [];
  }, []);

  const openDocument = useCallback(
    async (docId) => {
      if (!docId) return;
      const detail = await apiRequest(`/api/documents/${docId}`);
      applyDocPayload(detail);
      setFindInfo(null);
      setCursorPos({ line: 1, col: 1 });
      setSaveStatus('Saved');
    },
    [applyDocPayload]
  );

  useEffect(() => {
    (async () => {
      try {
        const docs = await fetchDocuments();
        if (docs.length > 0) {
          await openDocument(docs[0].id);
        }
      } catch {
        // handled by auth gate
      }
    })();
  }, [fetchDocuments, openDocument]);

  const flushSave = useCallback(async () => {
    if (!activeDoc) return;
    try {
      await apiRequest(`/api/documents/${activeDoc.id}/save-flush`, { method: 'POST' });
      setSaveStatus('Saved');
      await fetchDocuments();
    } catch {
      setSaveStatus('Unsaved');
    }
  }, [activeDoc, fetchDocuments]);

  const handleLineChange = (lineId, newContent, cursorCol, lineNum) => {
    setLines((prev) => prev.map((l) => (l.line_id === lineId ? { ...l, content: newContent, cursor_col: cursorCol } : l)));
    setCursorPos({ line: lineNum, col: cursorCol + 1 });
    setSaveStatus('Saving...');

    if (updateTimers.current[lineId]) clearTimeout(updateTimers.current[lineId]);
    updateTimers.current[lineId] = setTimeout(async () => {
      if (!activeDoc) return;
      try {
        const res = await apiRequest(`/api/documents/${activeDoc.id}/line/update`, {
          method: 'POST',
          body: JSON.stringify({ line_id: lineId, content: newContent, cursor_col: cursorCol }),
        });
        applyDocPayload(res);
        await apiRequest(`/api/documents/${activeDoc.id}/save-flush`, { method: 'POST' });
        setSaveStatus('Saved');
      } catch {
        setSaveStatus('Unsaved');
      }
    }, 240);
  };

  const focusLine = (lineId, col = 0, lineNum = 1) => {
    requestAnimationFrame(() => {
      const el = lineRefs.current[lineId];
      if (el) {
        el.focus();
        const clamped = Math.max(0, Math.min(col, el.value.length));
        el.setSelectionRange(clamped, clamped);
        setCursorPos({ line: lineNum, col: clamped + 1 });
      }
    });
  };

  const handlePaste = async (e, idx) => {
    const pasted = e.clipboardData.getData('text');
    if (!pasted.includes('\n') || !activeDoc) return;
    e.preventDefault();
    const before = lines.slice(0, idx).map((l) => l.content);
    const currentLine = lines[idx];
    const selStart = e.currentTarget.selectionStart ?? currentLine.content.length;
    const selEnd = e.currentTarget.selectionEnd ?? selStart;
    const merged =
      currentLine.content.slice(0, selStart) + pasted.replace(/\r\n/g, '\n') + currentLine.content.slice(selEnd);
    const after = lines.slice(idx + 1).map((l) => l.content);
    const fullText = [...before, merged, ...after].join('\n');

    const res = await apiRequest(`/api/documents/${activeDoc.id}/sync-content`, {
      method: 'POST',
      body: JSON.stringify({ content: fullText }),
    });
    applyDocPayload(res);
    setSaveStatus('Saved');
  };

  const handleLineKeyDown = async (e, line, idx) => {
    if (!activeDoc) return;
    if (e.key === 'Enter') {
      e.preventDefault();
      const col = e.currentTarget.selectionStart ?? line.content.length;
      const res = await apiRequest(`/api/documents/${activeDoc.id}/line/split`, {
        method: 'POST',
        body: JSON.stringify({ line_id: line.line_id, col }),
      });
      applyDocPayload(res);
      setSaveStatus('Saved');
      if (res.split?.new_line_id) focusLine(res.split.new_line_id, 0, idx + 2);
    } else if (
      e.key === 'Backspace' &&
      (e.currentTarget.selectionStart ?? 0) === 0 &&
      (e.currentTarget.selectionEnd ?? 0) === 0 &&
      idx > 0
    ) {
      e.preventDefault();
      const res = await apiRequest(`/api/documents/${activeDoc.id}/line/merge`, {
        method: 'POST',
        body: JSON.stringify({ line_id: line.line_id }),
      });
      applyDocPayload(res);
      setSaveStatus('Saved');
      if (res.merge?.target_line_id) focusLine(res.merge.target_line_id, res.merge.join_col, idx);
    } else if (e.key === 'ArrowUp' && idx > 0) {
      e.preventDefault();
      const prevLine = lines[idx - 1];
      focusLine(prevLine.line_id, e.currentTarget.selectionStart ?? 0, idx);
    } else if (e.key === 'ArrowDown' && idx < lines.length - 1) {
      e.preventDefault();
      const nextLine = lines[idx + 1];
      focusLine(nextLine.line_id, e.currentTarget.selectionStart ?? 0, idx + 2);
    }
  };

  const handleUndo = useCallback(async () => {
    if (!activeDoc || undoCount === 0) return;
    const res = await apiRequest(`/api/documents/${activeDoc.id}/undo`, { method: 'POST' });
    applyDocPayload(res);
    setSaveStatus('Saved');
  }, [activeDoc, undoCount, applyDocPayload]);

  const handleRedo = useCallback(async () => {
    if (!activeDoc || redoCount === 0) return;
    const res = await apiRequest(`/api/documents/${activeDoc.id}/redo`, { method: 'POST' });
    applyDocPayload(res);
    setSaveStatus('Saved');
  }, [activeDoc, redoCount, applyDocPayload]);

  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
        e.preventDefault();
        setFindOpen((v) => !v);
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        flushSave();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey) {
        e.preventDefault();
        handleUndo();
      } else if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'y' || (e.key.toLowerCase() === 'z' && e.shiftKey))) {
        e.preventDefault();
        handleRedo();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [flushSave, handleUndo, handleRedo]);

  const handleCreateDoc = async (e) => {
    e.preventDefault();
    if (!newDocTitle.trim()) return;
    const res = await apiRequest('/api/documents', {
      method: 'POST',
      body: JSON.stringify({ title: newDocTitle.trim(), initial_content: '' }),
    });
    setNewDocTitle('');
    setCreatingDoc(false);
    await fetchDocuments();
    await openDocument(res.document.id);
  };

  const handleDeleteDoc = async (docId) => {
    if (documents.length <= 1) return;
    await apiRequest(`/api/documents/${docId}`, { method: 'DELETE' });
    const docs = await fetchDocuments();
    if (docId === activeDoc?.id && docs.length > 0) {
      await openDocument(docs[0].id);
    }
  };

  const handleFindReplace = async (replaceAll = false) => {
    if (!activeDoc || !findPattern) return;
    const res = await apiRequest('/api/dsa/kmp', {
      method: 'POST',
      body: JSON.stringify({
        doc_id: activeDoc.id,
        pattern: findPattern,
        replacement: replaceAll ? replaceText : null,
        replace_all: true,
      }),
    });
    setFindInfo({
      matches: res.match_count,
      replaced: res.replaced_count,
      occurrences: res.occurrences || [],
    });
    if (replaceAll && res.lines) {
      applyDocPayload(res);
      setSaveStatus('Saved');
    }
  };

  const handleDownloadTxt = () => {
    if (!activeDoc) return;
    const text = lines.map((l) => l.content).join('\n');
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${activeDoc.title.replace(/[^\w\s-]/g, '').trim() || 'note'}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleLogout = async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' });
    } catch {
      // ignore
    }
    clearStoredToken();
    onLoggedOut();
  };

  const matchedLineSet = useMemo(() => {
    const s = new Set();
    (findInfo?.occurrences || []).forEach((o) => s.add(o.line_id));
    return s;
  }, [findInfo]);

  return (
    <div className="h-screen flex flex-col bg-[#FAF9F6] text-[#1F2328] overflow-hidden">
      {/* Clean Notepad Header */}
      <header className="h-13 shrink-0 px-3 sm:px-4 py-2 bg-white border-b border-[#E5E2DC] flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <button
            type="button"
            onClick={() => setSidebarOpen((v) => !v)}
            aria-label="Toggle notes list"
            className="p-1.5 rounded-lg text-[#656D76] hover:text-[#1F2328] hover:bg-[#F3F1EC]"
          >
            {sidebarOpen ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
          </button>

          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-[#C85A32] text-white flex items-center justify-center">
              <BookOpen className="w-3.5 h-3.5" />
            </div>
            <span className="font-serif text-lg font-semibold hidden sm:inline">Folio Notepad</span>
          </div>

          <span className="text-[#E5E2DC] hidden md:inline">/</span>
          <span className="text-sm font-medium truncate max-w-[200px] hidden md:inline">
            {activeDoc?.title || 'Untitled Note'}
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={handleUndo}
            disabled={undoCount === 0}
            title="Undo (Ctrl+Z)"
            className="px-2 py-1.5 rounded-lg border border-[#E5E2DC] bg-white hover:bg-[#F3F1EC] text-xs flex items-center gap-1 disabled:opacity-40"
          >
            <Undo2 className="w-3.5 h-3.5" />
            <span className="hidden lg:inline">Undo</span>
          </button>
          <button
            type="button"
            onClick={handleRedo}
            disabled={redoCount === 0}
            title="Redo (Ctrl+Y)"
            className="px-2 py-1.5 rounded-lg border border-[#E5E2DC] bg-white hover:bg-[#F3F1EC] text-xs flex items-center gap-1 disabled:opacity-40"
          >
            <Redo2 className="w-3.5 h-3.5" />
            <span className="hidden lg:inline">Redo</span>
          </button>

          <button
            type="button"
            onClick={() => setFindOpen((v) => !v)}
            title="Find & Replace (Ctrl+F)"
            className={`px-2.5 py-1.5 rounded-lg border text-xs font-medium flex items-center gap-1.5 ${
              findOpen ? 'bg-[#FFF7F4] border-[#C85A32] text-[#C85A32]' : 'bg-white border-[#E5E2DC] hover:bg-[#F3F1EC]'
            }`}
          >
            <Search className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Find</span>
          </button>

          <button
            type="button"
            onClick={flushSave}
            title="Save (Ctrl+S)"
            className="px-2.5 py-1.5 rounded-lg border border-[#E5E2DC] bg-white hover:bg-[#F3F1EC] text-xs font-medium flex items-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5 text-[#2E7D5B]" />
            <span className="hidden md:inline">Save</span>
          </button>

          <button
            type="button"
            onClick={handleDownloadTxt}
            title="Download as .txt"
            className="p-1.5 sm:px-2.5 sm:py-1.5 rounded-lg border border-[#E5E2DC] bg-white hover:bg-[#F3F1EC] text-xs font-medium flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5 text-[#656D76]" />
            <span className="hidden xl:inline">Export .txt</span>
          </button>

          <button
            type="button"
            onClick={() => setAddUserOpen(true)}
            className="flex items-center gap-2 pl-2 pr-2.5 py-1 rounded-full bg-[#F3F1EC] hover:bg-[#EAE6DD] border border-[#E5E2DC] text-xs ml-1"
            title="Add or switch user"
          >
            <span className="w-5 h-5 rounded-full bg-[#C85A32] text-white text-[10px] font-semibold flex items-center justify-center">
              {user.name.slice(0, 1).toUpperCase()}
            </span>
            <span className="hidden sm:inline font-medium max-w-[110px] truncate">{user.name}</span>
            <UserPlus className="w-3.5 h-3.5 text-[#C85A32]" />
          </button>

          <button
            type="button"
            onClick={handleLogout}
            title="Sign out"
            className="p-1.5 rounded-lg text-[#656D76] hover:text-[#B93822] hover:bg-[#FDF3F1]"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </header>

      {/* Main Notepad Body */}
      <div className="flex-1 flex min-h-0 overflow-hidden">
        {sidebarOpen && (
          <aside className="w-60 shrink-0 bg-[#F3F1EC] border-r border-[#E5E2DC] flex flex-col p-3 space-y-3 overflow-y-auto">
            <div className="flex items-center justify-between px-1">
              <span className="text-xs font-semibold text-[#656D76] uppercase tracking-wider">Notes</span>
              <button
                type="button"
                onClick={() => setCreatingDoc((v) => !v)}
                className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-white border border-[#E5E2DC] hover:bg-[#FAF9F6] text-xs font-medium text-[#C85A32]"
              >
                <FilePlus2 className="w-3.5 h-3.5" />
                <span>New</span>
              </button>
            </div>

            {creatingDoc && (
              <form onSubmit={handleCreateDoc} className="flex gap-1">
                <input
                  type="text"
                  autoFocus
                  placeholder="Note title..."
                  value={newDocTitle}
                  onChange={(e) => setNewDocTitle(e.target.value)}
                  className="flex-1 min-w-0 px-2.5 py-1.5 text-xs rounded-lg bg-white border border-[#E5E2DC] focus:outline-none focus:border-[#C85A32]"
                />
                <button type="submit" className="px-2.5 py-1.5 rounded-lg bg-[#C85A32] text-white text-xs font-medium">
                  Create
                </button>
              </form>
            )}

            <div className="space-y-1">
              {documents.map((doc) => {
                const isActive = doc.id === activeDoc?.id;
                return (
                  <div
                    key={doc.id}
                    className={`group flex items-center justify-between gap-1 px-2.5 py-2 rounded-lg text-xs transition-colors ${
                      isActive
                        ? 'bg-white text-[#1F2328] font-semibold shadow-sm border border-[#E5E2DC]'
                        : 'text-[#656D76] hover:text-[#1F2328] hover:bg-[#EAE6DD]/60'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => openDocument(doc.id)}
                      className="flex items-center gap-2 min-w-0 flex-1 text-left"
                    >
                      <FileText className={`w-3.5 h-3.5 shrink-0 ${isActive ? 'text-[#C85A32]' : ''}`} />
                      <span className="truncate">{doc.title}</span>
                    </button>
                    {documents.length > 1 && (
                      <button
                        type="button"
                        onClick={() => handleDeleteDoc(doc.id)}
                        title="Delete note"
                        className="opacity-0 group-hover:opacity-100 p-1 text-[#656D76] hover:text-[#B93822]"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </aside>
        )}

        {/* Pure Notepad Writing Area */}
        <main
          className="flex-1 overflow-y-auto bg-[#FAF9F6] px-4 sm:px-10 py-6 cursor-text"
          onClick={(e) => {
            if (e.target === e.currentTarget && lines.length > 0) {
              const last = lines[lines.length - 1];
              focusLine(last.line_id, last.content.length, lines.length);
            }
          }}
        >
          <div className="max-w-3xl mx-auto space-y-4">
            {findOpen && (
              <div
                onClick={(e) => e.stopPropagation()}
                className="p-3 rounded-xl bg-white border border-[#E5E2DC] shadow-sm space-y-2"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    type="text"
                    value={findPattern}
                    onChange={(e) => setFindPattern(e.target.value)}
                    placeholder="Find..."
                    className="flex-1 min-w-[140px] px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] text-xs"
                  />
                  <input
                    type="text"
                    value={replaceText}
                    onChange={(e) => setReplaceText(e.target.value)}
                    placeholder="Replace with..."
                    className="flex-1 min-w-[140px] px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => handleFindReplace(false)}
                    className="px-3 py-1.5 rounded-lg bg-[#C85A32] text-white text-xs font-medium"
                  >
                    Find
                  </button>
                  <button
                    type="button"
                    onClick={() => handleFindReplace(true)}
                    className="px-3 py-1.5 rounded-lg bg-[#F3F1EC] border border-[#E5E2DC] text-xs font-medium"
                  >
                    Replace All
                  </button>
                  <button type="button" onClick={() => setFindOpen(false)} className="p-1 text-[#656D76]">
                    <X className="w-4 h-4" />
                  </button>
                </div>
                {findInfo && (
                  <p className="text-xs text-[#656D76]">
                    {findInfo.replaced > 0
                      ? `Replaced ${findInfo.replaced} occurrence(s).`
                      : `${findInfo.matches} match(es) found.`}
                  </p>
                )}
              </div>
            )}

            <h1 className="font-serif text-3xl sm:text-4xl font-medium text-[#1F2328] tracking-tight pb-2 border-b border-[#E5E2DC]">
              {activeDoc?.title || 'Untitled Note'}
            </h1>

            <div
              onClick={(e) => e.stopPropagation()}
              className="bg-white border border-[#E5E2DC] rounded-2xl shadow-[0_4px_20px_rgba(31,35,40,0.04)] p-4 sm:p-7 min-h-[62vh]"
            >
              <div className="space-y-0.5">
                {lines.map((line, idx) => {
                  const isMatched = matchedLineSet.has(line.line_id);
                  return (
                    <div
                      key={line.line_id}
                      className={`flex items-center gap-3 rounded px-1.5 ${
                        isMatched ? 'bg-[#FFF3CD]/60' : 'hover:bg-[#FAF9F6]'
                      }`}
                    >
                      <span className="w-7 shrink-0 text-right font-mono text-[11px] text-[#B5AFA4] select-none">
                        {idx + 1}
                      </span>
                      <input
                        ref={(el) => {
                          if (el) lineRefs.current[line.line_id] = el;
                        }}
                        type="text"
                        value={line.content}
                        onFocus={(e) => setCursorPos({ line: idx + 1, col: (e.target.selectionStart ?? 0) + 1 })}
                        onClick={(e) => setCursorPos({ line: idx + 1, col: (e.currentTarget.selectionStart ?? 0) + 1 })}
                        onChange={(e) =>
                          handleLineChange(line.line_id, e.target.value, e.target.selectionStart ?? e.target.value.length, idx + 1)
                        }
                        onKeyDown={(e) => handleLineKeyDown(e, line, idx)}
                        onPaste={(e) => handlePaste(e, idx)}
                        placeholder={idx === 0 && lines.length === 1 ? 'Start typing your note...' : ''}
                        className="w-full bg-transparent focus:outline-none py-1 font-mono text-[14px] leading-relaxed text-[#1F2328]"
                      />
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </main>
      </div>

      {/* Classic Notepad Bottom Status Bar */}
      <footer className="h-8 shrink-0 px-4 bg-[#F3F1EC] border-t border-[#E5E2DC] flex items-center justify-between text-[11px] text-[#656D76]">
        <div className="flex items-center gap-2">
          <span className={`w-1.5 h-1.5 rounded-full ${saveStatus === 'Saved' ? 'bg-[#2E7D5B]' : 'bg-[#C85A32]'}`} />
          <span>{saveStatus}</span>
        </div>
        <div className="flex items-center gap-4 font-mono">
          <span>
            Ln {cursorPos.line}, Col {cursorPos.col}
          </span>
          <span>{stats.line_count} lines</span>
          <span>{stats.word_count} words</span>
          <span>{stats.char_count} chars</span>
        </div>
      </footer>

      <AddUserModal
        open={addUserOpen}
        onClose={() => setAddUserOpen(false)}
        currentUser={user}
        onUserSwitched={(newUser) => {
          setUser(newUser);
          fetchDocuments();
        }}
      />
    </div>
  );
}
