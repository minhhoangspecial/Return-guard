import { useCallback, useEffect, useRef, useState } from "react";
import { useEscapeKey } from "../../hooks/useEscapeKey.js";

const MAX_CAPTURE_DIMENSION = 2000;
const JPEG_QUALITY = 0.9;

function describeCameraError(err) {
  const name = err?.name || "";
  if (name === "NotAllowedError" || name === "PermissionDeniedError") {
    return "Camera permission was denied. Allow camera access in your browser settings, or upload a photo instead.";
  }
  if (name === "NotFoundError" || name === "DevicesNotFoundError") {
    return "No camera was found on this device. You can upload a photo instead.";
  }
  if (name === "NotReadableError" || name === "TrackStartError") {
    return "Your camera is currently in use by another app. Close it and try again.";
  }
  if (name === "OverconstrainedError") {
    return "Could not start the requested camera. Try switching cameras or uploading a photo.";
  }
  return "Could not access your camera. You can upload a photo from your device instead.";
}

function renderVideoFrameToCanvas(video) {
  const sourceWidth = video.videoWidth || 1280;
  const sourceHeight = video.videoHeight || 720;
  const scale = Math.min(1, MAX_CAPTURE_DIMENSION / Math.max(sourceWidth, sourceHeight));
  const width = Math.max(1, Math.round(sourceWidth * scale));
  const height = Math.max(1, Math.round(sourceHeight * scale));

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(video, 0, 0, width, height);
  return canvas;
}

function canvasToJpegBlob(canvas) {
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (blob) resolve(blob);
        else reject(new Error("Could not capture image from camera."));
      },
      "image/jpeg",
      JPEG_QUALITY
    );
  });
}

