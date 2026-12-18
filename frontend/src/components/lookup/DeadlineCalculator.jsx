import { useState } from "react";
import { createReceipt } from "../../services/receiptApi.js";
import {
  addDaysToIso,
  daysUntilIso,
  formatDate,
  getTodayIso,
  pluralize,
} from "../../utils/format.js";
import { downloadDeadlineIcs } from "../../utils/ics.js";

function formatDaysRemaining(daysLeft) {
  if (daysLeft < 0) return "already passed";
  if (daysLeft === 0) return "today";
  return `${pluralize(daysLeft, "day")} left`;
}

export function DeadlineCalculator({ store, country, options, onTracked }) {
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [purchaseDate, setPurchaseDate] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const selectedOption = options[selectedIndex] || options[0];
  const deadline = purchaseDate && selectedOption.days > 0 ? addDaysToIso(purchaseDate, selectedOption.days) : null;
  const daysLeft = deadline ? daysUntilIso(deadline) : null;

  const handleTrackPurchase = async () => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await createReceipt({
        store,
        purchase_date: purchaseDate,
        country: country || null,
        items: selectedOption.key ? [{ name: selectedOption.label, category: selectedOption.key }] : [],
      });
      setMessage("Added to your list below. You can add a calendar reminder there.");
      onTracked();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mt-5 border-t border-slate-200 pt-4">
      <p className="font-medium text-slate-900">Work out your last day</p>
      <div className="mt-2 grid gap-3 sm:grid-cols-2">
        <label className="block text-sm font-medium text-slate-700">
          What did you buy?
          <select
            value={selectedIndex}
            onChange={(event) => setSelectedIndex(Number(event.target.value))}
            className="mt-1 block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-3 py-2 text-base"
          >
            {options.map((option, index) => (
              <option key={index} value={index}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm font-medium text-slate-700">
          Purchase date
          <input
            type="date"
            max={getTodayIso()}
            value={purchaseDate}
            onChange={(event) => setPurchaseDate(event.target.value)}
            className="mt-1 block w-full min-w-0 appearance-none rounded-lg border border-slate-300 bg-white px-3 py-2 text-left text-base"
          />
        </label>
      </div>

      {purchaseDate && (
        <p className="mt-3 rounded-lg bg-white p-3 text-sm ring-1 ring-slate-200">
          {deadline ? (
            <>
              <span className="font-semibold text-slate-900">Estimated last day: {formatDate(deadline)}</span>{" "}
              ({formatDaysRemaining(daysLeft)})
              {selectedOption.note ? <span className="text-slate-600"> – {selectedOption.note}</span> : null}
            </>
          ) : selectedOption.days === 0 ? (
            "This product isn't returnable according to the policy."
          ) : selectedOption.noLimit ? (
            "No fixed deadline for these items."
          ) : (
            "The policy doesn't state a window for this product."
          )}
        </p>
      )}

      {deadline && (
        <>
          <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
            <button
              type="button"
              onClick={() =>
                downloadDeadlineIcs({
                  store,
                  deadlineIso: deadline,
                  itemLabel: selectedOption.key ? selectedOption.label : "",
                })
              }
              className="w-full rounded-xl bg-blue-600 px-4 py-3 text-sm font-medium text-white hover:bg-blue-700 sm:w-auto"
            >
              Download calendar reminder (.ics)
            </button>
            <button
              type="button"
              onClick={handleTrackPurchase}
              disabled={busy}
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-60 sm:w-auto"
            >
              {busy ? "Saving…" : "Save to my tracked list"}
            </button>
          </div>
          {message && (
            <p className="mt-2 text-sm text-emerald-700" role="status">
              {message}
            </p>
          )}
          {error && (
            <p className="mt-2 text-sm text-red-700" role="alert">
              {error}
            </p>
          )}
        </>
      )}
    </div>
  );
}
