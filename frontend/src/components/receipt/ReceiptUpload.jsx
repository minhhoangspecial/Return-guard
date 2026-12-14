import { useRef, useState } from "react";
import { scanReceiptPhoto } from "../../services/receiptApi.js";
import { Spinner } from "../common/Spinner.jsx";

export function ReceiptUpload({ onScanned, disabled }) {
  const fileInputRef = useRef();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const handleFileSelected = async (file) => {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const extracted = await scanReceiptPhoto(file);
      onScanned(extracted);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:p-6">
      <h2 className="text-lg font-semibold text-slate-900">Add a receipt</h2>
      <p className="mt-1 text-sm text-slate-600">
        Take or choose a photo of your receipt. We'll read the purchase date and store for you.
      </p>
      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={(event) => handleFileSelected(event.target.files[0])}
      />
      <button
        onClick={() => fileInputRef.current.click()}
        disabled={busy || disabled}
        className="mt-4 w-full rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300 disabled:opacity-60 sm:w-auto"
      >
        Take / upload receipt photo
      </button>
      {busy && (
        <div className="mt-4">
          <Spinner label="Reading your receipt…" />
        </div>
      )}
      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
