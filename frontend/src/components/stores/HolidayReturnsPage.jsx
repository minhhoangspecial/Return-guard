import { useEffect, useMemo, useState } from "react";
import { fetchHoliday2026Guide } from "../../services/storeApi.js";
import { downloadDeadlineIcs } from "../../utils/ics.js";
import { Logo } from "../common/Logo.jsx";
import { Spinner } from "../common/Spinner.jsx";

export function HolidayReturnsPage() {
  const [guide, setGuide] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");

  useEffect(() => {
    let active = true;
    fetchHoliday2026Guide()
      .then((data) => {
        if (active) setGuide(data);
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

  const stores = useMemo(() => {
    if (!guide?.stores) return [];
    const needle = query.trim().toLowerCase();
    if (!needle) return guide.stores;
    return guide.stores.filter(
      (item) =>
        item.name.toLowerCase().includes(needle) ||
        item.deadline_label.toLowerCase().includes(needle) ||
        item.exceptions.toLowerCase().includes(needle)
    );
  }, [guide, query]);

  return (
    <div className="mx-auto max-w-4xl break-words px-4 py-6 font-sans text-slate-800 sm:py-8">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <a href="/" aria-label="Return to DoReturn home">
          <Logo />
        </a>
        <div className="flex items-center gap-2">
          <a
            href="/stores"
            className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            All 32 stores
          </a>
          <a
            href="/"
            className="rounded-xl bg-blue-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Scan a receipt
          </a>
        </div>
      </header>

      <nav className="mb-4 text-xs text-slate-500" aria-label="Breadcrumb">
        <a href="/" className="hover:underline">Home</a>
        {" / "}
        <a href="/stores" className="hover:underline">Store Return Policies</a>
        {" / "}
        <span className="text-slate-700">Holiday Returns 2026–2027</span>
      </nav>

      <main className="space-y-6">
        <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-6">
          <span className="inline-block rounded-full bg-amber-100 px-3 py-0.5 text-xs font-semibold text-amber-800">
            2026 Holiday Season
          </span>
          <h1 className="mt-3 text-2xl font-bold text-slate-900 sm:text-3xl">
            {guide?.title || "Holiday Return Deadlines 2026–2027"}
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            {guide?.subtitle ||
              "Extended Christmas & holiday shopping return windows at major US & Canadian retailers. Always confirm exact exclusions on the store's official page."}
          </p>

          <div className="mt-4">
            <label htmlFor="holiday-filter" className="sr-only">
              Filter holiday stores
            </label>
            <input
              id="holiday-filter"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Filter by store (e.g. Amazon, Target, Best Buy, Apple)…"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200"
            />
          </div>
        </section>

        {loading && (
          <div className="flex justify-center py-6">
            <Spinner label="Loading holiday return deadlines…" />
          </div>
        )}

        {error && (
          <p className="rounded-xl bg-red-50 p-4 text-sm text-red-700" role="alert">
            {error}
          </p>
        )}

        {!loading && !error && (
          <div className="space-y-4">
            {stores.map((item) => (
              <article
                key={item.slug}
                className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-6"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-semibold text-slate-900">
                      <a href={`/stores/${item.slug}`} className="hover:text-blue-700 hover:underline">
                        {item.name}
                      </a>
                    </h2>
                    <p className="mt-0.5 text-xs text-slate-500">
                      Eligible holiday purchases: {item.purchase_window}
                    </p>
                  </div>
                  <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
                    {item.deadline_label}
                  </span>
                </div>

                <p className="mt-3 text-sm text-slate-700">{item.exceptions}</p>

                <div className="mt-4 flex flex-wrap items-center gap-3 text-sm">
                  {item.return_deadline && (
                    <button
                      type="button"
                      onClick={() =>
                        downloadDeadlineIcs({
                          store: item.name,
                          deadlineIso: item.return_deadline,
                          itemLabel: "Holiday return",
                        })
                      }
                      className="rounded-xl bg-blue-600 px-3.5 py-2 font-medium text-white hover:bg-blue-700"
                    >
                      Add reminder (.ics)
                    </button>
                  )}
                  <a
                    href={`/stores/${item.slug}`}
                    className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Open {item.name} calculator →
                  </a>
                  {item.source_url && (
                    <a
                      href={item.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs font-medium text-blue-600 underline hover:text-blue-800"
                    >
                      Official policy ↗
                    </a>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}

        {(guide?.faqs || []).length > 0 && (
          <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-6">
            <h2 className="text-base font-semibold text-slate-900">Holiday return policy FAQ</h2>
            <div className="mt-3 divide-y divide-slate-200">
              {guide.faqs.map((faq) => (
                <details key={faq.q} className="group py-3 first:pt-0 last:pb-0">
                  <summary className="cursor-pointer list-none font-medium text-slate-900 marker:content-none">
                    <span className="mr-2 text-blue-600 group-open:hidden">+</span>
                    <span className="mr-2 hidden text-blue-600 group-open:inline">–</span>
                    {faq.q}
                  </summary>
                  <p className="mt-2 text-sm text-slate-600">{faq.a}</p>
                </details>
              ))}
            </div>
          </section>
        )}
      </main>

      <footer className="mt-10 border-t border-slate-200 pt-6 text-xs text-slate-500">
        <p>
          DoReturn provides estimates only, not legal advice. Holiday cutoff dates vary by category, third-party seller,
          and country—always confirm directly with the store.
        </p>
        <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2">
          <a className="underline" href="/">Home</a>
          <a className="underline" href="/stores">Store Policies</a>
          <a className="underline" href="/disclaimer">Disclaimer</a>
          <a className="underline" href="/terms">Terms</a>
          <a className="underline" href="/privacy">Privacy</a>
        </div>
      </footer>
    </div>
  );
}
