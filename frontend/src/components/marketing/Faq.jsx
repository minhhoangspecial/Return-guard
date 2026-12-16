const FAQ_ITEMS = [
  [
    "How does DoReturn find my return deadline?",
    "It reads the store and purchase date from your receipt, looks up the store's published return policy, and adds the return window to your purchase date. Every result shows where the policy came from and when it was checked.",
  ],
  [
    "Can I check a store's return policy without a receipt?",
    'Yes. Use "Look up a store", enter a store or seller name and pick your country. You\'ll see the return window, product exceptions and a link to the store\'s own policy page, and you can work out your last day from your purchase date.',
  ],
  [
    "Is the deadline guaranteed?",
    "No. Deadlines are estimates. Policies can change and may depend on membership level, location, season or the product. The store makes the final decision, so confirm with the store before relying on a date.",
  ],
  [
    "Do I need an account?",
    "No. DoReturn has no sign-up. Your receipts are kept under an anonymous ID in your browser, and you can export or delete your data at any time.",
  ],
  [
    "Is my receipt photo stored?",
    "We don't store the photo. It is processed only long enough to read the store, date and items, then discarded. Cropping out names or card digits before uploading is a good habit.",
  ],
  [
    "What if the store's policy can't be found?",
    'You can type the policy in yourself. It will be labeled "Entered by you · not verified" and DoReturn will calculate the deadline from it.',
  ],
  [
    "What about stores with no fixed return deadline?",
    'Some stores let you return most items at any time, with exceptions for certain products. When the policy says so, DoReturn shows "No fixed deadline" and only calculates dates for the products that have one.',
  ],
];

export function Faq() {
  return (
    <section className="mt-12" aria-labelledby="faq">
      <h2 id="faq" className="text-center text-xl font-semibold text-slate-900">
        Frequently asked questions
      </h2>
      <div className="mt-5 divide-y divide-slate-200 rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
        {FAQ_ITEMS.map(([question, answer]) => (
          <details key={question} className="group p-4">
            <summary className="cursor-pointer list-none font-medium text-slate-900 marker:content-none">
              <span className="mr-2 text-blue-600 group-open:hidden">+</span>
              <span className="mr-2 hidden text-blue-600 group-open:inline">–</span>
              {question}
            </summary>
            <p className="mt-2 text-sm text-slate-600">{answer}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
