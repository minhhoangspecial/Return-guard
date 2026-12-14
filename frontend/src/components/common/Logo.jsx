// DoReturn logo: a receipt and circular return arrow.
export function LogoMark({ className = "h-10 w-10" }) {
  return (
    <svg viewBox="0 0 64 64" className={className} role="img" aria-label="DoReturn logo">
      <defs>
        <linearGradient id="doreturn-grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#3b82f6" />
          <stop offset="1" stopColor="#1d4ed8" />
        </linearGradient>
      </defs>
      <rect x="3" y="3" width="58" height="58" rx="18" fill="url(#doreturn-grad)" />
      <path d="M21 13h22v28l-3.7-2.4-3.6 2.4-3.7-2.4-3.6 2.4-3.7-2.4-3.7 2.4z" fill="#fff" />
      <path d="M27 22h10M27 28h10M27 34h6" fill="none" stroke="#2563eb" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M40 42.5a11 11 0 0 1-17.9 8.6" fill="none" stroke="#a7f3d0" strokeWidth="3.5" strokeLinecap="round" />
      <path d="m20.5 47.5 1.2 5.6 5.2-2.3" fill="none" stroke="#a7f3d0" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Logo() {
  return (
    <div className="flex flex-col items-center gap-1.5 text-center">
      <LogoMark className="h-14 w-14 drop-shadow-sm" />
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">
        Do<span className="text-blue-600">Return</span>
      </h1>
      <p className="text-sm text-slate-500">Know your return window. Never miss it.</p>
    </div>
  );
}
