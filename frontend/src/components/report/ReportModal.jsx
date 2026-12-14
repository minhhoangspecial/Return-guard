import { useState } from "react";
import { useEscapeKey } from "../../hooks/useEscapeKey.js";
import { submitProblemReport } from "../../services/reportApi.js";

const REPORT_KINDS = [
  ["wrong_policy", "The return policy is wrong or outdated"],
  ["wrong_deadline", "The deadline looks wrong"],
  ["wrong_date", "The purchase date was misread"],
  ["wrong_store", "The store was misidentified"],
  ["bug", "Something is broken"],
  ["other", "Something else"],
];

const FIELD_CLASS =
  "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200";

export function ReportModal({ receipt, onClose }) {
  const [kind, setKind] = useState(receipt ? "wrong_policy" : "bug");
  const [message, setMessage] = useState("");
  const [contact, setContact] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [submitted, setSubmitted] = useState(false);

  useEscapeKey(onClose);

  const handleSubmit = async () => {
    if (message.trim().length < 3) {
      setError("Please describe the problem in a few words.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await submitProblemReport({
        receipt_id: receipt?.id ?? null,
        kind,
        message,
        contact: contact || null,
      });
      setSubmitted(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Report a problem"
    >
      <div
        className="mx-auto max-h-[90vh] w-full max-w-md overflow-y-auto rounded-2xl bg-white p-5 text-sm shadow-xl sm:p-6"
        onClick={(event) => event.stopPropagation()}
      >
        {submitted ? (
          <>
            <h2 className="text-lg font-semibold text-slate-900">Thanks for the report</h2>
            <p className="mt-2 text-slate-600">
              We review reports to fix policies and improve accuracy. For anything urgent, contact the store directly.
            </p>
            <button
              onClick={onClose}
              className="mt-5 rounded-lg bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-700"
            >
              Close
            </button>
          </>
        ) : (
          <>
            <h2 className="text-lg font-semibold text-slate-900">Report a problem</h2>
            {receipt && (
              <p className="mt-1 text-slate-600">
                About your {receipt.store} receipt. We attach the extracted details (not your photo).
              </p>
            )}
            <label className="mt-4 block font-medium text-slate-700">
              What went wrong?
              <select
                className={FIELD_CLASS}
                value={kind}
                onChange={(event) => setKind(event.target.value)}
              >
                {REPORT_KINDS.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <label className="mt-3 block font-medium text-slate-700">
              Details
              <textarea
                className={FIELD_CLASS}
                rows={4}
                maxLength={1000}
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                placeholder="e.g. The store's website says 90 days for this item, not 30."
              />
            </label>
            <label className="mt-3 block font-medium text-slate-700">
              Email (optional, if you want a reply)
              <input
                className={FIELD_CLASS}
                type="email"
                maxLength={200}
                value={contact}
                onChange={(event) => setContact(event.target.value)}
              />
            </label>
            <p className="mt-3 text-xs text-slate-500">
              Please don't include card numbers, addresses or other personal data.
            </p>
            {error && (
              <p className="mt-3 rounded-lg bg-red-50 p-2 text-red-700" role="alert">
                {error}
              </p>
            )}
            <div className="mt-5 flex gap-2">
              <button
                onClick={handleSubmit}
                disabled={busy}
                className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
              >
                {busy ? "Sending…" : "Send report"}
              </button>
              <button
                onClick={onClose}
                className="rounded-lg px-4 py-2 text-slate-700 hover:bg-slate-100"
              >
                Cancel
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
