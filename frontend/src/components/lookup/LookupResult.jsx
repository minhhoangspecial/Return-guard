import { formatDate } from "../../utils/format.js";
import {
  buildPolicyHeadline,
  buildPolicyProductOptions,
  formatExceptionDays,
  safeHostname,
} from "../../utils/policyHelpers.js";
import { DeadlineCalculator } from "./DeadlineCalculator.jsx";

export function LookupResult({ data, onTracked, onReport }) {
  const policy = data.policy;
  const options = buildPolicyProductOptions(policy);
  const { headline, subtitle } = buildPolicyHeadline(policy);
  const isOfficial = policy.confidence === "high";
  const showCalculator = options.length > 0 && (policy.default_days > 0 || options.length > 1);

  return (
    <div className="mt-5 rounded-xl bg-slate-50 p-4 ring-1 ring-slate-200">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="break-words text-lg font-semibold text-slate-900">{data.store}</h3>
        <span
          className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
            isOfficial ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-700"
          }`}
        >
          {isOfficial ? `Official policy · checked ${formatDate(policy.verified_at)}` : "Not verified"}
        </span>
      </div>

      <p className="mt-3 text-3xl font-bold text-slate-900">{headline}</p>
      <p className="text-sm text-slate-600">{subtitle}</p>

      {(policy.exceptions || []).length > 0 && (
        <div className="mt-4 text-sm">
          <p className="font-medium text-slate-800">Exceptions by product</p>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-slate-700">
            {policy.exceptions.map((entry, index) => (
              <li key={index}>
                <span className="font-medium">{(entry.match || []).join(", ")}</span>:{" "}
                {formatExceptionDays(entry.days)}
                {entry.note ? ` – ${entry.note}` : ""}
              </li>
            ))}
          </ul>
        </div>
      )}

      {policy.member_note && (
        <p className="mt-3 text-sm text-slate-700">
          <span className="text-slate-500">Membership: </span>
          {policy.member_note}
        </p>
      )}
      {policy.conditions && (
        <p className="mt-1 text-sm text-slate-700">
          <span className="text-slate-500">Conditions: </span>
          {policy.conditions}
        </p>
      )}

      <p className="mt-3 break-words text-sm text-slate-600">
        {policy.source_url ? (
          <a className="text-blue-600 underline" href={policy.source_url} target="_blank" rel="noreferrer">
            Open the store's policy page
          </a>
        ) : (
          (policy.checked_urls || []).length > 0 && (
            <>
              Pages we checked:{" "}
              {policy.checked_urls.map((url, index) => (
                <span key={url}>
                  {index > 0 && ", "}
                  <a className="text-blue-600 underline" href={url} target="_blank" rel="noreferrer">
                    {safeHostname(url)}
                  </a>
                </span>
              ))}
            </>
          )
        )}
      </p>

      {showCalculator && (
        <DeadlineCalculator
          store={data.store}
          country={data.country}
          options={options}
          onTracked={onTracked}
        />
      )}

      <p className="mt-4 text-xs text-slate-500">
        This is an estimate from the store's public pages. Policies change and can differ by location, membership and seller
        (items sold by third-party sellers on a marketplace follow that seller's policy). Always confirm with the store.{" "}
        <button className="underline" onClick={onReport}>
          Report an error
        </button>
      </p>
    </div>
  );
}
