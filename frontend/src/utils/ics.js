import { addDaysToIso } from "./format.js";

const ALARM_DAYS = [7, 3, 1];

function sanitizeIcsText(text) {
  return String(text || "")
    .replace(/[\r\n,;\\]/g, " ")
    .trim()
    .slice(0, 100);
}

function toIcsCompactDate(isoDate) {
  return isoDate.replace(/-/g, "");
}

function toIcsTimestamp(date = new Date()) {
  return date.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}

/**
 * Build an RFC 5545 iCalendar string for a return deadline with 7/3/1-day alarms.
 */
export function buildDeadlineIcs({ store, deadlineIso, itemLabel = "" }) {
  const safeStore = sanitizeIcsText(store) || "Store";
  const safeItem = sanitizeIcsText(itemLabel);
  const dtstart = toIcsCompactDate(deadlineIso);
  const dtend = toIcsCompactDate(addDaysToIso(deadlineIso, 1));
  const dtstamp = toIcsTimestamp();
  const slug = safeStore.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "store";

  const summary = safeItem
    ? `Return deadline - ${safeStore} (${safeItem})`
    : `Return deadline - ${safeStore}`;

  const alarms = ALARM_DAYS.map(
    (days) =>
      `BEGIN:VALARM\r\n` +
      `ACTION:DISPLAY\r\n` +
      `DESCRIPTION:${days} day(s) left to return your ${safeStore} purchase\r\n` +
      `TRIGGER:-P${days}D\r\n` +
      `END:VALARM\r\n`
  ).join("");

  return (
    "BEGIN:VCALENDAR\r\n" +
    "VERSION:2.0\r\n" +
    "PRODID:-//DoReturn//EN\r\n" +
    "BEGIN:VEVENT\r\n" +
    `UID:doreturn-${slug}-${dtstart}@doreturn.com\r\n` +
    `DTSTAMP:${dtstamp}\r\n` +
    `DTSTART;VALUE=DATE:${dtstart}\r\n` +
    `DTEND;VALUE=DATE:${dtend}\r\n` +
    `SUMMARY:${summary}\r\n` +
    "DESCRIPTION:Estimated deadline via DoReturn. Always confirm with the store before returning.\r\n" +
    alarms +
    "END:VEVENT\r\n" +
    "END:VCALENDAR\r\n"
  );
}

/**
 * Trigger a browser download for a generated .ics calendar reminder file.
 */
export function downloadDeadlineIcs({ store, deadlineIso, itemLabel = "" }) {
  const content = buildDeadlineIcs({ store, deadlineIso, itemLabel });
  const blob = new Blob([content], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const slug =
    String(store || "return")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "") || "return";
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `${slug}-return-${deadlineIso}.ics`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
