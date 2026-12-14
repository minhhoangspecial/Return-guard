import { useState } from "react";
import { createReceipt } from "../../services/receiptApi.js";
import { Spinner } from "../common/Spinner.jsx";

const FIELD_CLASS =
  "mt-1 block w-full min-w-0 appearance-none rounded-lg border border-slate-300 bg-white px-3 py-2 text-left text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200";

export function ReceiptReview({ scan, onCancel, onSaved }) {
  const [form, setForm] = useState({
    store: scan.store || "",
    purchase_date: scan.purchase_date || "",
    country: scan.country || "",
    items: scan.items || [],
    total: scan.total,
    currency: scan.currency,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const updateField = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const removeItem = (indexToRemove) => {
    updateField(
      "items",
      form.items.filter((_, index) => index !== indexToRemove)
    );
  };

  const handleSave = async () => {
    if (!form.store || !form.purchase_date) {
      setError("Please enter the store name and purchase date.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const saved = await createReceipt(form);
      onSaved(saved);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:p-6">
      <h2 className="text-lg font-semibold text-slate-900">Check what we read</h2>
      <p className="mt-1 text-sm text-slate-600">
        Fix anything that looks wrong before we look up the return policy.
      </p>

      {scan.date_ambiguous && (
        <p className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          The date on this receipt could be read two ways (day/month or month/day). Please double-check the purchase date.
        </p>
      )}

      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <label className="text-sm font-medium text-slate-700 sm:col-span-2">
          Store
          <input
            className={FIELD_CLASS}
            value={form.store}
            onChange={(event) => updateField("store", event.target.value)}
          />
        </label>
        <label className="text-sm font-medium text-slate-700">
          Country (2-letter code)
          <input
            className={FIELD_CLASS}
            maxLength={2}
            value={form.country}
            onChange={(event) => updateField("country", event.target.value.toUpperCase())}
          />
        </label>
        <label className="text-sm font-medium text-slate-700 sm:col-span-3">
          Purchase date
          <input
            type="date"
            className={FIELD_CLASS}
            value={form.purchase_date}
            onChange={(event) => updateField("purchase_date", event.target.value)}
          />
        </label>
      </div>

      {form.items.length > 0 && (
        <ul className="mt-4 divide-y divide-slate-100 rounded-lg border border-slate-200">
          {form.items.map((item, index) => (
            <li key={index} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
              <span className="min-w-0 break-words text-slate-800">
                {item.name} <span className="text-slate-500">({item.category})</span>
              </span>
              <button
                className="shrink-0 px-2 py-1 text-slate-500 hover:text-red-600"
                onClick={() => removeItem(index)}
                aria-label={`Remove ${item.name}`}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}

      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}

      {busy ? (
        <div className="mt-4">
          <Spinner label="Checking the store's official return policy… (this can take 20–40 seconds)" />
        </div>
      ) : (
        <div className="mt-5 flex flex-col gap-2 sm:flex-row sm:gap-3">
          <button
            onClick={handleSave}
            className="w-full rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300 sm:w-auto"
          >
            Check policy &amp; calculate deadline
          </button>
          <button
            onClick={onCancel}
            className="w-full rounded-xl px-4 py-3 text-slate-700 hover:bg-slate-100 sm:w-auto"
          >
            Cancel
          </button>
        </div>
      )}
    </section>
  );
}
