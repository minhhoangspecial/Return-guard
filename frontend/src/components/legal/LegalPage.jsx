import { Logo } from "../common/Logo.jsx";
import { LEGAL_PAGES } from "./legalContent.jsx";

export function LegalPage({ kind }) {
  const page = LEGAL_PAGES[kind];
  if (!page) return null;

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 font-sans text-slate-700">
      <header className="mb-6 flex flex-col items-center">
        <a href="/" aria-label="Return to ReturnGuard home">
          <Logo />
        </a>
      </header>
      <main className="rounded-2xl bg-white p-5 text-sm shadow-sm ring-1 ring-slate-200 sm:p-6">
        <h2 className="text-xl font-semibold text-slate-900">{page.title}</h2>
        {page.renderBody()}
        <div className="mt-6 border-t border-slate-200 pt-4">
          <a href="/" className="text-blue-600 underline hover:text-blue-800">
            ← Back to ReturnGuard
          </a>
        </div>
      </main>
    </div>
  );
}
