import React, { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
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
  ScanText,
  Search,
  Trash2,
  Undo2,
  UserPlus,
  X,
} from 'lucide-react';
import { apiRequest, clearStoredToken } from '../api/client';
import { runClientOcr } from '../utils/ocrEngine';
import AddUserModal from './AddUserModal';
import OcrSnapModal from './OcrSnapModal';

let localSeq = 1000;
function nextLocalLineId() {
  localSeq += 1;
  return `ln-loc-${localSeq}`;
}

function computeStats(lineList) {
  let words = 0;
  let chars = 0;
  for (let i = 0; i < lineList.length; i += 1) {
    const c = lineList[i].content || '';
    chars += c.length;
    const trimmed = c.trim();
    if (trimmed) {
      words += trimmed.split(/\s+/).length;
    }
  }
  return { line_count: lineList.length, word_count: words, char_count: chars };
}

const LineRow = memo(function LineRow({
  line,
  idx,
  isMatched,
  isOnlyLine,
  registerRef,
  onTrackCursor,
  onChangeLine,
  onKeyDownLine,
  onPasteLine,
}) {
  return (
    <div
      className={`flex items-center gap-3 rounded px-1.5 ${
        isMatched ? 'bg-[#FFF3CD]/60' : 'hover:bg-[#FAF9F6]'
      }`}
    >
      <span className="w-7 shrink-0 text-right font-mono text-[11px] text-[#B5AFA4] select-none">
        {idx + 1}
      </span>
      <input
        ref={(el) => registerRef(line.line_id, el)}
        type="text"
        value={line.content}
        onFocus={(e) => onTrackCursor(idx, line.line_id, e.currentTarget)}
        onClick={(e) => onTrackCursor(idx, line.line_id, e.currentTarget)}
        onKeyUp={(e) => onTrackCursor(idx, line.line_id, e.currentTarget)}
        onChange={(e) => onChangeLine(idx, line.line_id, e.target.value, e.target.selectionStart ?? e.target.value.length)}
        onKeyDown={(e) => onKeyDownLine(e, line, idx)}
        onPaste={(e) => onPasteLine(e, idx, line.line_id)}
        placeholder={idx === 0 && isOnlyLine ? 'Start typing your note...' : ''}
        className="w-full bg-transparent focus:outline-none py-1 font-mono text-[14px] leading-relaxed text-[#1F2328]"
      />
    </div>
  );
});

