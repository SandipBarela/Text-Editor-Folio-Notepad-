import React, { useState } from 'react';
import { Check, Copy, Eye, EyeOff, KeyRound, Loader2, Sparkles, Wand2, X } from 'lucide-react';
import { apiRequest } from '../api/client';

export const AI_TASKS = [
  { id: 'grammar', label: 'Fix Grammar', desc: 'Correct spelling & grammar' },
  { id: 'summarize', label: 'Summarize', desc: 'Summarize lengthy text' },
  { id: 'rewrite', label: 'Rewrite', desc: 'Professional or casual tone' },
  { id: 'generate', label: 'Generate', desc: 'Write from a prompt' },
  { id: 'explain', label: 'Explain', desc: 'Simplify complex sentences' },
  { id: 'improve', label: 'Improve', desc: 'Polish readability & flow' },
];

const KEY_STORAGE = 'folio_gemini_api_key';

export function useAiAssistant({ getNoteText, onInsertText, onReplaceNote }) {
  const [panelOpen, setPanelOpen] = useState(false);
  const [activeTask, setActiveTask] = useState('grammar');
  const [tone, setTone] = useState('professional');
  const [promptInput, setPromptInput] = useState('');
  const [apiKey, setApiKey] = useState(() => localStorage.getItem(KEY_STORAGE) || '');
  const [showKeyBox, setShowKeyBox] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState('');
  const [error, setError] = useState('');

  const saveApiKey = (val) => {
    setApiKey(val);
    if (val.trim()) localStorage.setItem(KEY_STORAGE, val.trim());
    else localStorage.removeItem(KEY_STORAGE);
  };

  const runTask = async (taskId, customText = null) => {
    const input = (customText ?? (taskId === 'generate' ? promptInput : getNoteText())).trim();
    setActiveTask(taskId);
    setPanelOpen(true);
    setError('');
    if (!input) {
      return setError(taskId === 'generate' ? 'Enter a prompt below and click Generate.' : 'Write some text in the note first.');
    }
    setLoading(true);
    try {
      const res = await apiRequest('/api/ai/assist', {
        method: 'POST',
        body: JSON.stringify({ task: taskId, text: input, tone, api_key: apiKey.trim() || null }),
      });
      setResult(res.result || '');
    } catch (err) {
      const msg = err.message || 'AI request failed.';
      setError(msg);
      if (/api.?key|unauth|invalid|401|403/i.test(msg)) setShowKeyBox(true);
    } finally {
      setLoading(false);
    }
  };

  const triggerTask = (taskId) => {
    setActiveTask(taskId);
    setPanelOpen(true);
    setError('');
    if (taskId === 'generate') return;
    runTask(taskId);
  };

  return {
    panelOpen, setPanelOpen, activeTask, tone, setTone, promptInput, setPromptInput,
    apiKey, saveApiKey, showKeyBox, setShowKeyBox, loading, result, error,
    runTask, triggerTask, onInsertText, onReplaceNote,
  };
}

