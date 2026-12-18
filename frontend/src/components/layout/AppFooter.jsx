import { deleteMyData, exportMyData } from "../../services/privacyApi.js";

export function AppFooter({ onOpenReport }) {
  const handleExport = () => {
    exportMyData().catch((error) => alert(error.message));
  };

  const handleDeleteAll = async () => {
    if (!window.confirm("Delete all your receipts and reports? This cannot be undone.")) return;
    await deleteMyData();
    localStorage.clear();
    window.location.reload();
  };

  return (
    <footer className="mt-10 border-t border-slate-200 pt-6 text-center text-xs text-slate-500 sm:text-left">
      <p>
        DoReturn provides estimates only, not legal advice. Store policies change and each store makes the final
        decision. Always confirm with the store before returning an item. Not affiliated with any store.
      </p>
      <div className="mt-3 flex flex-wrap justify-center gap-x-5 gap-y-3 sm:justify-start">
        <a className="underline" href="/stores">Store policies</a>
        <a className="underline" href="/holiday-returns-2026">Holiday 2026 returns</a>
        <a className="underline" href="/disclaimer">Disclaimer</a>
        <a className="underline" href="/terms">Terms</a>
        <a className="underline" href="/privacy">Privacy</a>
        <button className="underline" onClick={onOpenReport}>Report a problem</button>
        <button className="underline" onClick={handleExport}>Export my data</button>
        <button className="underline" onClick={handleDeleteAll}>Delete my data</button>
      </div>
    </footer>
  );
}
