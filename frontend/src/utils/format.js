/**
 * Date and text formatting helpers shared across receipt and lookup views.
 */

export function formatDate(isoDate) {
  if (!isoDate) return "—";
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function pluralize(count, singularWord) {
  return `${count} ${singularWord}${count === 1 ? "" : "s"}`;
}

export function addDaysToIso(isoDate, days) {
  const date = new Date(`${isoDate}T00:00:00`);
  date.setDate(date.getDate() + days);
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}`;
}

export function daysUntilIso(isoDate) {
  const target = new Date(`${isoDate}T00:00:00`);
  const todayMidnight = new Date(new Date().toDateString());
  return Math.round((target - todayMidnight) / 86_400_000);
}

export function getTodayIso() {
  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}`;
}
