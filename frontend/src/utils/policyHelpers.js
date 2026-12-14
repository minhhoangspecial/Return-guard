import { formatDate, pluralize } from "./format.js";

/**
 * Pure presentation helpers for receipt status badges, policy trust tags, and product exception options.
 */

export function getReceiptBadge(receipt) {
  if (receipt.days_left === null && receipt.status === "no_limit") {
    return { text: "No fixed deadline", className: "bg-emerald-100 text-emerald-800" };
  }
  if (receipt.days_left === null) {
    return { text: "Unknown", className: "bg-slate-100 text-slate-700" };
  }
  if (receipt.days_left < 0) {
    return { text: "Expired", className: "bg-red-100 text-red-700" };
  }
  if (receipt.days_left === 0) {
    return { text: "Due today", className: "bg-red-100 text-red-700" };
  }
  if (receipt.days_left <= 7) {
    return { text: `${pluralize(receipt.days_left, "day")} left`, className: "bg-amber-100 text-amber-800" };
  }
  return { text: `${pluralize(receipt.days_left, "day")} left`, className: "bg-emerald-100 text-emerald-800" };
}

export function getPolicyTrustKind(policy) {
  if (policy?.confidence === "manual") return "manual";
  if (policy?.confidence === "high") return "official";
  return "unverified";
}

export function getPolicyTrustTag(policy) {
  const kind = getPolicyTrustKind(policy);
  if (kind === "official") {
    return {
      kind,
      label: `Official policy · checked ${formatDate(policy.verified_at)}`,
      className: "bg-emerald-100 text-emerald-800",
    };
  }
  if (kind === "manual") {
    return {
      kind,
      label: "Entered by you · not verified",
      className: "bg-amber-100 text-amber-800",
    };
  }
  return {
    kind,
    label: "Not verified",
    className: "bg-slate-200 text-slate-700",
  };
}

export function formatStandardWindowText(policy) {
  if (policy.default_days === null || policy.default_days === undefined) {
    return policy.no_time_limit ? "no fixed time limit" : "not stated on the page";
  }
  if (policy.default_days === 0) return "not returnable";
  const origin = policy.counted_from === "delivery" ? "delivery" : "purchase";
  return `${pluralize(policy.default_days, "day")} from ${origin}`;
}

export function buildPolicyHeadline(policy) {
  if (policy.default_days > 0) {
    const origin = policy.counted_from === "delivery" ? "delivery" : "purchase";
    return {
      headline: pluralize(policy.default_days, "day"),
      subtitle: `standard return window, counted from ${origin}`,
    };
  }
  if (policy.default_days === 0) {
    return { headline: "Not returnable", subtitle: "according to the policy we found" };
  }
  if (policy.no_time_limit) {
    return {
      headline: "No fixed deadline",
      subtitle: "for most items; some products have their own limits",
    };
  }
  return {
    headline: "Not found",
    subtitle: policy.lookup_note || "We couldn't find a clear return window for this store.",
  };
}

export function buildPolicyProductOptions(policy) {
  const standardDays = policy.default_days ?? null;
  const options = [
    {
      label: "Most items (standard policy)",
      days: standardDays,
      key: null,
      noLimit: standardDays === null && !!policy.no_time_limit,
    },
  ];
  for (const exception of policy.exceptions || []) {
    const name = (exception.match || []).join(", ");
    if (!name) continue;
    options.push({
      label: name.charAt(0).toUpperCase() + name.slice(1),
      days: exception.days ?? null,
      key: exception.match[0],
      note: exception.note,
    });
  }
  return options;
}

export function formatExceptionDays(days) {
  if (days === 0) return "not returnable";
  if (days) return pluralize(days, "day");
  return "unclear";
}

export function safeHostname(url) {
  try {
    return new URL(url).hostname;
  } catch {
    return url;
  }
}
