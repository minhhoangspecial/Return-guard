import { useEffect, useState } from "react";
import { api } from "./api.js";

const KINDS = [
  ["wrong_policy", "The return policy is wrong or outdated"],
  ["wrong_deadline", "The deadline looks wrong"],
  ["wrong_date", "The purchase date was misread"],
  ["wrong_store", "The store was misidentified"],
  ["bug", "Something is broken"],
  ["other", "Something else"],
];

export function ReportModal({ receipt, onClose }) {
  const [kind, setKind] = useState(receipt ? "wrong_policy" : "bug");
  const [message, setMessage] = useState("");
  const [contact, setContact] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [done, setDone] = useState(false);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const submit = async () => {
    if (message.trim().length < 3) return setErr("Please describe the problem in a few words.");
    setBusy(true);
    setErr("");
    try {
      await api("/api/reports", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ receipt_id: receipt?.id ?? null, kind, message, contact: contact || null }),
      });
      setDone(true);
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const field = "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200";
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/50 sm:items-center sm:p-4"
         onClick={onClose} role="dialog" aria-modal="true" aria-label="Report a problem">
      <div className="max-h-[90vh] w-full max-w-md overflow-y-auto rounded-t-2xl bg-white p-6 text-sm shadow-xl sm:rounded-2xl"
           onClick={(e) => e.stopPropagation()}>
        {done ? (
          <>
            <h2 className="text-lg font-semibold text-slate-900">Thanks for the report</h2>
            <p className="mt-2 text-slate-600">We review reports to fix policies and improve accuracy. For anything urgent, contact the store directly.</p>
            <button onClick={onClose} className="mt-5 rounded-lg bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-700">Close</button>
          </>
        ) : (
          <>
            <h2 className="text-lg font-semibold text-slate-900">Report a problem</h2>
            {receipt && <p className="mt-1 text-slate-600">About your {receipt.store} receipt. We attach the extracted details (not your photo).</p>}
            <label className="mt-4 block font-medium text-slate-700">What went wrong?
              <select className={field} value={kind} onChange={(e) => setKind(e.target.value)}>
                {KINDS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
              </select>
            </label>
            <label className="mt-3 block font-medium text-slate-700">Details
              <textarea className={field} rows={4} maxLength={1000} value={message}
                        onChange={(e) => setMessage(e.target.value)}
                        placeholder="e.g. The store's website says 90 days for this item, not 30." />
            </label>
            <label className="mt-3 block font-medium text-slate-700">Email (optional, if you want a reply)
              <input className={field} type="email" maxLength={200} value={contact} onChange={(e) => setContact(e.target.value)} />
            </label>
            <p className="mt-3 text-xs text-slate-500">Please don't include card numbers, addresses or other personal data.</p>
            {err && <p className="mt-3 rounded-lg bg-red-50 p-2 text-red-700" role="alert">{err}</p>}
            <div className="mt-5 flex gap-2">
              <button onClick={submit} disabled={busy}
                      className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60">
                {busy ? "Sending…" : "Send report"}
              </button>
              <button onClick={onClose} className="rounded-lg px-4 py-2 text-slate-700 hover:bg-slate-100">Cancel</button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