export default function EditorWorkspace({ user, setUser, onLoggedOut }) {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [addUserOpen, setAddUserOpen] = useState(false);
  const [ocrModalOpen, setOcrModalOpen] = useState(false);
  const [isDraggingImage, setIsDraggingImage] = useState(false);
  const [ocrToast, setOcrToast] = useState(null);

  const [documents, setDocuments] = useState([]);
  const [activeDoc, setActiveDoc] = useState(null);
  const [lines, setLines] = useState([{ line_id: 'ln-0001', content: '' }]);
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
  const idleSaveTimer = useRef(null);
  const toastTimer = useRef(null);
  const dirtyVersionRef = useRef(0);
  const typingSnapshotTimer = useRef(null);
  const undoStackRef = useRef([]);
  const redoStackRef = useRef([]);
  const cursorRef = useRef({ lineIndex: 0, lineId: null, selectionStart: 0, selectionEnd: 0 });
  const linesRef = useRef(lines);
  linesRef.current = lines;

  const registerLineRef = useCallback((lineId, el) => {
    if (el) lineRefs.current[lineId] = el;
    else delete lineRefs.current[lineId];
  }, []);

  const stats = useMemo(() => computeStats(lines), [lines]);

  const showToast = useCallback((type, message, durationMs = 3500) => {
    if (toastTimer.current) clearTimeout(toastTimer.current);
    setOcrToast({ type, message });
    if (durationMs > 0) {
      toastTimer.current = setTimeout(() => setOcrToast(null), durationMs);
    }
  }, []);

  const pushUndoSnapshot = useCallback((snapshotLines) => {
    const copy = snapshotLines.map((l) => ({ line_id: l.line_id, content: l.content }));
    undoStackRef.current.push(copy);
    if (undoStackRef.current.length > 150) undoStackRef.current.shift();
    redoStackRef.current = [];
    setUndoCount(undoStackRef.current.length);
    setRedoCount(0);
  }, []);

  const fetchDocuments = useCallback(async () => {
    const data = await apiRequest('/api/workspace/overview');
    setDocuments(data.documents || []);
    return data.documents || [];
  }, []);

  const syncLinesToBackend = useCallback(
    async (docId, lineList, showSavedBanner = false) => {
      if (!docId) return;
      const versionAtStart = dirtyVersionRef.current;
      const fullContent = lineList.map((l) => l.content).join('\n');
      await apiRequest(`/api/documents/${docId}/sync-content`, {
        method: 'POST',
        body: JSON.stringify({ content: fullContent }),
      });
      await apiRequest(`/api/documents/${docId}/save-flush`, { method: 'POST' });

      // Never overwrite local editor lines if user typed again while sync was in flight
      if (dirtyVersionRef.current === versionAtStart) {
        setSaveStatus(showSavedBanner ? 'Data is saved in the database' : 'Saved');
      }
    },
    []
  );

  const scheduleIdleSave = useCallback(
    (docId) => {
      if (idleSaveTimer.current) clearTimeout(idleSaveTimer.current);
      idleSaveTimer.current = setTimeout(async () => {
        if (!docId) return;
        try {
          await syncLinesToBackend(docId, linesRef.current, false);
        } catch {
          setSaveStatus('Unsaved');
        }
      }, 1500);
    },
    [syncLinesToBackend]
  );

  const openDocument = useCallback(async (docId) => {
    if (!docId) return;
    if (idleSaveTimer.current) clearTimeout(idleSaveTimer.current);
    const detail = await apiRequest(`/api/documents/${docId}`);
    const loadedLines =
      detail.lines && detail.lines.length > 0 ? detail.lines : [{ line_id: 'ln-0001', content: '' }];
    setActiveDoc(detail.document);
    setLines(loadedLines);
    undoStackRef.current = [];
    redoStackRef.current = [];
    setUndoCount(0);
    setRedoCount(0);
    setFindInfo(null);
    setCursorPos({ line: 1, col: 1 });
    cursorRef.current = {
      lineIndex: 0,
      lineId: loadedLines[0]?.line_id || null,
      selectionStart: 0,
      selectionEnd: 0,
    };
    setSaveStatus('Saved');
  }, []);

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
    return () => {
      if (idleSaveTimer.current) clearTimeout(idleSaveTimer.current);
      if (typingSnapshotTimer.current) clearTimeout(typingSnapshotTimer.current);
      if (toastTimer.current) clearTimeout(toastTimer.current);
    };
  }, [fetchDocuments, openDocument]);

  const flushSave = useCallback(async () => {
    if (!activeDoc) return;
    if (idleSaveTimer.current) clearTimeout(idleSaveTimer.current);
    setSaveStatus('Saving...');
    try {
      await syncLinesToBackend(activeDoc.id, linesRef.current, true);
      showToast('success', 'Data is saved in the database');
      fetchDocuments();
    } catch (err) {
      setSaveStatus('Save failed');
      showToast('error', err.message || 'Failed to save data in the database', 4000);
    }
  }, [activeDoc, syncLinesToBackend, showToast, fetchDocuments]);

  const focusLine = useCallback((lineId, col = 0, lineNum = 1) => {
    requestAnimationFrame(() => {
      const el = lineRefs.current[lineId];
      if (el) {
        el.focus();
        const clamped = Math.max(0, Math.min(col, el.value.length));
        el.setSelectionRange(clamped, clamped);
        cursorRef.current = { lineIndex: lineNum - 1, lineId, selectionStart: clamped, selectionEnd: clamped };
        setCursorPos({ line: lineNum, col: clamped + 1 });
      }
    });
  }, []);

  const trackCursor = useCallback((idx, lineId, el) => {
    const start = el?.selectionStart ?? 0;
    const end = el?.selectionEnd ?? start;
    cursorRef.current = { lineIndex: idx, lineId, selectionStart: start, selectionEnd: end };
    setCursorPos((prev) => (prev.line === idx + 1 && prev.col === start + 1 ? prev : { line: idx + 1, col: start + 1 }));
  }, []);

  // Zero-lag synchronous local keystroke handler + debounced background save
  const handleLineChange = useCallback(
    (idx, lineId, newContent, cursorCol) => {
      if (!typingSnapshotTimer.current) {
        pushUndoSnapshot(linesRef.current);
      } else {
        clearTimeout(typingSnapshotTimer.current);
      }
      typingSnapshotTimer.current = setTimeout(() => {
        typingSnapshotTimer.current = null;
      }, 650);

      dirtyVersionRef.current += 1;
      setLines((prev) => {
        const next = prev.slice();
        next[idx] = { ...next[idx], content: newContent };
        return next;
      });
      cursorRef.current = { lineIndex: idx, lineId, selectionStart: cursorCol, selectionEnd: cursorCol };
      setCursorPos({ line: idx + 1, col: cursorCol + 1 });
      setSaveStatus('Unsaved');
      if (activeDoc) scheduleIdleSave(activeDoc.id);
    },
    [activeDoc, pushUndoSnapshot, scheduleIdleSave]
  );

  // Instant optimistic Enter split, Backspace merge, and Arrow navigation
  const handleLineKeyDown = useCallback(
    (e, line, idx) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        const col = e.currentTarget.selectionStart ?? line.content.length;
        const current = linesRef.current;
        pushUndoSnapshot(current);

        const leftText = line.content.slice(0, col);
        const rightText = line.content.slice(col);
        const newId = nextLocalLineId();
        const nextLines = [
          ...current.slice(0, idx),
          { ...line, content: leftText },
          { line_id: newId, content: rightText },
          ...current.slice(idx + 1),
        ];

        dirtyVersionRef.current += 1;
        setLines(nextLines);
        setSaveStatus('Unsaved');
        focusLine(newId, 0, idx + 2);
        if (activeDoc) scheduleIdleSave(activeDoc.id);
      } else if (
        e.key === 'Backspace' &&
        (e.currentTarget.selectionStart ?? 0) === 0 &&
        (e.currentTarget.selectionEnd ?? 0) === 0 &&
        idx > 0
      ) {
        e.preventDefault();
        const current = linesRef.current;
        pushUndoSnapshot(current);

        const prevLine = current[idx - 1];
        const joinCol = prevLine.content.length;
        const mergedContent = prevLine.content + line.content;
        const nextLines = [
          ...current.slice(0, idx - 1),
          { ...prevLine, content: mergedContent },
          ...current.slice(idx + 1),
        ];

        dirtyVersionRef.current += 1;
        setLines(nextLines);
        setSaveStatus('Unsaved');
        focusLine(prevLine.line_id, joinCol, idx);
        if (activeDoc) scheduleIdleSave(activeDoc.id);
      } else if (e.key === 'ArrowUp' && idx > 0) {
        e.preventDefault();
        const prevLine = linesRef.current[idx - 1];
        focusLine(prevLine.line_id, e.currentTarget.selectionStart ?? 0, idx);
      } else if (e.key === 'ArrowDown' && idx < linesRef.current.length - 1) {
        e.preventDefault();
        const nextLine = linesRef.current[idx + 1];
        focusLine(nextLine.line_id, e.currentTarget.selectionStart ?? 0, idx + 2);
      }
    },
    [activeDoc, focusLine, pushUndoSnapshot, scheduleIdleSave]
  );

  const insertTextAtCursor = useCallback(
    async (rawInserted) => {
      if (!activeDoc || !rawInserted) return;
      const currentLines = linesRef.current;
      if (currentLines.length === 0) return;

      pushUndoSnapshot(currentLines);
      let targetIdx = currentLines.findIndex((l) => l.line_id === cursorRef.current.lineId);
      if (targetIdx === -1) {
        targetIdx = Math.max(0, Math.min(cursorRef.current.lineIndex, currentLines.length - 1));
      }

      const targetLine = currentLines[targetIdx];
      const text = targetLine.content || '';
      const selStart = Math.max(0, Math.min(cursorRef.current.selectionStart ?? text.length, text.length));
      const selEnd = Math.max(selStart, Math.min(cursorRef.current.selectionEnd ?? selStart, text.length));

      const beforePart = text.slice(0, selStart);
      const afterPart = text.slice(selEnd);
      const normalized = rawInserted.replace(/\r\n/g, '\n');

      let insertion = normalized;
      if (normalized.includes('\n')) {
        if (beforePart.length > 0 && !beforePart.endsWith('\n')) insertion = `\n${insertion}`;
        if (afterPart.length > 0 && !afterPart.startsWith('\n')) insertion = `${insertion}\n`;
      }

      const combinedLines = `${beforePart}${insertion}${afterPart}`.split('\n').map((txt, offset) =>
        offset === 0 ? { ...targetLine, content: txt } : { line_id: nextLocalLineId(), content: txt }
      );
      const nextLines = [
        ...currentLines.slice(0, targetIdx),
        ...combinedLines,
        ...currentLines.slice(targetIdx + 1),
      ];

      dirtyVersionRef.current += 1;
      setLines(nextLines);
      setSaveStatus('Unsaved');
      scheduleIdleSave(activeDoc.id);
    },
    [activeDoc, pushUndoSnapshot, scheduleIdleSave]
  );

  const runBackgroundImageOcr = useCallback(
    async (imageBlob, sourceLabel = 'image') => {
      showToast('info', `Extracting text from ${sourceLabel}...`, 0);
      try {
        const res = await runClientOcr(imageBlob, ({ status, progress }) => {
          showToast('info', `${status} (${progress}%)`, 0);
        });
        const textToInsert = res.cleanedText || res.rawText;
        if (!textToInsert) {
          showToast('warn', 'No readable text detected in image.');
        } else {
          await insertTextAtCursor(textToInsert);
          showToast('success', 'Extracted text inserted at cursor.');
        }
      } catch (err) {
        showToast('error', err.message || 'OCR failed for image.');
      }
    },
    [insertTextAtCursor, showToast]
  );

  const handlePasteLine = useCallback(
    async (e, idx, lineId) => {
      const items = Array.from(e.clipboardData?.items || []);
      const imageItem = items.find((it) => it.type.startsWith('image/'));
      if (imageItem) {
        e.preventDefault();
        trackCursor(idx, lineId, e.currentTarget);
        const blob = imageItem.getAsFile();
        if (blob) await runBackgroundImageOcr(blob, 'pasted image');
        return;
      }

      const pasted = e.clipboardData.getData('text');
      if (!pasted.includes('\n')) return;
      e.preventDefault();
      const currentLines = linesRef.current;
      pushUndoSnapshot(currentLines);
      const currentLine = currentLines[idx];
      const selStart = e.currentTarget.selectionStart ?? currentLine.content.length;
      const selEnd = e.currentTarget.selectionEnd ?? selStart;
      const splitMerged = (
        currentLine.content.slice(0, selStart) +
        pasted.replace(/\r\n/g, '\n') +
        currentLine.content.slice(selEnd)
      )
        .split('\n')
        .map((txt, offset) => (offset === 0 ? { ...currentLine, content: txt } : { line_id: nextLocalLineId(), content: txt }));

      const nextLines = [...currentLines.slice(0, idx), ...splitMerged, ...currentLines.slice(idx + 1)];
      dirtyVersionRef.current += 1;
      setLines(nextLines);
      setSaveStatus('Unsaved');
      if (activeDoc) scheduleIdleSave(activeDoc.id);
    },
    [activeDoc, pushUndoSnapshot, runBackgroundImageOcr, scheduleIdleSave, trackCursor]
  );

  const handleUndo = useCallback(() => {
    if (undoStackRef.current.length === 0) return;
    const prevSnapshot = undoStackRef.current.pop();
    redoStackRef.current.push(linesRef.current.map((l) => ({ line_id: l.line_id, content: l.content })));
    setUndoCount(undoStackRef.current.length);
    setRedoCount(redoStackRef.current.length);
    dirtyVersionRef.current += 1;
    setLines(prevSnapshot);
    setSaveStatus('Unsaved');
    if (activeDoc) scheduleIdleSave(activeDoc.id);
  }, [activeDoc, scheduleIdleSave]);

  const handleRedo = useCallback(() => {
    if (redoStackRef.current.length === 0) return;
    const nextSnapshot = redoStackRef.current.pop();
    undoStackRef.current.push(linesRef.current.map((l) => ({ line_id: l.line_id, content: l.content })));
    setUndoCount(undoStackRef.current.length);
    setRedoCount(redoStackRef.current.length);
    dirtyVersionRef.current += 1;
    setLines(nextSnapshot);
    setSaveStatus('Unsaved');
    if (activeDoc) scheduleIdleSave(activeDoc.id);
  }, [activeDoc, scheduleIdleSave]);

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
    if (replaceAll) pushUndoSnapshot(linesRef.current);
    await syncLinesToBackend(activeDoc.id, linesRef.current, false);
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
      setLines(res.lines);
      setSaveStatus('Saved');
    }
  };

  const handleDownloadTxt = () => {
    if (!activeDoc) return;
    const text = linesRef.current.map((l) => l.content).join('\n');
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
            onClick={() => setOcrModalOpen(true)}
            title="OCR & Screen Snap"
            className="px-2.5 py-1.5 rounded-lg border border-[#E5E2DC] bg-white hover:bg-[#F3F1EC] text-xs font-medium flex items-center gap-1.5"
          >
            <ScanText className="w-3.5 h-3.5 text-[#C85A32]" />
            <span className="hidden md:inline">OCR / Snap</span>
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

        <main
          className={`flex-1 overflow-y-auto bg-[#FAF9F6] px-3 sm:px-6 py-4 flex flex-col cursor-text transition-colors ${
            isDraggingImage ? 'bg-[#FFF7F4]' : ''
          }`}
          onDragOver={(e) => {
            if (Array.from(e.dataTransfer?.types || []).includes('Files')) {
              e.preventDefault();
              setIsDraggingImage(true);
            }
          }}
          onDragLeave={(e) => {
            if (e.currentTarget === e.target) setIsDraggingImage(false);
          }}
          onDrop={async (e) => {
            setIsDraggingImage(false);
            const imgFile = Array.from(e.dataTransfer?.files || []).find((f) => f.type.startsWith('image/'));
            if (imgFile) {
              e.preventDefault();
              await runBackgroundImageOcr(imgFile, imgFile.name || 'dropped image');
            }
          }}
          onPaste={async (e) => {
            if (e.target.tagName === 'INPUT') return;
            const imageItem = Array.from(e.clipboardData?.items || []).find((it) => it.type.startsWith('image/'));
            if (imageItem) {
              e.preventDefault();
              const blob = imageItem.getAsFile();
              if (blob) await runBackgroundImageOcr(blob, 'pasted image');
            }
          }}
          onClick={(e) => {
            if (e.target === e.currentTarget && linesRef.current.length > 0) {
              const last = linesRef.current[linesRef.current.length - 1];
              focusLine(last.line_id, last.content.length, linesRef.current.length);
            }
          }}
        >
          <div className="w-full max-w-6xl mx-auto flex-1 flex flex-col space-y-3">
            {isDraggingImage && (
              <div className="p-3 rounded-xl border-2 border-dashed border-[#C85A32] bg-white text-center text-xs font-medium text-[#C85A32]">
                Drop image anywhere on the note to extract and insert text
              </div>
            )}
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
              onClick={(e) => {
                e.stopPropagation();
                if (e.target === e.currentTarget && linesRef.current.length > 0) {
                  const last = linesRef.current[linesRef.current.length - 1];
                  focusLine(last.line_id, last.content.length, linesRef.current.length);
                }
              }}
              className="bg-white border border-[#E5E2DC] rounded-2xl shadow-[0_4px_20px_rgba(31,35,40,0.04)] p-5 sm:p-8 flex-1 min-h-[76vh]"
            >
              <div className="space-y-0.5">
                {lines.map((line, idx) => (
                  <LineRow
                    key={line.line_id}
                    line={line}
                    idx={idx}
                    isMatched={matchedLineSet.has(line.line_id)}
                    isOnlyLine={lines.length === 1}
                    registerRef={registerLineRef}
                    onTrackCursor={trackCursor}
                    onChangeLine={handleLineChange}
                    onKeyDownLine={handleLineKeyDown}
                    onPasteLine={handlePasteLine}
                  />
                ))}
              </div>
            </div>
          </div>
        </main>
      </div>

      <footer className="h-8 shrink-0 px-4 bg-[#F3F1EC] border-t border-[#E5E2DC] flex items-center justify-between text-[11px] text-[#656D76]">
        <div className="flex items-center gap-2">
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              saveStatus === 'Saved' || saveStatus === 'Data is saved in the database' ? 'bg-[#2E7D5B]' : 'bg-[#C85A32]'
            }`}
          />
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

      {ocrToast && (
        <div
          role="status"
          className={`fixed bottom-11 right-4 z-50 px-3.5 py-2 rounded-xl border shadow-lg text-xs font-medium ${
            ocrToast.type === 'error'
              ? 'bg-[#FDF3F1] border-[#B93822]/40 text-[#9B2915]'
              : ocrToast.type === 'success'
              ? 'bg-[#EFF8F3] border-[#2E7D5B]/40 text-[#2E7D5B]'
              : 'bg-white border-[#E5E2DC] text-[#1F2328]'
          }`}
        >
          {ocrToast.message}
        </div>
      )}

      <OcrSnapModal
        open={ocrModalOpen}
        onClose={() => setOcrModalOpen(false)}
        activeDocId={activeDoc?.id}
        editorLines={lines}
        onInsertText={insertTextAtCursor}
      />

      <AddUserModal
        open={addUserOpen}
        onClose={() => setAddUserOpen(false)}
        currentUser={user}
        onUserSwitched={async (newUser) => {
          setUser(newUser);
          const docs = await fetchDocuments();
          if (docs.length > 0) {
            await openDocument(docs[0].id);
          }
        }}
      />
    </div>
  );
}
