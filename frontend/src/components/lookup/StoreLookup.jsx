import { useState } from "react";
import { lookupStorePolicy } from "../../services/policyApi.js";
import { LookupResult } from "./LookupResult.jsx";

const POPULAR_STORES = ["Walmart", "Target", "Costco", "Best Buy", "Home Depot", "Amazon"];
const COUNTRY_OPTIONS = [
  ["US", "United States"],
  ["CA", "Canada"],
  ["GB", "United Kingdom"],
  ["AU", "Australia"],
  ["", "Other / not sure"],
];

export function StoreLookup({ onTracked, onReport }) {
  const [store, setStore] = useState("");
  const [country, setCountry] = useState("US");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const performLookup = async (storeName = store) => {
    const trimmed = storeName.trim();
    if (trimmed.length < 2) {
      setError("Enter a store or seller name.");
      return;
    }
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const response = await lookupStorePolicy(trimmed, country);
      setResult(response);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    performLookup();
  };

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:p-6">
      <h2 className="text-lg font-semibold text-slate-900">Look up a store's return policy</h2>
      <p className="mt-1 text-sm text-slate-600">
        No receipt needed. Enter a store or seller name to see its return window and exceptions.
      </p>

      <form className="mt-4 grid gap-3 sm:grid-cols-6" onSubmit={handleSubmit}>
        <label className="block text-sm font-medium text-slate-700 sm:col-span-3">
          Store or seller
          <input
            value={store}
            onChange={(event) => setStore(event.target.value)}
            maxLength={80}
            placeholder="e.g. Best Buy"
            className="mt-1 block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-3 py-2 text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200"
          />
        </label>
        <label className="block text-sm font-medium text-slate-700 sm:col-span-2">
          Country
          <select
            value={country}
            onChange={(event) => setCountry(event.target.value)}
            className="mt-1 block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-3 py-2 text-base"
          >
            {COUNTRY_OPTIONS.map(([code, label]) => (
              <option key={label} value={code}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <button
          type="submit"
          disabled={busy}
          className="self-end rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 disabled:opacity-60 sm:col-span-1"
        >
          {busy ? "Looking…" : "Look up"}
        </button>
      </form>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        <span className="text-slate-500">Try:</span>
        {POPULAR_STORES.map((name) => (
          <button
            key={name}
            type="button"
            disabled={busy}
            onClick={() => {
              setStore(name);
              performLookup(name);
            }}
            className="rounded-full border border-slate-300 px-3 py-1 text-slate-700 hover:bg-slate-100 disabled:opacity-60"
          >
            {name}
          </button>
        ))}
      </div>

      {busy && (
        <p className="mt-4 text-sm text-slate-600" role="status">
          Checking the store's official return policy… this can take 20–40 seconds.
        </p>
      )}
      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}
      {result && (
        <LookupResult
          key={`${result.store}|${result.country}`}
          data={result}
          onTracked={onTracked}
          onReport={onReport}
        />
      )}
    </section>
  );
}
