import { useEffect, useState } from "react";
import { fetchStoreGuide } from "../../services/storeApi.js";
import { formatDate } from "../../utils/format.js";
import {
  buildPolicyHeadline,
  buildPolicyProductOptions,
  formatExceptionDays,
} from "../../utils/policyHelpers.js";
import { Logo } from "../common/Logo.jsx";
import { Spinner } from "../common/Spinner.jsx";
import { DeadlineCalculator } from "../lookup/DeadlineCalculator.jsx";

export function StoreGuidePage({ slug }) {
  const [guide, setGuide] = useState(null);
  const [notFound, setNotFound] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tracked, setTracked] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setNotFound(false);
    setError("");
    fetchStoreGuide(slug)
      .then((data) => {
        if (!active) return;
        if (!data) setNotFound(true);
        else setGuide(data);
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
  }, [slug]);

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 font-sans text-slate-800">
        <div className="flex justify-center">
          <Spinner label="Loading return policy…" />
        </div>
      </div>
    );
  }

  if (notFound || error || !guide) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-10 font-sans text-slate-800">
        <header className="mb-6 flex flex-col items-center">
          <a href="/" aria-label="Return to DoReturn home">
            <Logo />
          </a>
        </header>
        <main className="rounded-2xl bg-white p-6 text-center shadow-sm ring-1 ring-slate-200">
          <h1 className="text-xl font-semibold text-slate-900">
            {error ? "Could not load store policy" : "Store guide not found"}
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            {error || "We don't have a static guide for that store yet—you can look it up live on the home page."}
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <a href="/" className="rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700">
              Look up any store
            </a>
            <a
              href="/stores"
              className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Browse all stores
            </a>
          </div>
        </main>
      </div>
    );
  }

  const policy = guide.policy;
  const { headline, subtitle } = buildPolicyHeadline(policy);
  const options = buildPolicyProductOptions(policy);
  const showCalculator = options.length > 0 && (policy.default_days > 0 || options.length > 1);

  return (
    <div className="mx-auto max-w-3xl break-words px-4 py-6 font-sans text-slate-800 sm:py-8">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <a href="/" aria-label="Return to DoReturn home">
          <Logo />
        </a>
        <div className="flex items-center gap-2">
          <a
            href="/holiday-returns-2026"
            className="hidden rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-sm font-medium text-amber-900 hover:bg-amber-100 sm:inline-block"
          >
            Holiday 2026
          </a>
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
        <span className="text-slate-700">{guide.name}</span>
      </nav>

      <main className="space-y-5">
        <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-6">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-medium text-slate-700">
              {guide.category}
            </span>
            <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-medium text-blue-700">
              {guide.region}
            </span>
            {policy.verified_at && (
              <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 font-medium text-emerald-800">
                Reviewed {formatDate(policy.verified_at)}
              </span>
            )}
          </div>

          <h1 className="mt-3 text-2xl font-bold text-slate-900 sm:text-3xl">
            {guide.name} Return Policy &amp; Deadline Calculator
          </h1>
          <p className="mt-2 text-sm text-slate-600">{guide.summary}</p>

          <div className="mt-5 rounded-xl bg-slate-50 p-4 ring-1 ring-slate-200">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Standard return window</p>
            <p className="mt-1 text-3xl font-bold text-slate-900">{headline}</p>
            <p className="text-sm text-slate-600">{subtitle}</p>

            {showCalculator && (
              <DeadlineCalculator
                store={guide.name}
                country={guide.default_country}
                options={options}
                onTracked={() => setTracked(true)}
              />
            )}

            {tracked && (
              <p className="mt-2 text-sm">
                <a href="/" className="font-medium text-blue-600 underline hover:text-blue-800">
                  Open your tracked receipts to export a calendar reminder (.ics) →
                </a>
              </p>
            )}
          </div>

          {(policy.exceptions || []).length > 0 && (
            <div className="mt-6">
              <h2 className="text-base font-semibold text-slate-900">Product exceptions &amp; exclusions</h2>
              <ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-slate-700">
                {policy.exceptions.map((entry, index) => (
                  <li key={index}>
                    <span className="font-medium text-slate-900">{(entry.match || []).join(", ")}</span>:{" "}
                    <span className="font-medium">{formatExceptionDays(entry.days)}</span>
                    {entry.note ? ` — ${entry.note}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {policy.member_note && (
            <div className="mt-5">
              <h2 className="text-base font-semibold text-slate-900">Membership perks</h2>
              <p className="mt-1 text-sm text-slate-700">{policy.member_note}</p>
            </div>
          )}

          {policy.conditions && (
            <div className="mt-5">
              <h2 className="text-base font-semibold text-slate-900">Return conditions</h2>
              <p className="mt-1 text-sm text-slate-700">{policy.conditions}</p>
            </div>
          )}

          {policy.source_url && (
            <p className="mt-5 text-sm">
              <a
                href={policy.source_url}
                target="_blank"
                rel="noreferrer"
                className="font-medium text-blue-600 underline hover:text-blue-800"
              >
                Read the official {guide.name} return policy page ↗
              </a>
            </p>
          )}

          <p className="mt-4 text-xs text-slate-500">
            Estimates only. Store policies change and may differ by country, province/state, holiday season, or
            third-party marketplace seller. Always confirm directly with {guide.name} before relying on a deadline.
          </p>
        </section>

        {(guide.tips || []).length > 0 && (
          <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-6">
            <h2 className="text-base font-semibold text-slate-900">Quick tips for {guide.name} returns</h2>
            <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
              {guide.tips.map((tip, index) => (
                <li key={index}>{tip}</li>
              ))}
            </ul>
          </section>
        )}

        {(guide.faqs || []).length > 0 && (
          <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-6">
            <h2 className="text-base font-semibold text-slate-900">{guide.name} return policy FAQ</h2>
            <div className="mt-3 divide-y divide-slate-200">
              {guide.faqs.map((item) => (
                <details key={item.q} className="group py-3 first:pt-0 last:pb-0">
                  <summary className="cursor-pointer list-none font-medium text-slate-900 marker:content-none">
                    <span className="mr-2 text-blue-600 group-open:hidden">+</span>
                    <span className="mr-2 hidden text-blue-600 group-open:inline">–</span>
                    {item.q}
                  </summary>
                  <p className="mt-2 text-sm text-slate-600">{item.a}</p>
                </details>
              ))}
            </div>
          </section>
        )}

        <section className="rounded-2xl bg-blue-50 p-5 ring-1 ring-blue-100 sm:p-6">
          <h2 className="text-base font-semibold text-blue-950">Have a {guide.name} receipt right now?</h2>
          <p className="mt-1 text-sm text-blue-900">
            Take or upload a photo of your receipt on DoReturn to automatically detect items, calculate every product's
            deadline, and export free calendar reminders (7, 3, and 1 days before).
          </p>
          <a
            href="/"
            className="mt-3 inline-block rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
          >
            Scan your receipt for free →
          </a>
        </section>

        {(guide.related || []).length > 0 && (
          <section>
            <div className="flex items-baseline justify-between gap-2">
              <h2 className="text-base font-semibold text-slate-900">Other popular store return policies</h2>
              <a href="/stores" className="text-xs font-medium text-blue-600 hover:underline">
                View all →
              </a>
            </div>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              {guide.related.map((item) => (
                <a
                  key={item.slug}
                  href={`/stores/${item.slug}`}
                  className="rounded-xl bg-white p-3.5 text-sm shadow-sm ring-1 ring-slate-200 transition hover:ring-blue-300"
                >
                  <p className="font-semibold text-slate-900">{item.name}</p>
                  <p className="mt-0.5 text-xs text-slate-500">{item.region}</p>
                </a>
              ))}
            </div>
          </section>
        )}
      </main>

      <footer className="mt-10 border-t border-slate-200 pt-6 text-xs text-slate-500">
        <p>
          DoReturn is independent and is not affiliated with, endorsed by, or sponsored by {guide.name}.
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