export function AiToolbarStrip({ ai }) {
  return (
    <div className="shrink-0 bg-[#F8F6F1] border-b border-[#E5E2DC] px-3 sm:px-4 py-1.5 flex items-center justify-between gap-2 overflow-x-auto">
      <div className="flex items-center gap-1.5 shrink-0">
        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#C85A32] mr-1">
          <Sparkles className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">AI Tools:</span>
        </span>
        {AI_TASKS.map((t) => (
          <button
            key={t.id}
            type="button"
            disabled={ai.loading}
            title={t.desc}
            onClick={() => ai.triggerTask(t.id)}
            className={`px-2.5 py-1 rounded-full border text-xs font-medium transition-colors whitespace-nowrap disabled:opacity-60 ${
              ai.panelOpen && ai.activeTask === t.id
                ? 'bg-[#C85A32] border-[#C85A32] text-white'
                : 'bg-white border-[#E5E2DC] text-[#1F2328] hover:bg-[#F3F1EC]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div className="flex items-center gap-1.5 shrink-0">
        <select
          aria-label="Rewrite tone"
          value={ai.tone}
          onChange={(e) => ai.setTone(e.target.value)}
          className="px-2 py-1 rounded-lg border border-[#E5E2DC] bg-white text-[11px] text-[#57606A]"
        >
          <option value="professional">Professional</option>
          <option value="casual">Casual</option>
        </select>
        <button
          type="button"
          onClick={() => {
            ai.setPanelOpen(true);
            ai.setShowKeyBox((v) => !v);
          }}
          title="Configure API Key"
          className={`px-2 py-1 rounded-lg border text-[11px] inline-flex items-center gap-1 ${
            ai.apiKey ? 'bg-[#EAF4EF] border-[#BFE3D1] text-[#2E7D5B]' : 'bg-white border-[#E5E2DC] text-[#57606A]'
          }`}
        >
          <KeyRound className="w-3 h-3" />
          <span>{ai.apiKey ? 'Key Set' : 'API Key'}</span>
        </button>
      </div>
    </div>
  );
}

export function AiSidePanel({ ai }) {
  const [copied, setCopied] = useState(false);
  const [showKey, setShowKey] = useState(false);
  if (!ai.panelOpen) return null;
  const meta = AI_TASKS.find((t) => t.id === ai.activeTask);

  const handleCopy = async () => {
    if (!ai.result) return;
    await navigator.clipboard?.writeText(ai.result).catch(() => {});
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <aside className="w-80 shrink-0 bg-white border-l border-[#E5E2DC] flex flex-col p-3.5 space-y-3 overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xs font-semibold text-[#1F2328] flex items-center gap-1.5">
            <Wand2 className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>{meta?.label || 'AI Assistant'}</span>
          </h2>
          <p className="text-[11px] text-[#656D76]">{meta?.desc}</p>
        </div>
        <button type="button" onClick={() => ai.setPanelOpen(false)} aria-label="Close AI panel" className="p-1 text-[#656D76] hover:text-[#1F2328]">
          <X className="w-4 h-4" />
        </button>
      </div>

      {ai.showKeyBox && (
        <div className="p-2.5 rounded-xl bg-[#FAF9F6] border border-[#E5E2DC] space-y-1.5">
          <div className="flex items-center justify-between">
            <label className="text-[11px] font-medium text-[#57606A]">API Key (Gemini / Groq / OpenAI)</label>
            {ai.apiKey && (
              <button type="button" onClick={() => ai.saveApiKey('')} className="text-[11px] text-[#B93822] hover:underline">
                Clear
              </button>
            )}
          </div>
          <div className="relative">
            <input
              type={showKey ? 'text' : 'password'}
              name="llm_api_key"
              autoComplete="off"
              data-lpignore="true"
              spellCheck={false}
              value={ai.apiKey}
              onChange={(e) => ai.saveApiKey(e.target.value)}
              placeholder="Paste AIza... / gsk_... / sk-..."
              className="w-full pl-2.5 pr-8 py-1.5 rounded-lg bg-white border border-[#D8D3C8] text-xs font-mono"
            />
            <button
              type="button"
              onClick={() => setShowKey((v) => !v)}
              aria-label={showKey ? 'Hide API key' : 'Show API key'}
              className="absolute right-2 top-1.5 text-[#656D76] hover:text-[#1F2328]"
            >
              {showKey ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>
      )}

      {ai.activeTask === 'generate' && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ai.runTask('generate');
          }}
          className="space-y-2"
        >
          <textarea
            rows={3}
            value={ai.promptInput}
            onChange={(e) => ai.setPromptInput(e.target.value)}
            placeholder="Describe paragraphs to generate..."
            className="w-full p-2.5 rounded-xl bg-[#FAF9F6] border border-[#E5E2DC] text-xs focus:outline-none focus:border-[#C85A32]"
          />
          <button
            type="submit"
            disabled={ai.loading}
            className="w-full py-1.5 rounded-lg bg-[#C85A32] hover:bg-[#B24D27] text-white text-xs font-medium disabled:opacity-60"
          >
            {ai.loading ? 'Generating...' : 'Generate Text'}
          </button>
        </form>
      )}

      {ai.error && (
        <div className="p-2.5 rounded-xl bg-[#FDF3F1] border border-[#F2C6BF] text-xs text-[#B93822] break-words overflow-hidden">
          {ai.error}
        </div>
      )}

      {ai.loading && ai.activeTask !== 'generate' && (
        <div className="py-6 flex items-center justify-center gap-2 text-xs text-[#656D76]">
          <Loader2 className="w-4 h-4 animate-spin text-[#C85A32]" />
          <span>Processing with AI...</span>
        </div>
      )}

      {ai.result && !ai.loading && (
        <div className="flex-1 flex flex-col space-y-2.5 min-h-0">
          <textarea
            readOnly
            rows={10}
            value={ai.result}
            className="w-full flex-1 p-2.5 rounded-xl bg-[#FAF9F6] border border-[#E5E2DC] text-xs leading-relaxed focus:outline-none"
          />
          <div className="flex flex-wrap gap-1.5">
            <button type="button" onClick={() => ai.onReplaceNote(ai.result)} className="px-2.5 py-1.5 rounded-lg bg-[#2E7D5B] text-white text-xs font-medium">
              Replace Note
            </button>
            <button type="button" onClick={() => ai.onInsertText(ai.result)} className="px-2.5 py-1.5 rounded-lg bg-[#C85A32] text-white text-xs font-medium">
              Insert
            </button>
            <button type="button" onClick={handleCopy} className="px-2.5 py-1.5 rounded-lg border border-[#E5E2DC] text-xs inline-flex items-center gap-1">
              {copied ? <Check className="w-3 h-3 text-[#2E7D5B]" /> : <Copy className="w-3 h-3" />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
          </div>
        </div>
      )}
    </aside>
  );
}