export function CameraCaptureModal({ onCapture, onFallbackNative, onClose }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [facingMode, setFacingMode] = useState("environment");
  const [starting, setStarting] = useState(true);
  const [videoReady, setVideoReady] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const [previewDataUrl, setPreviewDataUrl] = useState("");
  const [capturedBlob, setCapturedBlob] = useState(null);
  const [capturing, setCapturing] = useState(false);

  const stopStream = useCallback(() => {
    const stream = streamRef.current;
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const handleClose = useCallback(() => {
    stopStream();
    onClose();
  }, [onClose, stopStream]);

  useEscapeKey(handleClose);

  useEffect(() => {
    if (previewDataUrl) {
      stopStream();
      return undefined;
    }

    let cancelled = false;

    const startCamera = async () => {
      stopStream();
      setStarting(true);
      setVideoReady(false);
      setCameraError("");

      if (!navigator.mediaDevices?.getUserMedia) {
        setStarting(false);
        setCameraError("Live camera capture is not supported in this browser. Use the button below to capture or pick a photo.");
        return;
      }

      const constraintsList = [
        {
          video: {
            facingMode: { ideal: facingMode },
            width: { ideal: 1920 },
            height: { ideal: 1080 },
          },
          audio: false,
        },
        { video: true, audio: false },
      ];

      let acquiredStream = null;
      let lastError = null;
      for (const constraints of constraintsList) {
        try {
          acquiredStream = await navigator.mediaDevices.getUserMedia(constraints);
          break;
        } catch (err) {
          lastError = err;
          if (err?.name === "NotAllowedError" || err?.name === "PermissionDeniedError") {
            break;
          }
        }
      }

      if (cancelled) {
        acquiredStream?.getTracks().forEach((track) => track.stop());
        return;
      }

      if (!acquiredStream) {
        setStarting(false);
        setCameraError(describeCameraError(lastError));
        return;
      }

      streamRef.current = acquiredStream;
      if (videoRef.current) {
        videoRef.current.srcObject = acquiredStream;
        try {
          await videoRef.current.play();
        } catch {
          // Autoplay promise can reject silently on some browsers even when frames render.
        }
      }
      setStarting(false);
    };

    startCamera();

    return () => {
      cancelled = true;
      stopStream();
    };
  }, [facingMode, previewDataUrl, stopStream]);

  const handleSnap = async () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || capturing) return;
    setCapturing(true);
    setCameraError("");
    try {
      const canvas = renderVideoFrameToCanvas(video);
      const blob = await canvasToJpegBlob(canvas);
      // Use a data URL (allowed by CSP img-src 'self' data:) for previewing the snapped photo.
      setPreviewDataUrl(canvas.toDataURL("image/jpeg", JPEG_QUALITY));
      setCapturedBlob(blob);
    } catch (err) {
      setCameraError(err.message || "Could not capture photo. Please try again.");
    } finally {
      setCapturing(false);
    }
  };

  const handleRetake = () => {
    setCapturedBlob(null);
    setPreviewDataUrl("");
  };

  const handleConfirm = () => {
    if (!capturedBlob) return;
    const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
    const file = new File([capturedBlob], `receipt-${timestamp}.jpg`, {
      type: "image/jpeg",
    });
    stopStream();
    onCapture(file);
  };

  const handleSwitchCamera = () => {
    setFacingMode((current) => (current === "environment" ? "user" : "environment"));
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/70 p-3 sm:p-4"
      onClick={handleClose}
      role="dialog"
      aria-modal="true"
      aria-label="Take receipt photo"
    >
      <div
        className="mx-auto max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-4 shadow-xl sm:p-5"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Take a receipt photo</h3>
            <p className="text-xs text-slate-500">
              Place the receipt on a flat surface in good light so the store and date are clear.
            </p>
          </div>
          <button
            type="button"
            onClick={handleClose}
            aria-label="Close camera"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
          >
            <svg className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path
                fillRule="evenodd"
                d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        </div>

        <div className="relative mt-3 overflow-hidden rounded-xl bg-slate-950">
          {previewDataUrl ? (
            <img
              src={previewDataUrl}
              alt="Captured receipt preview"
              className="max-h-[60vh] w-full object-contain"
            />
          ) : (
            <div className="relative flex min-h-[260px] items-center justify-center sm:min-h-[320px]">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                onLoadedMetadata={() => setVideoReady(true)}
                onPlaying={() => setVideoReady(true)}
                className={`max-h-[60vh] w-full object-contain ${starting || cameraError ? "opacity-0" : "opacity-100"}`}
              />
              {starting && !cameraError && (
                <div className="absolute inset-0 flex items-center justify-center bg-slate-950/80" role="status">
                  <div className="flex items-center gap-3 text-sm text-slate-100">
                    <div className="h-5 w-5 animate-spin rounded-full border-2 border-slate-600 border-t-blue-400" />
                    Starting camera…
                  </div>
                </div>
              )}
              {!starting && !cameraError && (
                <div className="pointer-events-none absolute inset-4 rounded-lg border-2 border-dashed border-white/50" />
              )}
            </div>
          )}
        </div>

        {cameraError && (
          <div className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">
            <p>{cameraError}</p>
            {onFallbackNative && (
              <button
                type="button"
                onClick={() => {
                  handleClose();
                  onFallbackNative();
                }}
                className="mt-2 font-medium text-blue-700 underline hover:text-blue-800"
              >
                Use device camera / file picker instead
              </button>
            )}
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
          {previewDataUrl ? (
            <>
              <button
                type="button"
                onClick={handleRetake}
                className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Retake
              </button>
              <button
                type="button"
                onClick={handleConfirm}
                className="flex-1 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300"
              >
                Use this photo
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={handleSwitchCamera}
                disabled={starting || Boolean(cameraError)}
                className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                Switch camera
              </button>
              <div className="flex flex-1 justify-end gap-2">
                <button
                  type="button"
                  onClick={handleClose}
                  className="rounded-xl px-4 py-2.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={handleSnap}
                  disabled={starting || !videoReady || capturing || Boolean(cameraError)}
                  className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300 disabled:opacity-50"
                >
                  {capturing ? "Capturing…" : "Capture"}
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
