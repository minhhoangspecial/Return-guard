import { useEffect } from "react";

const OPERATOR = import.meta.env.VITE_OPERATOR_NAME || "[Operator name]";
const EMAIL = import.meta.env.VITE_CONTACT_EMAIL || "[contact email]";
const JURISDICTION = import.meta.env.VITE_JURISDICTION || "[your jurisdiction]";
const UPDATED = "December 2026";

const P = ({ children }) => <p className="mt-2">{children}</p>;
const H = ({ children }) => <h3 className="mt-5 font-semibold text-slate-900">{children}</h3>;

function Disclaimer() {
  return (
    <>
      <P>ReturnGuard gives <b>estimates only</b>. It is not legal, consumer-protection or financial advice.</P>
      <H>Deadlines can be wrong</H>
      <P>
        Receipts are read by an AI model and may be misread (dates, store names, items). Return policies are
        found automatically from public web pages and may be incomplete, out of date, or differ by store location,
        membership level, payment method, season (e.g. holiday extensions), or product. A deadline shown as
        "Official policy" is still our best reading of a web page, not a promise from the store.
      </P>
      <H>The store decides</H>
      <P>
        The store's own policy and staff make the final decision on any return. <b>Always confirm the deadline and
        conditions with the store before relying on it</b>, and do not wait until the last day.
      </P>
      <H>Policies you enter yourself</H>
      <P>Policies you type in are labeled "Entered by you · not verified". ReturnGuard calculates dates from what you enter and cannot check it.</P>
      <H>No affiliation</H>
      <P>ReturnGuard is independent and is not affiliated with, endorsed by, or sponsored by any store. Store names and trademarks belong to their owners.</P>
      <H>Reminders</H>
      <P>Reminders (calendar files and browser notifications) are a convenience and may not fire, for example if notifications are blocked or your device is off. Do not rely on them alone.</P>
      <H>Limitation of liability</H>
      <P>To the maximum extent permitted by law, the service is provided "as is" and {OPERATOR} is not liable for missed return deadlines, refused returns, or any loss resulting from use of, or reliance on, ReturnGuard.</P>
    </>
  );
}

function Privacy() {
  return (
    <>
      <P>Last updated: {UPDATED}. Operator: {OPERATOR}. Contact: {EMAIL}.</P>
      <H>No account</H>
      <P>ReturnGuard has no sign-up. Your browser keeps a random anonymous ID in local storage so your receipts stay separate from other visitors'. If you clear your browser data or use another device, you will not see your receipts there.</P>
      <H>What we collect and store</H>
      <P>
        Data read from your receipt: store name, purchase date, country, total, currency and item names/categories;
        the return policy found for the store and the deadline calculated; and any error reports you send
        (message, optional contact, and a copy of that receipt's extracted data). <b>We do not store your receipt photo.</b>
      </P>
      <H>Who processes it</H>
      <P>
        Your receipt photo is sent to Google's Gemini API to read it. Store names (and, for policy extraction, text of the
        store's public policy pages) are sent to Gemini and to the Tavily search service. These providers process data
        under their own terms and privacy policies.
      </P>
      <H>Please avoid personal data</H>
      <P>Receipts can show names, card digits, phone numbers or loyalty numbers. Crop them out before uploading when you can, and do not put personal data in error reports.</P>
      <H>What we do not do</H>
      <P>No ads, no selling of data, no tracking cookies. We use local storage only for your anonymous ID, your consent choice and notification bookkeeping.</P>
      <H>Your controls</H>
      <P>Use "Export my data" to download everything we hold for this browser, and "Delete my data" to erase your receipts and reports at any time. You can also email {EMAIL}.</P>
      <H>Retention and security</H>
      <P>Data stays until you delete it. Connections are encrypted in transit when the site is served over HTTPS. No online service is perfectly secure.</P>
    </>
  );
}

function Terms() {
  return (
    <>
      <P>Last updated: {UPDATED}. By using ReturnGuard you agree to these terms and to the Disclaimer and Privacy pages.</P>
      <H>Use at your own risk</H>
      <P>ReturnGuard is provided "as is" and "as available", without warranties of any kind. Deadlines and policies are estimates (see Disclaimer).</P>
      <H>Acceptable use</H>
      <P>Do not upload content you have no right to share, attempt to overload, probe or reverse-engineer the service, use automated tools to submit requests, or use it for unlawful purposes. We may limit or block usage that harms the service.</P>
      <H>Availability and changes</H>
      <P>The service depends on third-party providers and may be slow, limited, or unavailable. We may change or discontinue features and these terms at any time; continued use means you accept the changes.</P>
      <H>Liability</H>
      <P>To the extent permitted by law, {OPERATOR} is not liable for indirect or consequential loss, or for any loss from missed deadlines or refused returns. Nothing here limits liability that cannot be limited by law.</P>
      <H>Governing law</H>
      <P>These terms are governed by the laws of {JURISDICTION}. Contact: {EMAIL}.</P>
    </>
  );
}

const PAGES = {
  disclaimer: { title: "Disclaimer", body: <Disclaimer /> },
  privacy: { title: "Privacy", body: <Privacy /> },
  terms: { title: "Terms of use", body: <Terms /> },
};

export function LegalModal({ kind, onClose }) {
  const page = PAGES[kind];
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/50 p-0 sm:items-center sm:p-4"
         onClick={onClose} role="dialog" aria-modal="true" aria-label={page.title}>
      <div className="max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-t-2xl bg-white p-6 text-sm text-slate-700 shadow-xl sm:rounded-2xl"
           onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-900">{page.title}</h2>
          <button onClick={onClose} className="rounded-lg px-2 py-1 text-slate-500 hover:bg-slate-100" aria-label="Close">✕</button>
        </div>
        {page.body}
        <button onClick={onClose} className="mt-6 rounded-lg bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-700">Close</button>
      </div>
    </div>
  );
}
