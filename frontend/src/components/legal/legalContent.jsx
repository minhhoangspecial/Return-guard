const OPERATOR = import.meta.env.VITE_OPERATOR_NAME || "[Operator name]";
const EMAIL = import.meta.env.VITE_CONTACT_EMAIL || "[contact email]";
const JURISDICTION = import.meta.env.VITE_JURISDICTION || "[your jurisdiction]";
const UPDATED = "December 2026";

const Paragraph = ({ children }) => <p className="mt-2">{children}</p>;
const Heading = ({ children }) => <h3 className="mt-5 font-semibold text-slate-900">{children}</h3>;

function DisclaimerBody() {
  return (
    <>
      <Paragraph>
        DoReturn gives <b>estimates only</b>. It is not legal, consumer-protection or financial advice.
      </Paragraph>
      <Heading>Deadlines can be wrong</Heading>
      <Paragraph>
        Receipts are read automatically (optical text recognition) and may be misread (dates, store names, items). Return policies are
        found automatically from public web pages and may be incomplete, out of date, or differ by store location,
        membership level, payment method, season (e.g. holiday extensions), or product. A deadline shown as
        "Official policy" is still our best reading of a web page, not a promise from the store.
      </Paragraph>
      <Heading>The store decides</Heading>
      <Paragraph>
        The store's own policy and staff make the final decision on any return.{" "}
        <b>Always confirm the deadline and conditions with the store before relying on it</b>, and do not wait until the last day.
      </Paragraph>
      <Heading>Policies you enter yourself</Heading>
      <Paragraph>
        Policies you type in are labeled "Entered by you · not verified". DoReturn calculates dates from what you enter and cannot check it.
      </Paragraph>
      <Heading>No affiliation</Heading>
      <Paragraph>
        DoReturn is independent and is not affiliated with, endorsed by, or sponsored by any store. Store names and trademarks belong to their owners.
      </Paragraph>
      <Heading>Reminders</Heading>
      <Paragraph>
        Reminders (calendar files and browser notifications) are a convenience and may not fire, for example if notifications are blocked or your device is off. Do not rely on them alone.
      </Paragraph>
      <Heading>Limitation of liability</Heading>
      <Paragraph>
        To the maximum extent permitted by law, the service is provided "as is" and {OPERATOR} is not liable for missed return deadlines, refused returns, or any loss resulting from use of, or reliance on, DoReturn.
      </Paragraph>
    </>
  );
}

function PrivacyBody() {
  return (
    <>
      <Paragraph>
        Last updated: {UPDATED}. Operator: {OPERATOR}. Contact: {EMAIL}.
      </Paragraph>
      <Heading>No account</Heading>
      <Paragraph>
        DoReturn has no sign-up. Your browser keeps a random anonymous ID in local storage so your receipts stay separate from other visitors'. If you clear your browser data or use another device, you will not see your receipts there.
      </Paragraph>
      <Heading>What we collect and store</Heading>
      <Paragraph>
        Data read from your receipt: store name, purchase date, country, total, currency and item names/categories;
        the return policy found for the store and the deadline calculated; and any error reports you send
        (message, optional contact, and a copy of that receipt's extracted data). <b>We do not store your receipt photo.</b>
      </Paragraph>
      <Heading>Who processes it</Heading>
      <Paragraph>
        Your receipt photo is processed through third-party cloud document-reading services solely to extract receipt details
        and is not saved. Store names and public policy page text may be processed by third-party search and text-extraction
        providers to locate official return policies. These providers handle data under their own terms and privacy policies.
      </Paragraph>
      <Heading>Please avoid personal data</Heading>
      <Paragraph>
        Receipts can show names, card digits, phone numbers or loyalty numbers. Crop them out before uploading when you can, and do not put personal data in error reports.
      </Paragraph>
      <Heading>What we do not do</Heading>
      <Paragraph>
        No ads, no selling of data, no tracking cookies. We use local storage only for your anonymous ID, your consent choice and notification bookkeeping.
      </Paragraph>
      <Heading>Your controls</Heading>
      <Paragraph>
        Use "Export my data" to download everything we hold for this browser, and "Delete my data" to erase your receipts and reports at any time. You can also email {EMAIL}.
      </Paragraph>
      <Heading>Retention and security</Heading>
      <Paragraph>
        Data stays until you delete it. Connections are encrypted in transit when the site is served over HTTPS. No online service is perfectly secure.
      </Paragraph>
    </>
  );
}

function TermsBody() {
  return (
    <>
      <Paragraph>
        Last updated: {UPDATED}. By using DoReturn you agree to these terms and to the Disclaimer and Privacy pages.
      </Paragraph>
      <Heading>Use at your own risk</Heading>
      <Paragraph>
        DoReturn is provided "as is" and "as available", without warranties of any kind. Deadlines and policies are estimates (see Disclaimer).
      </Paragraph>
      <Heading>Acceptable use</Heading>
      <Paragraph>
        Do not upload content you have no right to share, attempt to overload, probe or reverse-engineer the service, use automated tools to submit requests, or use it for unlawful purposes. We may limit or block usage that harms the service.
      </Paragraph>
      <Heading>Availability and changes</Heading>
      <Paragraph>
        The service depends on third-party providers and may be slow, limited, or unavailable. We may change or discontinue features and these terms at any time; continued use means you accept the changes.
      </Paragraph>
      <Heading>Liability</Heading>
      <Paragraph>
        To the extent permitted by law, {OPERATOR} is not liable for indirect or consequential loss, or for any loss from missed deadlines or refused returns. Nothing here limits liability that cannot be limited by law.
      </Paragraph>
      <Heading>Governing law</Heading>
      <Paragraph>
        These terms are governed by the laws of {JURISDICTION}. Contact: {EMAIL}.
      </Paragraph>
    </>
  );
}

export const LEGAL_PAGES = {
  disclaimer: { title: "Disclaimer", renderBody: () => <DisclaimerBody /> },
  privacy: { title: "Privacy", renderBody: () => <PrivacyBody /> },
  terms: { title: "Terms of use", renderBody: () => <TermsBody /> },
};
