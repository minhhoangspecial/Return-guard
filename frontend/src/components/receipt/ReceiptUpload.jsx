import { useRef, useState } from "react";
import { scanReceiptPhoto } from "../../services/receiptApi.js";
import { Spinner } from "../common/Spinner.jsx";
import { CameraCaptureModal } from "./CameraCaptureModal.jsx";

export function ReceiptUpload({ onScanned, disabled }) {
  const uploadInputRef = useRef(null);
  const nativeCameraInputRef = useRef(null);
  const [cameraOpen, setCameraOpen] = useState(false);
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

  const handleInputChange = (event) => {
    const file = event.target.files?.[0];
    // Reset input so selecting the same file again still triggers onChange.
    event.target.value = "";
    handleFileSelected(file);
  };

  const handleTakePhotoClick = () => {
    setError("");
    if (navigator.mediaDevices?.getUserMedia) {
      setCameraOpen(true);
    } else {
      nativeCameraInputRef.current?.click();
    }
  };

  const handleCameraCaptured = (file) => {
    setCameraOpen(false);
    handleFileSelected(file);
  };

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:p-6">
      <h2 className="text-lg font-semibold text-slate-900">Add a receipt</h2>
      <p className="mt-1 text-sm text-slate-600">
        Snap a photo with your camera or upload an existing receipt image. We'll read the purchase date and store for you.
      </p>

      {/* Gallery / file upload input (without forced capture attribute) */}
      <input
        ref={uploadInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp,image/gif"
        className="hidden"
        onChange={handleInputChange}
      />

      {/* Native camera fallback input for browsers without getUserMedia */}
      <input
        ref={nativeCameraInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={handleInputChange}
      />

      <div className="mt-4 flex flex-col gap-3 sm:flex-row">
        <button
          type="button"
          onClick={handleTakePhotoClick}
          disabled={busy || disabled}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300 disabled:opacity-60 sm:w-auto"
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 8a2 2 0 012-2h2.172a2 2 0 001.414-.586l.828-.828A2 2 0 0110.828 4h2.344a2 2 0 011.414.586l.828.828A2 2 0 0016.828 6H19a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2V8z" />
            <circle cx="12" cy="13" r="3.5" />
          </svg>
          Take receipt photo
        </button>

        <button
          type="button"
          onClick={() => uploadInputRef.current?.click()}
          disabled={busy || disabled}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-3 font-medium text-slate-700 hover:bg-slate-50 focus:outline-none focus-visible:ring-4 focus-visible:ring-slate-200 disabled:opacity-60 sm:w-auto"
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M12 4v12m0-12l-4 4m4-4l4 4" />
          </svg>
          Upload receipt image
        </button>
      </div>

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

      {cameraOpen && (
        <CameraCaptureModal
          onCapture={handleCameraCaptured}
          onFallbackNative={() => nativeCameraInputRef.current?.click()}
          onClose={() => setCameraOpen(false)}
        />
      )}
    </section>
  );
}
