import { useState } from "react";
import { AppFooter } from "./components/layout/AppFooter.jsx";
import { AppHeader } from "./components/layout/AppHeader.jsx";
import { ConsentBanner } from "./components/layout/ConsentBanner.jsx";
import { ModeTabs } from "./components/layout/ModeTabs.jsx";
import { UrgentBanner } from "./components/layout/UrgentBanner.jsx";
import { StoreLookup } from "./components/lookup/StoreLookup.jsx";
import { Faq } from "./components/marketing/Faq.jsx";
import { HowItWorks } from "./components/marketing/HowItWorks.jsx";
import { ReceiptList } from "./components/receipt/ReceiptList.jsx";
import { ReceiptReview } from "./components/receipt/ReceiptReview.jsx";
import { ReceiptUpload } from "./components/receipt/ReceiptUpload.jsx";
import { ReportModal } from "./components/report/ReportModal.jsx";
import { PopularStoresStrip } from "./components/stores/PopularStoresStrip.jsx";
import { useConsent } from "./hooks/useConsent.js";
import { useDeadlineNotifications } from "./hooks/useDeadlineNotifications.js";
import { useReceipts } from "./hooks/useReceipts.js";

export default function App() {
  const { receipts, urgentReceipts, reloadReceipts, removeReceipt } = useReceipts();
  const { accepted, acceptConsent } = useConsent();
  const { permission, requestPermission } = useDeadlineNotifications(receipts);

  const [scanResult, setScanResult] = useState(null);
  const [mode, setMode] = useState("scan");
  const [reportingTarget, setReportingTarget] = useState(null);

  const handleReceiptSaved = () => {
    setScanResult(null);
    reloadReceipts();
  };

  return (
    <div className="mx-auto max-w-4xl break-words px-4 py-6 font-sans text-slate-800 sm:py-8">
      <AppHeader notificationPermission={permission} onRequestNotifications={requestPermission} />
      <UrgentBanner count={urgentReceipts.length} />
      {!accepted && <ConsentBanner onAccept={acceptConsent} />}

      <div className="space-y-4">
        <ModeTabs mode={mode} onChange={setMode} />

        {mode === "store" ? (
          <StoreLookup onTracked={reloadReceipts} onReport={() => setReportingTarget({})} />
        ) : scanResult ? (
          <ReceiptReview
            scan={scanResult}
            onCancel={() => setScanResult(null)}
            onSaved={handleReceiptSaved}
          />
        ) : (
          <ReceiptUpload onScanned={setScanResult} disabled={!accepted} />
        )}

        <ReceiptList
          receipts={receipts}
          isReviewingScan={Boolean(scanResult)}
          onDelete={removeReceipt}
          onChanged={reloadReceipts}
          onReport={setReportingTarget}
        />
      </div>

      <HowItWorks />
      <PopularStoresStrip />
      <Faq />
      <AppFooter onOpenReport={() => setReportingTarget({})} />

      {reportingTarget && (
        <ReportModal
          receipt={reportingTarget.id ? reportingTarget : null}
          onClose={() => setReportingTarget(null)}
        />
      )}
    </div>
  );
}
