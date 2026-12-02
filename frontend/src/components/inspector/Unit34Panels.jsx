import React, { useEffect, useState } from 'react';
import {
  Calculator,
  GitBranch,
  Layers,
  ListOrdered,
  RefreshCw,
  Users,
} from 'lucide-react';
import { apiRequest } from '../../api/client';

export function Unit3Panel({ undoRedo, delimiters, onRunJosephusSignal }) {
  const [expr, setExpr] = useState('= (12 + 8) * 3');
  const [formulaRes, setFormulaRes] = useState(null);
  const [formulaErr, setFormulaErr] = useState('');
  const [queues, setQueues] = useState(null);
  const [depqLabel, setDepqLabel] = useState('Export PDF');
  const [depqPrio, setDepqPrio] = useState(2);
  const [josephusK, setJosephusK] = useState(2);
  const [josephusRes, setJosephusRes] = useState(null);

  const loadQueues = async () => {
    try {
      const q = await apiRequest('/api/dsa/queues');
      setQueues(q);
    } catch {
      // ignore
    }
  };

  const evalFormula = async () => {
    setFormulaErr('');
    try {
      const res = await apiRequest('/api/dsa/formula', {
        method: 'POST',
        body: JSON.stringify({ expression: expr }),
      });
      setFormulaRes(res);
    } catch (err) {
      setFormulaErr(err.message);
    }
  };

  const runJosephus = async () => {
    const res = await apiRequest('/api/dsa/josephus', {
      method: 'POST',
      body: JSON.stringify({ step_k: Number(josephusK) || 2 }),
    });
    setJosephusRes(res);
  };

  useEffect(() => {
    loadQueues();
    evalFormula();
    runJosephus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [onRunJosephusSignal]);

  const handleDepq = async (action) => {
    const res = await apiRequest('/api/dsa/depq', {
      method: 'POST',
      body: JSON.stringify({ action, priority: Number(depqPrio), label: depqLabel }),
    });
    setQueues((prev) => (prev ? { ...prev, depq: res.depq } : prev));
  };

  return (
    <div className="space-y-4 text-xs">
      {/* Undo/Redo Stacks & Delimiters */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
          <Layers className="w-3.5 h-3.5 text-[#C85A32]" />
          <span>Dual-Stack Undo / Redo &amp; Delimiters</span>
        </h3>
        <div className="grid grid-cols-2 gap-2">
          <div className="p-2 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC]">
            <div className="font-mono text-[10px] text-[#656D76] mb-1">
              Undo LinkedStack ({undoRedo?.undo_count || 0})
            </div>
            <div className="space-y-1 max-h-24 overflow-y-auto">
              {(undoRedo?.undo_plates || []).slice(0, 5).map((p, i) => (
                <div key={i} className="px-2 py-0.5 rounded bg-white border border-[#E5E2DC] font-mono text-[10px] truncate">
                  {p.action_type}
                </div>
              ))}
              {(!undoRedo?.undo_plates || undoRedo.undo_plates.length === 0) && (
                <div className="text-[10px] text-[#656D76]">Empty stack</div>
              )}
            </div>
          </div>
          <div className="p-2 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC]">
            <div className="font-mono text-[10px] text-[#656D76] mb-1">
              Redo ArrayStack ({undoRedo?.redo_count || 0})
            </div>
            <div className="space-y-1 max-h-24 overflow-y-auto">
              {(undoRedo?.redo_plates || []).slice(0, 5).map((p, i) => (
                <div key={i} className="px-2 py-0.5 rounded bg-white border border-[#E5E2DC] font-mono text-[10px] truncate">
                  {p.action_type}
                </div>
              ))}
              {(!undoRedo?.redo_plates || undoRedo.redo_plates.length === 0) && (
                <div className="text-[10px] text-[#656D76]">Empty stack</div>
              )}
            </div>
          </div>
        </div>
        {delimiters && (
          <div
            className={`p-2 rounded-lg font-mono text-[11px] border ${
              delimiters.valid ? 'bg-[#EFF8F3] border-[#2E7D5B]/30 text-[#2E7D5B]' : 'bg-[#FDF3F1] border-[#B93822]/30 text-[#9B2915]'
            }`}
          >
            {delimiters.valid
              ? 'Syntax Delimiters: All () [] {} and backticks balanced.'
              : `Delimiter Issue (${delimiters.issue_count}): ${delimiters.issues[0]?.error} (line ${delimiters.issues[0]?.line})`}
          </div>
        )}
      </section>

      {/* Formula Evaluator */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
          <Calculator className="w-3.5 h-3.5 text-[#C85A32]" />
          <span>Infix / Postfix / Prefix Evaluator</span>
        </h3>
        <div className="flex gap-1.5">
          <input
            type="text"
            value={expr}
            onChange={(e) => setExpr(e.target.value)}
            className="flex-1 px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-xs"
          />
          <button type="button" onClick={evalFormula} className="px-3 py-1.5 rounded-lg bg-[#C85A32] text-white font-medium">
            Eval
          </button>
        </div>
        {formulaErr && <div className="text-[#B93822] font-mono text-[11px]">{formulaErr}</div>}
        {formulaRes && (
          <div className="p-2.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-[11px] space-y-1">
            <div className="text-sm font-semibold text-[#2E7D5B]">Result: {formulaRes.result}</div>
            <div>Postfix: {formulaRes.postfix.join(' ')}</div>
            <div>Prefix: {formulaRes.prefix.join(' ')}</div>
          </div>
        )}
      </section>

      {/* Queues & DEPQ */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <ListOrdered className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Auto-Save Queue &amp; DEPQ</span>
          </h3>
          <button type="button" onClick={loadQueues} className="text-[#656D76] hover:text-[#1F2328]">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
        {queues && (
          <div className="space-y-2 font-mono text-[10px]">
            <div className="flex justify-between p-2 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
              <span>LinkedQueue Pending: {queues.linked_autosave_queue.pending}</span>
              <span>Processed: {queues.linked_autosave_queue.processed_total}</span>
            </div>
            <div className="flex gap-1">
              <input
                type="number"
                value={depqPrio}
                onChange={(e) => setDepqPrio(e.target.value)}
                className="w-14 px-1.5 py-1 rounded border border-[#E5E2DC] bg-[#FAF9F6]"
              />
              <input
                type="text"
                value={depqLabel}
                onChange={(e) => setDepqLabel(e.target.value)}
                className="flex-1 px-2 py-1 rounded border border-[#E5E2DC] bg-[#FAF9F6]"
              />
              <button type="button" onClick={() => handleDepq('insert')} className="px-2 py-1 rounded bg-[#F3F1EC] border border-[#E5E2DC]">
                Push
              </button>
              <button type="button" onClick={() => handleDepq('pop_min')} className="px-2 py-1 rounded bg-[#EFF8F3] text-[#2E7D5B] border border-[#2E7D5B]/30">
                Pop Min
              </button>
              <button type="button" onClick={() => handleDepq('pop_max')} className="px-2 py-1 rounded bg-[#FDF3F1] text-[#C85A32] border border-[#C85A32]/30">
                Pop Max
              </button>
            </div>
            <div className="flex flex-wrap gap-1">
              {queues.depq.items.map((it, idx) => (
                <span key={idx} className="px-2 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
                  [{it.priority}] {it.label}
                </span>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Josephus Review Rotator */}
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <Users className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Josephus Peer-Review Rotator</span>
          </h3>
          <div className="flex items-center gap-1.5">
            <span className="text-[11px] text-[#656D76]">k =</span>
            <input
              type="number"
              min={1}
              max={10}
              value={josephusK}
              onChange={(e) => setJosephusK(e.target.value)}
              className="w-12 px-1.5 py-0.5 rounded border border-[#E5E2DC] bg-[#FAF9F6] font-mono"
            />
            <button type="button" onClick={runJosephus} className="px-2 py-0.5 rounded bg-[#C85A32] text-white font-medium">
              Rotate
            </button>
          </div>
        </div>
        {josephusRes && (
          <div className="space-y-1.5 font-mono text-[10px]">
            <div className="p-2 rounded bg-[#EFF8F3] border border-[#2E7D5B]/30 text-[#2E7D5B] font-semibold">
              Final Reviewer: {josephusRes.winner?.name} ({josephusRes.winner?.email})
            </div>
            <div className="space-y-1 max-h-24 overflow-y-auto">
              {josephusRes.steps.map((s) => (
                <div key={s.round} className="px-2 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
                  Round {s.round}: skipped/eliminated {s.eliminated} ({s.remaining} left)
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

export function Unit4Panel() {
  const [bst, setBst] = useState(null);
  const [searchKey, setSearchKey] = useState('');
  const [deleteKey, setDeleteKey] = useState('');
  const [travMode, setTravMode] = useState('recursive');

  const loadBst = async (sKey = '', dKey = '') => {
    const params = new URLSearchParams();
    if (sKey !== '') params.set('search_key', sKey);
    if (dKey !== '') params.set('delete_key', dKey);
    const res = await apiRequest(`/api/dsa/bst?${params.toString()}`);
    setBst(res);
  };

  useEffect(() => {
    loadBst();
  }, []);

  const nodes = bst?.svg?.nodes || [];
  const edges = bst?.svg?.edges || [];
  const nodeMap = {};
  nodes.forEach((n) => {
    nodeMap[n.id] = n;
  });

  return (
    <div className="space-y-4 text-xs">
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <GitBranch className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Document BST (Indexed by Word Count)</span>
          </h3>
          <button type="button" onClick={() => loadBst()} className="text-[#656D76] hover:text-[#1F2328]">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="flex gap-1.5">
          <input
            type="number"
            value={searchKey}
            onChange={(e) => setSearchKey(e.target.value)}
            placeholder="Search words..."
            className="flex-1 px-2 py-1 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono"
          />
          <button type="button" onClick={() => loadBst(searchKey, '')} className="px-2.5 py-1 rounded-lg bg-[#C85A32] text-white font-medium">
            Search
          </button>
          <input
            type="number"
            value={deleteKey}
            onChange={(e) => setDeleteKey(e.target.value)}
            placeholder="Delete key..."
            className="w-24 px-2 py-1 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC] font-mono"
          />
          <button type="button" onClick={() => loadBst('', deleteKey)} className="px-2 py-1 rounded-lg bg-[#F3F1EC] border border-[#E5E2DC] font-medium">
            Del
          </button>
        </div>

        {bst?.search_result && (
          <div className="p-2 rounded bg-[#FAF9F6] border border-[#E5E2DC] font-mono text-[10px]">
            Path: {bst.search_result.path.map((p) => `${p.key} (${p.title})`).join(' → ')} | Found:{' '}
            <span className={bst.search_result.found ? 'text-[#2E7D5B] font-semibold' : 'text-[#B93822]'}>
              {String(bst.search_result.found)}
            </span>
          </div>
        )}

        <div className="rounded-xl bg-[#FAF9F6] border border-[#E5E2DC] overflow-hidden">
          <svg viewBox="0 0 520 270" className="w-full h-56">
            {edges.map((e, i) => {
              const from = nodeMap[e.from];
              const to = nodeMap[e.to];
              if (!from || !to) return null;
              return <line key={i} x1={from.x} y1={from.y} x2={to.x} y2={to.y} stroke="#D5D0C5" strokeWidth="1.8" />;
            })}
            {nodes.map((n) => (
              <g key={n.id}>
                <circle cx={n.x} cy={n.y} r="17" fill="#FFFFFF" stroke="#C85A32" strokeWidth="1.8" />
                <text x={n.x} y={n.y + 4} textAnchor="middle" fontSize="11" fontFamily="JetBrains Mono" fill="#1F2328">
                  {n.key}
                </text>
                <text x={n.x} y={n.y + 29} textAnchor="middle" fontSize="9" fill="#656D76">
                  {n.title.slice(0, 14)}
                </text>
              </g>
            ))}
          </svg>
        </div>

        {bst?.traversals && (
          <div className="space-y-2">
            <div className="flex gap-1.5">
              <button
                type="button"
                onClick={() => setTravMode('recursive')}
                className={`px-2.5 py-1 rounded-md font-medium ${travMode === 'recursive' ? 'bg-[#C85A32] text-white' : 'bg-[#F3F1EC]'}`}
              >
                Recursive
              </button>
              <button
                type="button"
                onClick={() => setTravMode('iterative')}
                className={`px-2.5 py-1 rounded-md font-medium ${travMode === 'iterative' ? 'bg-[#C85A32] text-white' : 'bg-[#F3F1EC]'}`}
              >
                Iterative (Stack/Queue)
              </button>
            </div>
            <div className="space-y-1.5 font-mono text-[10px]">
              {Object.entries(bst.traversals[travMode]).map(([orderName, list]) => (
                <div key={orderName} className="p-2 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
                  <span className="uppercase font-semibold text-[#C85A32]">{orderName}: </span>
                  <span>{list.map((item) => item.key).join(' → ')}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
