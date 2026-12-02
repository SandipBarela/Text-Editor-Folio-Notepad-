import React, { useEffect, useState } from 'react';
import { Flame, Network, RefreshCw, TrendingUp } from 'lucide-react';
import { apiRequest } from '../../api/client';

export function Unit5Panel() {
  const [heaps, setHeaps] = useState(null);
  const [decVal, setDecVal] = useState(2);

  const loadHeaps = async (dec = null) => {
    const qs = dec !== null ? `?decrease_target_to=${dec}` : '';
    const res = await apiRequest(`/api/dsa/heaps${qs}`);
    setHeaps(res);
  };

  useEffect(() => {
    loadHeaps();
  }, []);

  if (!heaps) {
    return <div className="text-xs text-[#656D76]">Loading Unit 5 heaps...</div>;
  }

  return (
    <div className="space-y-4 text-xs">
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <Flame className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Max-Heap: Top Accessed Documents</span>
          </h3>
          <button type="button" onClick={() => loadHeaps()} className="text-[#656D76] hover:text-[#1F2328]">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
        <div className="space-y-1">
          {heaps.max_heap_top.map((entry, idx) => (
            <div key={idx} className="flex justify-between px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E2DC]">
              <span className="font-medium">{idx + 1}. {entry.item.title}</span>
              <span className="font-mono text-[#2E7D5B]">{entry.score} opens</span>
            </div>
          ))}
        </div>
      </section>

      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2">
        <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
          <TrendingUp className="w-3.5 h-3.5 text-[#2E7D5B]" />
          <span>Min-Heap Heapsort O(N log N)</span>
        </h3>
        <div className="flex flex-wrap gap-1.5 font-mono text-[10px]">
          {heaps.min_heapsort.map((h, i) => (
            <span key={i} className="px-2 py-1 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
              {h.title} ({h.word_count}w)
            </span>
          ))}
        </div>
      </section>

      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <h3 className="font-semibold text-[#1F2328]">Leftist, Binomial &amp; Fibonacci Heaps</h3>
        <div>
          <div className="font-mono text-[10px] text-[#656D76] mb-1">Leftist Heap Melded (NPL values):</div>
          <div className="flex flex-wrap gap-1 font-mono text-[10px]">
            {heaps.leftist_melded.map((n, i) => (
              <span key={i} className="px-1.5 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
                {n.label} (k={n.key}, npl={n.npl})
              </span>
            ))}
          </div>
        </div>
        <div>
          <div className="font-mono text-[10px] text-[#656D76] mb-1">Binomial Heap Roots (B_k):</div>
          <div className="flex flex-wrap gap-1 font-mono text-[10px]">
            {heaps.binomial_roots.map((r, i) => (
              <span key={i} className="px-2 py-0.5 rounded bg-[#EFF8F3] text-[#2E7D5B] border border-[#2E7D5B]/30">
                B{r.order}: {r.label} ({r.min_key})
              </span>
            ))}
          </div>
        </div>
        <div className="pt-1 border-t border-[#E5E2DC] space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] text-[#656D76]">
              Fibonacci Heap Min: {heaps.fibonacci.min?.label} ({heaps.fibonacci.min?.key})
            </span>
            <div className="flex items-center gap-1">
              <input
                type="number"
                value={decVal}
                onChange={(e) => setDecVal(e.target.value)}
                className="w-12 px-1 py-0.5 rounded border border-[#E5E2DC] bg-[#FAF9F6] font-mono text-[10px]"
              />
              <button
                type="button"
                onClick={() => loadHeaps(decVal)}
                className="px-2 py-0.5 rounded bg-[#C85A32] text-white text-[10px] font-medium"
              >
                Decrease Key
              </button>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

export function Unit6Panel({ documents }) {
  const [graphData, setGraphData] = useState(null);
  const [startId, setStartId] = useState(documents[0]?.id || '');
  const [targetId, setTargetId] = useState(documents[documents.length - 1]?.id || '');
  const [highlightMode, setHighlightMode] = useState('dijkstra'); // 'dijkstra' | 'bfs' | 'prims' | 'kruskals'
  const [showMatrix, setShowMatrix] = useState(false);

  const loadGraph = async (sId = startId, tId = targetId) => {
    const params = new URLSearchParams();
    if (sId) params.set('start_id', sId);
    if (tId) params.set('target_id', tId);
    const res = await apiRequest(`/api/dsa/graph?${params.toString()}`);
    setGraphData(res);
  };

  useEffect(() => {
    loadGraph();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [documents.length]);

  if (!graphData) {
    return <div className="text-xs text-[#656D76]">Loading Knowledge Graph...</div>;
  }

  const nodes = graphData.graph.nodes || [];
  const edges = graphData.graph.edges || [];
  const nodeMap = {};
  nodes.forEach((n) => {
    nodeMap[n.id] = n;
  });

  const activePath = highlightMode === 'bfs' ? graphData.bfs.path : graphData.dijkstra.path;
  const activeMstEdges = highlightMode === 'prims' ? graphData.prims_mst.edges : highlightMode === 'kruskals' ? graphData.kruskals_mst.edges : [];

  const isHighlightedEdge = (src, dst) => {
    if (highlightMode === 'prims' || highlightMode === 'kruskals') {
      return activeMstEdges.some((e) => (e.source === src && e.target === dst) || (e.source === dst && e.target === src));
    }
    for (let i = 0; i < activePath.length - 1; i += 1) {
      if (activePath[i] === src && activePath[i + 1] === dst) return true;
    }
    return false;
  };

  return (
    <div className="space-y-4 text-xs">
      <section className="p-3.5 rounded-xl bg-white border border-[#E5E2DC] space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-[#1F2328] flex items-center gap-1.5">
            <Network className="w-3.5 h-3.5 text-[#C85A32]" />
            <span>Document Knowledge Graph (Unit 6)</span>
          </h3>
          <button
            type="button"
            onClick={() => setShowMatrix((v) => !v)}
            className="px-2 py-0.5 rounded bg-[#F3F1EC] border border-[#E5E2DC] text-[10px] font-medium"
          >
            {showMatrix ? 'SVG Graph' : 'Adj Matrix'}
          </button>
        </div>

        <div className="grid grid-cols-2 gap-1.5">
          <select
            value={startId}
            onChange={(e) => {
              setStartId(e.target.value);
              loadGraph(e.target.value, targetId);
            }}
            className="px-2 py-1 rounded bg-[#FAF9F6] border border-[#E5E2DC] text-[11px]"
          >
            {nodes.map((n) => (
              <option key={n.id} value={n.id}>From: {n.title}</option>
            ))}
          </select>
          <select
            value={targetId}
            onChange={(e) => {
              setTargetId(e.target.value);
              loadGraph(startId, e.target.value);
            }}
            className="px-2 py-1 rounded bg-[#FAF9F6] border border-[#E5E2DC] text-[11px]"
          >
            {nodes.map((n) => (
              <option key={n.id} value={n.id}>To: {n.title}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap gap-1">
          {[
            ['dijkstra', 'Dijkstra'],
            ['bfs', 'BFS Hops'],
            ['prims', "Prim's MST"],
            ['kruskals', "Kruskal's MST"],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setHighlightMode(key)}
              className={`px-2 py-1 rounded-md text-[11px] font-medium ${
                highlightMode === key ? 'bg-[#C85A32] text-white' : 'bg-[#F3F1EC] text-[#1F2328]'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {!showMatrix ? (
          <div className="rounded-xl bg-[#FAF9F6] border border-[#E5E2DC] overflow-hidden">
            <svg viewBox="0 0 460 340" className="w-full h-64">
              <defs>
                <marker id="arrow" viewBox="0 0 10 10" refX="22" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#A09B90" />
                </marker>
                <marker id="arrow-active" viewBox="0 0 10 10" refX="22" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#C85A32" />
                </marker>
              </defs>
              {edges.map((e, i) => {
                const u = nodeMap[e.source];
                const v = nodeMap[e.target];
                if (!u || !v) return null;
                const active = isHighlightedEdge(e.source, e.target);
                return (
                  <g key={i}>
                    <line
                      x1={u.x}
                      y1={u.y}
                      x2={v.x}
                      y2={v.y}
                      stroke={active ? '#C85A32' : '#D5D0C5'}
                      strokeWidth={active ? 2.4 : 1.3}
                      markerEnd={active ? 'url(#arrow-active)' : 'url(#arrow)'}
                    />
                    <text x={(u.x + v.x) / 2} y={(u.y + v.y) / 2 - 4} fontSize="9" fontFamily="JetBrains Mono" fill="#656D76">
                      {e.weight}
                    </text>
                  </g>
                );
              })}
              {nodes.map((n) => {
                const inPath = activePath.includes(n.id);
                return (
                  <g key={n.id}>
                    <circle
                      cx={n.x}
                      cy={n.y}
                      r="16"
                      fill={inPath ? '#FFF7F4' : '#FFFFFF'}
                      stroke={inPath ? '#C85A32' : '#2E7D5B'}
                      strokeWidth={inPath ? 2.4 : 1.6}
                    />
                    <text x={n.x} y={n.y + 3} textAnchor="middle" fontSize="9" fontFamily="JetBrains Mono" fill="#1F2328">
                      {n.title.slice(0, 4)}
                    </text>
                    <text x={n.x} y={n.y + 27} textAnchor="middle" fontSize="8.5" fill="#656D76">
                      {n.title.slice(0, 15)}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        ) : (
          <div className="overflow-x-auto bg-[#FAF9F6] p-2 rounded-lg border border-[#E5E2DC] font-mono text-[10px]">
            <table className="w-full text-center">
              <thead>
                <tr>
                  <th className="p-1"></th>
                  {nodes.map((n) => (
                    <th key={n.id} className="p-1 text-[#656D76]">{n.title.slice(0, 4)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {graphData.graph.adjacency_matrix.map((row, rIdx) => (
                  <tr key={rIdx}>
                    <td className="p-1 text-left font-semibold">{nodes[rIdx]?.title.slice(0, 5)}</td>
                    {row.map((val, cIdx) => (
                      <td key={cIdx} className={`p-1 ${val > 0 ? 'text-[#C85A32] font-semibold' : 'text-[#A09B90]'}`}>
                        {val || '0'}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="space-y-1.5 font-mono text-[10px]">
          <div className={`p-2 rounded border ${graphData.dfs_cycles.has_cycle ? 'bg-[#FDF3F1] border-[#B93822]/30 text-[#9B2915]' : 'bg-[#EFF8F3] border-[#2E7D5B]/30 text-[#2E7D5B]'}`}>
            DFS Components: {graphData.dfs_cycles.components} | Cycle Alert:{' '}
            {graphData.dfs_cycles.has_cycle
              ? graphData.dfs_cycles.cycles[0].map((id) => nodeMap[id]?.title || id).join(' → ')
              : 'No circular references'}
          </div>
          <div className="p-2 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
            Dijkstra Path ({graphData.dijkstra.cost ?? '∞'}):{' '}
            {graphData.dijkstra.path.length
              ? graphData.dijkstra.path.map((id) => nodeMap[id]?.title || id).join(' → ')
              : 'No directed path'}
          </div>
          <div className="p-2 rounded bg-[#FAF9F6] border border-[#E5E2DC]">
            Prim MST Weight: {graphData.prims_mst.total_weight} | Kruskal MST Weight: {graphData.kruskals_mst.total_weight}
          </div>
        </div>
      </section>
    </div>
  );
}
