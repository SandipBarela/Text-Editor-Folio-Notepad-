import React, { useState } from 'react';
import { Cpu, X } from 'lucide-react';
import { Unit1Panel, Unit2Panel } from './inspector/Unit12Panels';
import { Unit3Panel, Unit4Panel } from './inspector/Unit34Panels';
import { Unit5Panel, Unit6Panel } from './inspector/Unit56Panels';

const TABS = [
  { id: 'u1', label: 'Unit 1 · Arrays/KMP' },
  { id: 'u2', label: 'Unit 2 · Lists/Hash' },
  { id: 'u3', label: 'Unit 3 · Stack/Queue' },
  { id: 'u4', label: 'Unit 4 · Tree/BST' },
  { id: 'u5', label: 'Unit 5 · Heaps' },
  { id: 'u6', label: 'Unit 6 · Graph' },
];

export default function DsaInspectorDrawer({
  open,
  initialTab = 'u2',
  onClose,
  activeDocId,
  documents,
  dllSnapshot,
  tabRing,
  undoRedo,
  delimiters,
  onDocMutated,
  josephusSignal,
}) {
  const [tab, setTab] = useState(initialTab);

  React.useEffect(() => {
    if (initialTab) setTab(initialTab);
  }, [initialTab]);

  if (!open) return null;

  return (
    <aside
      aria-label="Live DSA Under-the-Hood Visualizer"
      className="w-full md:w-[440px] lg:w-[470px] shrink-0 border-l border-[#E5E2DC] bg-[#F3F1EC] flex flex-col h-full overflow-hidden"
    >
      <div className="px-4 py-3 bg-white border-b border-[#E5E2DC] flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-[#C85A32]/10 text-[#C85A32] flex items-center justify-center">
            <Cpu className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-[#1F2328]">DSA Inspector &amp; Lab</h2>
            <p className="text-[11px] text-[#656D76]">Live Units 1–6 structure &amp; complexity state</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close DSA Inspector"
          className="p-1.5 rounded-lg text-[#656D76] hover:text-[#1F2328] hover:bg-[#F3F1EC]"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Unit Tabs */}
      <div className="px-3 py-2 bg-[#FAF9F6] border-b border-[#E5E2DC] flex flex-wrap gap-1">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`px-2.5 py-1 rounded-lg text-[11px] font-medium transition-colors ${
              tab === t.id
                ? 'bg-[#C85A32] text-white shadow-sm'
                : 'bg-white border border-[#E5E2DC] text-[#656D76] hover:text-[#1F2328]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-3.5">
        {tab === 'u1' && <Unit1Panel activeDocId={activeDocId} onDocMutated={onDocMutated} />}
        {tab === 'u2' && <Unit2Panel activeDocId={activeDocId} dllSnapshot={dllSnapshot} tabRing={tabRing} />}
        {tab === 'u3' && <Unit3Panel undoRedo={undoRedo} delimiters={delimiters} onRunJosephusSignal={josephusSignal} />}
        {tab === 'u4' && <Unit4Panel />}
        {tab === 'u5' && <Unit5Panel />}
        {tab === 'u6' && <Unit6Panel documents={documents} />}
      </div>
    </aside>
  );
}
