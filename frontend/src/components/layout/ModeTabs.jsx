const MODES = [
  ["scan", "Scan a receipt"],
  ["store", "Look up a store"],
];

export function ModeTabs({ mode, onChange }) {
  return (
    <div
      className="grid grid-cols-2 gap-1 rounded-xl bg-slate-200 p-1 text-sm font-medium"
      role="tablist"
      aria-label="How do you want to start?"
    >
      {MODES.map(([key, label]) => (
        <button
          key={key}
          role="tab"
          aria-selected={mode === key}
          onClick={() => onChange(key)}
          className={`rounded-lg px-3 py-2 text-center ${
            mode === key ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
          }`}
        >
          {label}
        </button>
      ))}
    </div>
  );
}
