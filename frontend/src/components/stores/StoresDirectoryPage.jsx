import { useEffect, useMemo, useState } from "react";
import { fetchStoreGuides } from "../../services/storeApi.js";
import { pluralize } from "../../utils/format.js";
import { Logo } from "../common/Logo.jsx";
import { Spinner } from "../common/Spinner.jsx";

function formatWindowBadge(store) {
  if (store.default_days === null || store.default_days === undefined) {
    return store.no_time_limit ? "No fixed deadline" : "Varies";
  }
  if (store.default_days === 0) return "Non-returnable";
  return pluralize(store.default_days, "day");
}

export function StoresDirectoryPage() {
  const [stores, setStores] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");

  useEffect(() => {
    let active = true;
    fetchStoreGuides()
      .then((data) => {
        if (active) setStores(data);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const categories = useMemo(() => {
    const unique = Array.from(new Set(stores.map((item) => item.category))).sort();
    return ["All", ...unique];
  }, [stores]);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return stores.filter((store) => {
      if (selectedCategory !== "All" && store.category !== selectedCategory) return false;
      if (!needle) return true;
      return (
        store.name.toLowerCase().includes(needle) ||
        store.category.toLowerCase().includes(needle) ||
        store.region.toLowerCase().includes(needle) ||
        store.summary.toLowerCase().includes(needle)
      );
    });
  }, [stores, query, selectedCategory]);

  return (
    <div className="mx-auto max-w-4xl break-words px-4 py-6 font-sans text-slate-800 sm:py-8">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <a href="/" aria-label="Return to DoReturn home">
          <Logo />
        </a>
        <a
          href="/"
          className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          Scan a receipt
        </a>
      </header>

      <nav className="mb-4 text-xs text-slate-500" aria-label="Breadcrumb">
        <a href="/" className="hover:underline">Home</a>
        {" / "}
        <span className="text-slate-700">Store Return Policies</span>
      </nav>

      <main>
        <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-6">
          <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
            Store Return Policies &amp; Deadline Calculators
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            Pick a store to see its standard return window, electronics and final-sale exceptions, and calculate your exact
            last return date from your purchase date.
          </p>

          <div className="mt-4">
            <label htmlFor="store-filter" className="sr-only">
              Filter stores
            </label>
            <input
              id="store-filter"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search 32 stores (e.g. Costco, Best Buy, Lowe's, Canadian Tire)…"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200"
            />
          </div>

          <div className="mt-3">
            <a
              href="/holiday-returns-2026"
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-900 ring-1 ring-amber-200 hover:bg-amber-100"
            >
              2026 Holiday Return Deadlines (Jan 2027 extensions) →
            </a>
          </div>
          {categories.length > 1 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {categories.map((category) => (
                <button
                  key={category}
                  type="button"
                  onClick={() => setSelectedCategory(category)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    selectedCategory === category
                      ? "bg-blue-600 text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {category}
                </button>
              ))}
            </div>
          )}
        </section>

        {loading && (
          <div className="mt-6 flex justify-center">
            <Spinner label="Loading store policies…" />
          </div>
        )}

        {error && (
          <p className="mt-6 rounded-xl bg-red-50 p-4 text-sm text-red-700" role="alert">
            {error}
          </p>
        )}

        {!loading && !error && (
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            {filtered.map((store) => (
              <a
                key={store.slug}
                href={`/stores/${store.slug}`}
                className="group flex flex-col justify-between rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition hover:ring-blue-300"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h2 className="text-lg font-semibold text-slate-900 group-hover:text-blue-700">
                      {store.name}
                    </h2>
                    <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
                      {formatWindowBadge(store)}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {store.category} · {store.region}
                    {store.exception_count > 0 ? ` · ${pluralize(store.exception_count, "exception")}` : ""}
                  </p>
                  <p className="mt-2.5 text-sm text-slate-600">{store.summary}</p>
                </div>
                <p className="mt-4 text-sm font-medium text-blue-600 group-hover:underline">
                  Calculate {store.name} return deadline →
                </p>
              </a>
            ))}
            {filtered.length === 0 && (
              <div className="rounded-2xl bg-white p-6 text-center text-sm text-slate-600 ring-1 ring-slate-200 sm:col-span-2">
                No curated guide matches "{query}".{" "}
                <a href="/" className="font-medium text-blue-600 underline">
                  Look up any store live on the home page
                </a>
                .
              </div>
            )}
          </div>
        )}

        <section className="mt-8 rounded-2xl bg-blue-50 p-5 ring-1 ring-blue-100 sm:p-6">
          <h2 className="text-base font-semibold text-blue-950">Don't see your store listed?</h2>
          <p className="mt-1 text-sm text-blue-900">
            Snap or upload your receipt, or search any store live on DoReturn—we check official store pages and create
            calendar reminders automatically.
          </p>
          <a
            href="/"
            className="mt-3 inline-block rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
          >
            Open DoReturn Receipt Scanner →
          </a>
        </section>
      </main>

      <footer className="mt-10 border-t border-slate-200 pt-6 text-xs text-slate-500">
        <p>
          DoReturn provides estimates only, not legal advice. Always confirm return deadlines and exclusions with the store.
          Not affiliated with any store.
        </p>
        <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2">
          <a className="underline" href="/">Home</a>
          <a className="underline" href="/disclaimer">Disclaimer</a>
          <a className="underline" href="/terms">Terms</a>
          <a className="underline" href="/privacy">Privacy</a>
        </div>
      </footer>
    </div>
  );
}
