export function Spinner({ label }) {
  return (
    <div className="flex items-center gap-3 text-slate-600" role="status">
      <div className="h-5 w-5 animate-spin rounded-full border-2 border-slate-300 border-t-blue-600" />
      {label}
    </div>
  );
}
