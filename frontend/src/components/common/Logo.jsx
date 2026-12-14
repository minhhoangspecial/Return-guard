// ReturnGuard logo: a shield (protection) with a return arrow (returns).
export function LogoMark({ className = "h-10 w-10" }) {
  return (
    <svg viewBox="0 0 64 64" className={className} role="img" aria-label="ReturnGuard logo">
      <defs>
        <linearGradient id="rg-grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#3b82f6" />
          <stop offset="1" stopColor="#1d4ed8" />
        </linearGradient>
      </defs>
      <path d="M32 3.5 55 11.5v18.2c0 14.6-9.6 25-23 31-13.4-6-23-16.4-23-31V11.5z" fill="url(#rg-grad)" />
      <path d="M41.5 25.2A12.2 12.2 0 1 0 43.8 33" fill="none" stroke="#fff" strokeWidth="4.4" strokeLinecap="round" />
      <path d="M43.6 17.6v9.8h-9.8z" fill="#fff" stroke="#fff" strokeWidth="1.6" strokeLinejoin="round" />
    </svg>
  );
}

export function Logo() {
  return (
    <div className="flex flex-col items-center gap-1.5 text-center">
      <LogoMark className="h-14 w-14 drop-shadow-sm" />
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">
        Return<span className="text-blue-600">Guard</span>
      </h1>
      <p className="text-sm text-slate-500">Never miss a return deadline</p>
    </div>
  );
}
