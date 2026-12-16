export function ConsentBanner({ onAccept }) {
  return (
    <div className="mb-4 rounded-xl bg-blue-50 p-4 text-sm text-blue-900" role="region" aria-label="Before you start">
      <p className="font-medium">Before you start</p>
      <p className="mt-1">
        DoReturn gives <b>estimated</b> return deadlines and can make mistakes. Always confirm with the store.
        Your receipt photo is processed automatically to read the store and purchase date and is not stored by us.
      </p>
      <p className="mt-2">
        <a className="underline" href="/disclaimer" target="_blank" rel="noopener">Disclaimer</a>
        {" · "}
        <a className="underline" href="/privacy" target="_blank" rel="noopener">Privacy</a>
        {" · "}
        <a className="underline" href="/terms" target="_blank" rel="noopener">Terms</a>
      </p>
      <button
        onClick={onAccept}
        className="mt-3 w-full rounded-lg bg-blue-600 px-4 py-2.5 font-medium text-white hover:bg-blue-700 sm:w-auto"
      >
        I understand and agree
      </button>
    </div>
  );
}
