const FEATURED_STORES = [
  { slug: "costco", name: "Costco", window: "No fixed deadline", detail: "90 days electronics" },
  { slug: "walmart", name: "Walmart", window: "90 days", detail: "30 days electronics" },
  { slug: "amazon", name: "Amazon", window: "30 days", detail: "From delivery" },
  { slug: "best-buy", name: "Best Buy", window: "15–30 days", detail: "14 days phones" },
  { slug: "target", name: "Target", window: "90 days", detail: "30 days electronics" },
  { slug: "ikea", name: "IKEA", window: "365 days", detail: "180 days opened" },
  { slug: "apple", name: "Apple Store", window: "14 days", detail: "From delivery" },
  { slug: "canadian-tire", name: "Canadian Tire", window: "90 days", detail: "30 days electronics" },
];

export function PopularStoresStrip() {
  return (
    <section className="mt-12" aria-labelledby="popular-stores">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="popular-stores" className="text-xl font-semibold text-slate-900">
          Popular store return policies
        </h2>
        <a href="/stores" className="text-sm font-medium text-blue-600 hover:text-blue-800 hover:underline">
          Browse all 16 stores →
        </a>
      </div>
      <p className="mt-1 text-sm text-slate-600">
        Check return windows, product exceptions, and calculate your exact last return day for major US &amp; Canadian stores.
      </p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {FEATURED_STORES.map((store) => (
          <a
            key={store.slug}
            href={`/stores/${store.slug}`}
            className="group rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 transition hover:ring-blue-300"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-slate-900 group-hover:text-blue-700">{store.name}</span>
              <span className="text-xs text-slate-400 group-hover:text-blue-600">→</span>
            </div>
            <p className="mt-2 text-sm font-medium text-blue-700">{store.window}</p>
            <p className="mt-0.5 text-xs text-slate-500">{store.detail}</p>
          </a>
        ))}
      </div>
    </section>
  );
}
