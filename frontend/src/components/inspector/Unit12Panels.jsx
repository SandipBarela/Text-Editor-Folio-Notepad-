import React, { useEffect, useState } from 'react';
import {
  ArrowLeftRight,
  Binary,
  CheckCircle2,
  Hash,
  Play,
  RefreshCw,
  RotateCcw,
  Search,
  ShieldAlert,
  SortAsc,
} from 'lucide-react';
import { apiRequest } from '../../api/client';

export function Unit1Panel({ activeDocId, onDocMutated }) {
  const [pattern, setPattern] = useState('Stack');
  const [replacement, setReplacement] = useState('');
  const [kmpRes, setKmpRes] = useState(null);
  const [sparse, setSparse] = useState(null);
  const [sortAlg, setSortAlg] = useState('merge');
  const [sortBy, setSortBy] = useState('word_count');
  const [sortRes, setSortRes] = useState(null);
  const [vecItems, setVecItems] = useState('alpha,beta,gamma,delta,epsilon,zeta');
  const [vecSnap, setVecSnap] = useState(null);
  const [palInput, setPalInput] = useState('A man a plan a canal Panama');
  const [tpRes, setTpRes] = useState(null);

  const loadSparseAndSort = async () => {
    try {
      const [sp, sr] = await Promise.all([
        apiRequest('/api/dsa/sparse-matrix'),
        apiRequest('/api/dsa/sort-documents', {
          method: 'POST',
          body: JSON.stringify({ algorithm: sortAlg, sort_by: sortBy, reverse: true }),
        }),
      ]);
      setSparse(sp);
      setSortRes(sr);
    } catch {
      // handled silently on init
    }
  };

  useEffect(() => {
    loadSparseAndSort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const runKmp = async (withReplace = false) => {
    if (!activeDocId || !pattern) return;
    const res = await apiRequest('/api/dsa/kmp', {
      method: 'POST',
      body: JSON.stringify({
        doc_id: activeDocId,
        pattern,
        replacement: withReplace ? replacement : null,
        replace_all: true,
      }),
    });
    setKmpRes(res);
    if (withReplace && res.lines && onDocMutated) {
      onDocMutated(res);
    }
  };

  const runSort = async () => {
    const res = await apiRequest('/api/dsa/sort-documents', {
      method: 'POST',
      body: JSON.stringify({ algorithm: sortAlg, sort_by: sortBy, reverse: true }),
    });
    setSortRes(res);
  };

  const runVector = async () => {
    const list = vecItems
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const snap = await apiRequest('/api/dsa/vector-demo', {
      method: 'POST',
      body: JSON.stringify({ items: list }),
    });
    setVecSnap(snap);
  };

  const runTwoPointer = async () => {
    const res = await apiRequest('/api/dsa/two-pointer', {
      method: 'POST',
      body: JSON.stringify({ text: palInput }),
    });
    setTpRes(res);
  };

  return (
    <div className="space-y-4 text-xs">
      {/* KMP Matcher */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <Search className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>KMP String Matching O(N + M)</span>
          </h3>
          <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-[#EFF8F3] text-[#2E7D5B]">LPS Table</span>
        </div>
        <div className="flex gap-1.5">
          <input
            type="text"
            value={pattern}
            onChange={(e) => setPattern(e.target.value)}
            placeholder="Pattern"
            className="flex-1 px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-xs"
          />
          <input
            type="text"
            value={replacement}
            onChange={(e) => setReplacement(e.target.value)}
            placeholder="Replace with..."
            className="flex-1 px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-xs"
          />
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => runKmp(false)}
            className="px-2.5 py-1.5 rounded-lg bg-[#C85A32] text-white font-medium flex items-center gap-1"
          >
            <Play className="w-3 h-3" /> Find KMP
          </button>
          <button
            type="button"
            onClick={() => runKmp(true)}
            className="px-2.5 py-1.5 rounded-lg bg-[#F3F1EC] border border-[#E5E2DC] text-[#1F2328] font-medium"
          >
            Replace All
          </button>
        </div>
        {kmpRes && (
          <div className="p-2.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] space-y-1.5 font-mono text-[11px]">
            <div className="flex justify-between">
              <span>Matches: {kmpRes.match_count}</span>
              <span>Comps: {kmpRes.comparisons}</span>
              <span>{kmpRes.elapsed_ms} ms</span>
            </div>
            <div className="flex flex-wrap gap-1 items-center">
              <span className="text-[#656D76]">LPS:</span>
              {kmpRes.lps.map((v, i) => (
                <span key={i} className="px-1.5 py-0.5 rounded bg-white border border-[#E5E2DC]">
                  {kmpRes.pattern[i]}:{v}
                </span>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Sparse Matrix Simple vs Fast Transpose */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <Binary className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Sparse Matrix Simple vs Fast Transpose</span>
          </h3>
          <button type="button" onClick={loadSparseAndSort} className="text-[#656D76] hover:text-[#1F2328]">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
        {sparse && (
          <div className="space-y-2">
            <div className="grid grid-cols-3 gap-2 font-mono text-[11px]">
              <div className="p-2 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC]">
                <div className="text-[#656D76]">Shape</div>
                <div className="font-semibold">{sparse.rows} x {sparse.cols}</div>
              </div>
              <div className="p-2 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC]">
                <div className="text-[#656D76]">Simple Ops</div>
                <div className="font-semibold text-[#B93822]">{sparse.simple_transpose.operations}</div>
              </div>
              <div className="p-2 rounded-lg bg-[#EFF8F3] border border-[#2E7D5B]/30">
                <div className="text-[#2E7D5B]">Fast Ops</div>
                <div className="font-semibold text-[#2E7D5B]">{sparse.fast_transpose.operations}</div>
              </div>
            </div>
            <div className="max-h-28 overflow-y-auto font-mono text-[10px] bg-[#FAF9F6] p-2 rounded-lg border border-[#E5E2DC]">
              {sparse.triplets.slice(0, 14).map((t, i) => (
                <span key={i} className="inline-block mr-2 mb-1 px-1.5 py-0.5 rounded bg-white border border-[#E5E2DC]">
                  ({t.row},{t.col}:{t.val})
                </span>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Merge Sort vs Quick Sort */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <SortAsc className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Custom Sorting Engine</span>
          </h3>
          <div className="flex gap-1">
            <select
              value={sortAlg}
              onChange={(e) => setSortAlg(e.target.value)}
              className="px-1.5 py-1 rounded border border-[#E5E2DC] bg-[#FAF9F6] text-[11px]"
            >
              <option value="merge">Merge Sort</option>
              <option value="quick">Quick Sort</option>
            </select>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="px-1.5 py-1 rounded border border-[#E5E2DC] bg-[#FAF9F6] text-[11px]"
            >
              <option value="word_count">Word Count</option>
              <option value="access_count">Accesses</option>
              <option value="title">Title</option>
            </select>
            <button type="button" onClick={runSort} className="px-2 py-1 rounded bg-[#C85A32] text-white font-medium">
              Sort
            </button>
          </div>
        </div>
        {sortRes && (
          <div className="space-y-1.5">
            <div className="flex flex-wrap gap-2 font-mono text-[10px] text-[#2E7D5B]">
              <span>{sortRes.metrics.algorithm}</span>
              <span>Depth: {sortRes.metrics.max_recursion_depth}</span>
              <span>Comps: {sortRes.metrics.comparisons}</span>
              <span>{sortRes.metrics.elapsed_ms} ms</span>
            </div>
            <div className="space-y-1">
              {sortRes.sorted_documents.map((d) => (
                <div key={d.id} className="flex justify-between px-2 py-1 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
                  <span className="truncate font-medium">{d.title}</span>
                  <span className="font-mono text-[#656D76]">{d.word_count}w / {d.access_count}v</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* CustomVector & Two-Pointer */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2">
        <h3 className="font-semibold text-[#1F2328]">CustomVector Memory &amp; Two-Pointer</h3>
        <div className="flex gap-1.5">
          <input
            type="text"
            value={vecItems}
            onChange={(e) => setVecItems(e.target.value)}
            className="flex-1 px-2 py-1 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-[11px]"
          />
          <button type="button" onClick={runVector} className="px-2.5 py-1 rounded-lg bg-[#F3F1EC] border border-[#E5E2DC] font-medium">
            Alloc Vector
          </button>
        </div>
        {vecSnap && (
          <div className="space-y-1">
            <div className="font-mono text-[10px] text-[#656D76]">
              size={vecSnap.size}, cap={vecSnap.capacity}, resizes={vecSnap.resize_events.length}
            </div>
            <div className="grid grid-cols-4 gap-1 font-mono text-[10px]">
              {vecSnap.slots.slice(0, 8).map((s) => (
                <div key={s.index} className={`p-1 rounded border ${s.occupied ? 'bg-[#FAF9F6] border-[#C85A32]/40' : 'bg-white border-[#E5E2DC] text-[#656D76]'}`}>
                  <div className="text-[9px] text-[#656D76]">{s.address}</div>
                  <div className="truncate">{s.occupied ? String(s.value) : 'empty'}</div>
                </div>
              ))}
            </div>
          </div>
        )}
        <div className="flex gap-1.5 pt-1">
          <input
            type="text"
            value={palInput}
            onChange={(e) => setPalInput(e.target.value)}
            className="flex-1 px-2 py-1 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] text-[11px]"
          />
          <button type="button" onClick={runTwoPointer} className="px-2.5 py-1 rounded-lg bg-[#F3F1EC] border border-[#E5E2DC] font-medium">
            2-Pointer
          </button>
        </div>
        {tpRes && (
          <div className="font-mono text-[10px] text-[#2E7D5B]">
            Palindrome: {String(tpRes.palindrome.is_palindrome)} ({tpRes.palindrome.steps.length} pointer steps) | Jump Cycle: {String(tpRes.jump_cycle.has_cycle)}
          </div>
        )}
      </section>
    </div>
  );
}

export function Unit2Panel({ activeDocId, dllSnapshot, tabRing }) {
  const [diag, setDiag] = useState(null);
  const [clipboard, setClipboard] = useState(null);
  const [clipInput, setClipInput] = useState('');
  const [hashMode, setHashMode] = useState('chaining');
  const [hashSnap, setHashSnap] = useState(null);

  const loadUnit2 = async (corruptIdx = null, mode = hashMode) => {
    try {
      const qs = corruptIdx !== null ? `?simulate_corrupt_idx=${corruptIdx}` : '';
      const [dllRes, clipRes, hashRes] = await Promise.all([
        activeDocId ? apiRequest(`/api/dsa/dll/${activeDocId}${qs}`) : Promise.resolve(null),
        apiRequest('/api/dsa/clipboard'),
        apiRequest(`/api/dsa/hash-inspector?mode=${mode}`),
      ]);
      if (dllRes) setDiag(dllRes);
      setClipboard(clipRes);
      setHashSnap(hashRes);
    } catch {
      // ignore transient
    }
  };

  useEffect(() => {
    loadUnit2();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeDocId, dllSnapshot]);

  const handlePushClip = async () => {
    if (!clipInput.trim()) return;
    const res = await apiRequest('/api/dsa/clipboard/push', {
      method: 'POST',
      body: JSON.stringify({ text: clipInput, source_doc: 'Inspector' }),
    });
    setClipboard(res);
    setClipInput('');
  };

  const handleReverseClip = async () => {
    const res = await apiRequest('/api/dsa/clipboard/reverse', { method: 'POST' });
    setClipboard(res.snapshot);
  };

  const windowNodes = diag?.pointer_window?.nodes || dllSnapshot?.nodes || [];

  return (
    <div className="space-y-4 text-xs">
      {/* Live DLL Node-and-Pointer Diagram */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <ArrowLeftRight className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Doubly Linked List Buffer (Unit 2)</span>
          </h3>
          <span className="font-mono text-[10px] text-[#656D76]">{windowNodes.length} visible nodes</span>
        </div>

        <div className="space-y-2">
          {windowNodes.map((n, idx) => (
            <div key={n.line_id} className="space-y-1">
              <div
                className={`p-2 rounded-lg border font-mono text-[11px] ${
                  n.is_cursor ? 'bg-[#FFF7F4] border-[#C85A32]' : 'bg-[#FAF9F6] border-[#E5E2DC]'
                }`}
              >
                <div className="flex items-center justify-between text-[10px] text-[#656D76]">
                  <span>
                    {n.line_id} @ {n.addr}
                  </span>
                  <span className={n.is_cursor ? 'text-[#C85A32] font-semibold' : ''}>
                    {n.is_cursor ? `CURSOR col:${n.cursor_col}` : `line #${n.line_order + 1}`}
                  </span>
                </div>
                <div className="text-[#1F2328] truncate my-0.5 font-sans text-xs">{n.content || '<empty line>'}</div>
                <div className="flex justify-between text-[10px] text-[#656D76]">
                  <span>prev: {n.prev_addr}</span>
                  <span>next: {n.next_addr}</span>
                </div>
              </div>
              {idx < windowNodes.length - 1 && (
                <div className="text-center text-[10px] font-mono text-[#656D76]">⇅ prev / next pointers</div>
              )}
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          <button
            type="button"
            onClick={() => loadUnit2(null)}
            className="px-2.5 py-1 rounded-lg bg-[#F3F1EC] border border-[#E5E2DC] font-medium flex items-center gap-1"
          >
            <CheckCircle2 className="w-3 h-3 text-[#2E7D5B]" /> Fast/Slow Health Check
          </button>
          <button
            type="button"
            onClick={() => loadUnit2(0)}
            className="px-2.5 py-1 rounded-lg bg-[#FDF3F1] border border-[#B93822]/30 text-[#9B2915] font-medium flex items-center gap-1"
          >
            <ShieldAlert className="w-3 h-3" /> Simulate Cycle Corruption
          </button>
        </div>

        {diag && (
          <div className="p-2 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-[10px] space-y-0.5">
            <div>Midpoint Line: {diag.midpoint.middle_line_id} ({diag.midpoint.total_lines} total)</div>
            <div className={diag.cycle_check.cycle_detected ? 'text-[#B93822] font-semibold' : 'text-[#2E7D5B]'}>
              Floyd Cycle Check: {diag.cycle_check.cycle_detected ? `CYCLE at ${diag.cycle_check.cycle_entry_line_id}` : 'Acyclic (Clean)'}
            </div>
          </div>
        )}
      </section>

      {/* Clipboard SLL & Circular Tab Ring */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328]">Clipboard History SLL</h3>
          <button
            type="button"
            onClick={handleReverseClip}
            className="px-2 py-1 rounded-md bg-[#F3F1EC] border border-[#E5E2DC] flex items-center gap-1 font-medium"
          >
            <RotateCcw className="w-3 h-3" /> Reverse SLL
          </button>
        </div>
        <div className="flex gap-1.5">
          <input
            type="text"
            value={clipInput}
            onChange={(e) => setClipInput(e.target.value)}
            placeholder="Push snippet to SLL head..."
            className="flex-1 px-2 py-1 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] text-xs"
          />
          <button type="button" onClick={handlePushClip} className="px-2.5 py-1 rounded-lg bg-[#C85A32] text-white font-medium">
            Push
          </button>
        </div>
        <div className="space-y-1 max-h-28 overflow-y-auto">
          {(clipboard?.items || []).map((c) => (
            <div key={c.clip_id} className="flex justify-between items-center px-2 py-1 rounded bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-[10px]">
              <span className="truncate max-w-[190px]">{c.preview}</span>
              <span className="text-[#656D76]">→ {c.next_id || 'NULL'}</span>
            </div>
          ))}
        </div>
        {tabRing && (
          <div className="pt-1 border-t border-[#E5E2DC]">
            <div className="font-semibold mb-1">Circular Tab Ring ({tabRing.size} open)</div>
            <div className="flex flex-wrap gap-1 font-mono text-[10px]">
              {tabRing.tabs.map((t) => (
                <span
                  key={t.doc_id}
                  className={`px-2 py-0.5 rounded-full border ${
                    t.is_active ? 'bg-[#C85A32] text-white border-[#C85A32]' : 'bg-[#FAF9F6] border-[#E5E2DC]'
                  }`}
                >
                  {t.title}
                </span>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* SymbolHashTable Inspector */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <Hash className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>SymbolHashTable Buckets</span>
          </h3>
          <select
            value={hashMode}
            onChange={(e) => {
              setHashMode(e.target.value);
              loadUnit2(null, e.target.value);
            }}
            className="px-1.5 py-1 rounded border border-[#E5E2DC] bg-[#FAF9F6] text-[11px]"
          >
            <option value="chaining">Separate Chaining</option>
            <option value="linear_probing">Linear Probing</option>
            <option value="quadratic_probing">Quadratic Probing</option>
          </select>
        </div>

        {hashSnap && (
          <div className="space-y-2">
            <div className="font-mono text-[10px] text-[#656D76] flex justify-between">
              <span>Auth Emails: {hashSnap.auth_index.size} (LF {hashSnap.auth_index.load_factor})</span>
              <span>Spell Dict: {hashSnap.spell_index_stats.size} words</span>
            </div>
            <div className="grid grid-cols-2 gap-1.5 max-h-40 overflow-y-auto font-mono text-[10px]">
              {hashSnap.probe_comparison_table.buckets.map((b) => (
                <div key={b.bucket} className="p-1.5 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
                  <span className="text-[#C85A32] font-semibold">#{b.bucket}</span>:{' '}
                  {b.items.length > 0 ? b.items.map((it) => it.key).join(' → ') : <span className="text-[#656D76]">empty</span>}
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
