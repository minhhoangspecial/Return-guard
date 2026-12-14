import { pluralize } from "../../utils/format.js";

export function UrgentBanner({ count }) {
  if (count === 0) return null;
  return (
    <div className="mb-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900" role="status">
      {pluralize(count, "receipt")} {count === 1 ? "has" : "have"} a return window closing within 7 days.
    </div>
  );
}
