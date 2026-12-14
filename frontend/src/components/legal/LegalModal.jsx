import { useEscapeKey } from "../../hooks/useEscapeKey.js";
import { LEGAL_PAGES } from "./legalContent.jsx";

export function LegalModal({ kind, onClose }) {
  const page = LEGAL_PAGES[kind];
  useEscapeKey(onClose);

  if (!page) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label={page.title}
    >
      <div
        className="mx-auto max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-5 text-sm text-slate-700 shadow-xl sm:p-6"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-900">{page.title}</h2>
          <button
            onClick={onClose}
            className="rounded-lg px-2 py-1 text-slate-500 hover:bg-slate-100"
            aria-label="Close"
          >
            ✕
          </button>
        </div>
        {page.renderBody()}
        <button
          onClick={onClose}
          className="mt-6 rounded-lg bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-700"
        >
          Close
        </button>
      </div>
    </div>
  );
}
