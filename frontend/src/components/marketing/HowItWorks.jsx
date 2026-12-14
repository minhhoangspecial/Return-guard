const STEPS = [
  ["1", "Snap your receipt", "Take or upload a photo. ReturnGuard reads the store, purchase date and items."],
  ["2", "We check the return policy", "We look up the store's published policy, including exceptions for certain products, and show you the source."],
  ["3", "Get your deadline and reminders", "See the estimated last day to return, and add calendar reminders 7, 3 and 1 days before."],
];

export function HowItWorks() {
  return (
    <section className="mt-12" aria-labelledby="how">
      <h2 id="how" className="text-center text-xl font-semibold text-slate-900">
        How ReturnGuard works
      </h2>
      <ol className="mt-5 grid gap-4 sm:grid-cols-3">
        {STEPS.map(([stepNumber, title, description]) => (
          <li key={stepNumber} className="rounded-2xl bg-white p-4 text-center shadow-sm ring-1 ring-slate-200">
            <span className="mx-auto flex h-8 w-8 items-center justify-center rounded-full bg-blue-100 font-semibold text-blue-700">
              {stepNumber}
            </span>
            <h3 className="mt-3 font-semibold text-slate-900">{title}</h3>
            <p className="mt-1 text-sm text-slate-600">{description}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
