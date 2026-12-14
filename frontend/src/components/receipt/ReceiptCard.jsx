import { downloadReceiptCalendar } from "../../services/receiptApi.js";
import { formatDate, pluralize } from "../../utils/format.js";
import { getReceiptBadge } from "../../utils/policyHelpers.js";
import { PolicyPanel } from "./PolicyPanel.jsx";

function getUnavailableStatusMessage(status, confidence) {
  if (status === "non_returnable") {
    return "According to this policy, these items are not returnable.";
  }
  if (status === "no_limit") {
    return "This store's policy sets no fixed return deadline for these items. Conditions may still apply, so check the policy panel.";
  }
  if (confidence === "high") {
    return "The policy page doesn't state a return window for these items. Check the original page, or enter the window yourself.";
  }
  return "We couldn't verify this store's policy. Enter it in the policy panel, or retry the lookup.";
}

export function ReceiptCard({ receipt, onDelete, onChanged, onReport }) {
  const badge = getReceiptBadge(receipt);
  const policy = receipt.policy || {};
  const itemExceptions = receipt.items.filter(
    (item) => item.note || (item.days !== null && item.days !== policy.default_days)
  );

  const handleDownloadIcs = () => {
    downloadReceiptCalendar(receipt.id).catch((error) => alert(error.message));
  };

  return (
    <article className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="break-words text-lg font-semibold text-slate-900">{receipt.store}</h3>
          <p className="text-sm text-slate-600">Purchased {formatDate(receipt.purchase_date)}</p>
        </div>
        <span className={`shrink-0 whitespace-nowrap rounded-full px-3 py-1 text-sm font-medium ${badge.className}`}>
          {badge.text}
        </span>
      </div>

      <div className="mt-4 grid gap-5 md:grid-cols-2">
        <div className="min-w-0">
          {receipt.status === "ok" ? (
            <dl className="grid grid-cols-1 gap-3 text-sm min-[400px]:grid-cols-2">
              <div>
                <dt className="text-slate-500">Return window</dt>
                <dd className="font-medium text-slate-900">
                  {pluralize(policy.default_days, "day")}
                  {policy.counted_from === "delivery" ? " (from delivery)" : ""}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Estimated last day</dt>
                <dd className="font-medium text-slate-900">{formatDate(receipt.deadline)}</dd>
              </div>
            </dl>
          ) : (
            <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
              {getUnavailableStatusMessage(receipt.status, policy.confidence)}
            </p>
          )}

          {policy.no_time_limit && receipt.status === "ok" && (
            <p className="mt-3 text-sm text-slate-600">
              Items without an exception below have no fixed time limit.
            </p>
          )}

          {itemExceptions.length > 0 && (
            <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm">
              <p className="font-medium text-slate-800">Product-specific exceptions</p>
              <ul className="mt-1 space-y-1 text-slate-700">
                {itemExceptions.map((item, index) => (
                  <li key={index}>
                    {item.name}:{" "}
                    {item.days === 0
                      ? "not returnable"
                      : item.days
                      ? `${pluralize(item.days, "day")} (by ${formatDate(item.deadline)})`
                      : "unclear"}
                    {item.note ? ` – ${item.note}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <p className="mt-3 text-xs text-slate-500">
            This is an estimated deadline
            {policy.confidence === "manual" ? " based on a policy you entered" : ""}; please confirm with the store before returning.
          </p>

          <div className="mt-4 grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
            {receipt.deadline && (
              <button
                onClick={handleDownloadIcs}
                className="col-span-2 rounded-lg bg-slate-900 px-3 py-2.5 text-center text-sm font-medium text-white hover:bg-slate-700"
              >
                Add reminder to calendar
              </button>
            )}
            <button
              onClick={() => onReport(receipt)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-center text-sm text-slate-600 hover:bg-slate-100"
            >
              Report a problem
            </button>
            <button
              onClick={() => onDelete(receipt.id)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-center text-sm text-slate-600 hover:bg-slate-100"
            >
              Delete
            </button>
          </div>
        </div>

        <PolicyPanel receipt={receipt} onChanged={onChanged} />
      </div>
    </article>
  );
}
