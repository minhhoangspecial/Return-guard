import { useState } from "react";
import { recheckReceiptPolicy, updateReceiptPolicy } from "../../services/receiptApi.js";
import {
  formatExceptionDays,
  formatStandardWindowText,
  getPolicyTrustTag,
  safeHostname,
} from "../../utils/policyHelpers.js";
import { PolicyEditor } from "./PolicyEditor.jsx";

export function PolicyPanel({ receipt, onChanged }) {
  const policy = receipt.policy || {};
  const [editing, setEditing] = useState(receipt.status === "unknown" && policy.confidence !== "high");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const trustTag = getPolicyTrustTag(policy);

  const runAction = async (action, onSuccess) => {
    setBusy(true);
    setError("");
    try {
      await action();
      onSuccess?.();
      onChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSave = (policyPayload) => {
    runAction(() => updateReceiptPolicy(receipt.id, policyPayload), () => setEditing(false));
  };

  const handleRecheck = () => {
    runAction(() => recheckReceiptPolicy(receipt.id), () => setEditing(false));
  };

  return (
    <aside className="min-w-0 break-words rounded-xl bg-slate-50 p-3 ring-1 ring-slate-200 sm:p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="font-semibold text-slate-900">{receipt.store} return policy</h4>
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${trustTag.className}`}>
          {trustTag.label}
        </span>
      </div>

      {policy.lookup_error && (
        <p className="mt-3 break-words rounded-lg bg-amber-50 p-2 text-sm text-amber-800">
          Automatic lookup failed: {policy.lookup_error}
        </p>
      )}

      {policy.lookup_note && (
        <p className="mt-3 rounded-lg bg-amber-50 p-2 text-sm text-amber-800">{policy.lookup_note}</p>
      )}

      {!policy.source_url && (policy.checked_urls || []).length > 0 && (
        <p className="mt-2 break-words text-sm text-slate-600">
          Pages we checked:{" "}
          {policy.checked_urls.map((url, index) => (
            <span key={url}>
              {index > 0 && ", "}
              <a className="text-blue-600 underline" href={url} target="_blank" rel="noreferrer">
                {safeHostname(url)}
              </a>
            </span>
          ))}
        </p>
      )}

      {editing ? (
        <div className="mt-3">
          <PolicyEditor
            policy={policy}
            onSave={handleSave}
            onCancel={() => setEditing(false)}
            busy={busy}
            error={error}
          />
        </div>
      ) : (
        <div className="mt-3 space-y-3 text-sm text-slate-700">
          <p>
            <span className="text-slate-500">Standard window: </span>
            <span className="font-medium text-slate-900">{formatStandardWindowText(policy)}</span>
          </p>

          {(policy.exceptions || []).length > 0 && (
            <div>
              <p className="text-slate-500">Exceptions</p>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {policy.exceptions.map((entry, index) => (
                  <li key={index}>
                    <span className="font-medium">{(entry.match || []).join(", ")}</span>:{" "}
                    {formatExceptionDays(entry.days)}
                    {entry.note ? ` – ${entry.note}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {policy.member_note && (
            <p>
              <span className="text-slate-500">Membership: </span>
              {policy.member_note}
            </p>
          )}
          {policy.conditions && (
            <p>
              <span className="text-slate-500">Conditions: </span>
              {policy.conditions}
            </p>
          )}
          {policy.source_url && (
            <p>
              <a className="text-blue-600 underline" href={policy.source_url} target="_blank" rel="noreferrer">
                Open original policy page
              </a>
            </p>
          )}

          {error && (
            <p className="rounded-lg bg-red-50 p-2 text-red-700" role="alert">
              {error}
            </p>
          )}

          <div className="grid grid-cols-1 gap-2 pt-1 min-[400px]:grid-cols-2 sm:flex sm:flex-wrap">
            <button
              onClick={() => setEditing(true)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-center font-medium hover:bg-slate-100"
            >
              {trustTag.kind === "official" ? "Edit policy" : "Enter / edit policy"}
            </button>
            {trustTag.kind !== "official" && (
              <button
                onClick={handleRecheck}
                disabled={busy}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-center font-medium hover:bg-slate-100 disabled:opacity-60"
              >
                {busy ? "Checking…" : "Retry official lookup"}
              </button>
            )}
          </div>
        </div>
      )}
    </aside>
  );
}
