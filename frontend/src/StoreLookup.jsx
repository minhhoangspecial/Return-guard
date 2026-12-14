import { useState } from "react";
import { api } from "./api.js";

const POPULAR = ["Walmart", "Target", "Costco", "Best Buy", "Home Depot", "Amazon"];
const COUNTRIES = [["US", "United States"], ["CA", "Canada"], ["GB", "United Kingdom"], ["AU", "Australia"], ["", "Other / not sure"]];

const fmt = (iso) =>
  new Date(iso + "T00:00:00").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const addDays = (iso, n) => {
  const d = new Date(iso + "T00:00:00");
  d.setDate(d.getDate() + n);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const daysUntil = (iso) => Math.round((new Date(iso + "T00:00:00") - new Date(new Date().toDateString())) / 86400000);
const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

// Choices for "what did you buy?": the standard window plus each product-specific exception
function optionsFor(p) {
  const std = p.default_days ?? null;
  const opts = [{ label: "Most items (standard policy)", days: std, key: null, noLimit: std === null && !!p.no_time_limit }];
  (p.exceptions || []).forEach((e) => {
    const name = (e.match || []).join(", ");
    if (name) opts.push({ label: name.charAt(0).toUpperCase() + name.slice(1), days: e.days ?? null, key: e.match[0], note: e.note });
  });
  return opts;
}

function Result({ data, onTracked, onReport }) {
  const p = data.policy;
  const opts = optionsFor(p);
  const [idx, setIdx] = useState(0);
  const [date, setDate] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const kind = p.confidence === "high" ? "official" : "unverified";
  const opt = opts[idx] || opts[0];

  let big, sub;
  if (p.default_days > 0) { big = plural(p.default_days, "day"); sub = `standard return window, counted from ${p.counted_from === "delivery" ? "delivery" : "purchase"}`; }
  else if (p.default_days === 0) { big = "Not returnable"; sub = "according to the policy we found"; }
  else if (p.no_time_limit) { big = "No fixed deadline"; sub = "for most items; some products have their own limits"; }
  else { big = "Not found"; sub = p.lookup_note || "We couldn't find a clear return window for this store."; }

  const deadline = date && opt.days > 0 ? addDays(date, opt.days) : null;
  const left = deadline ? daysUntil(deadline) : null;

  const track = async () => {
    setBusy(true); setErr(""); setMsg("");
    try {
      await api("/api/receipts", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ store: data.store, purchase_date: date, country: data.country || null,
                               items: opt.key ? [{ name: opt.label, category: opt.key }] : [] }),
      });
      setMsg("Added to your list below. You can add a calendar reminder there.");
      onTracked();
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="mt-5 rounded-xl bg-slate-50 p-4 ring-1 ring-slate-200">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="break-words text-lg font-semibold text-slate-900">{data.store}</h3>
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${kind === "official" ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-700"}`}>
          {kind === "official" ? `Official policy · checked ${fmt(p.verified_at)}` : "Not verified"}
        </span>
      </div>

      <p className="mt-3 text-3xl font-bold text-slate-900">{big}</p>
      <p className="text-sm text-slate-600">{sub}</p>

      {(p.exceptions || []).length > 0 && (
        <div className="mt-4 text-sm">
          <p className="font-medium text-slate-800">Exceptions by product</p>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-slate-700">
            {p.exceptions.map((e, i) => (
              <li key={i}><span className="font-medium">{(e.match || []).join(", ")}</span>:{" "}
                {e.days === 0 ? "not returnable" : e.days ? plural(e.days, "day") : "unclear"}{e.note ? ` – ${e.note}` : ""}</li>
            ))}
          </ul>
        </div>
      )}
      {p.member_note && <p className="mt-3 text-sm text-slate-700"><span className="text-slate-500">Membership: </span>{p.member_note}</p>}
      {p.conditions && <p className="mt-1 text-sm text-slate-700"><span className="text-slate-500">Conditions: </span>{p.conditions}</p>}

      <p className="mt-3 break-words text-sm text-slate-600">
        {p.source_url ? <a className="text-blue-600 underline" href={p.source_url} target="_blank" rel="noreferrer">Open the store's policy page</a>
          : (p.checked_urls || []).length > 0 && <>Pages we checked:{" "}{p.checked_urls.map((u, i) => (
              <span key={u}>{i > 0 && ", "}<a className="text-blue-600 underline" href={u} target="_blank" rel="noreferrer">{new URL(u).hostname}</a></span>))}</>}
      </p>

      {opts.length > 0 && (p.default_days > 0 || opts.length > 1) && (
        <div className="mt-5 border-t border-slate-200 pt-4">
          <p className="font-medium text-slate-900">Work out your last day</p>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            <label className="block text-sm font-medium text-slate-700">What did you buy?
              <select value={idx} onChange={(e) => setIdx(Number(e.target.value))}
                      className="mt-1 block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-3 py-2 text-base">
                {opts.map((o, i) => <option key={i} value={i}>{o.label}</option>)}
              </select>
            </label>
            <label className="block text-sm font-medium text-slate-700">Purchase date
              <input type="date" max={today()} value={date} onChange={(e) => setDate(e.target.value)}
                     className="mt-1 block w-full min-w-0 appearance-none rounded-lg border border-slate-300 bg-white px-3 py-2 text-left text-base" />
            </label>
          </div>
          {date && (
            <p className="mt-3 rounded-lg bg-white p-3 text-sm ring-1 ring-slate-200">
              {deadline ? (<>
                <span className="font-semibold text-slate-900">Estimated last day: {fmt(deadline)}</span>{" "}
                ({left < 0 ? "already passed" : left === 0 ? "today" : `${plural(left, "day")} left`})
                {opt.note ? <span className="text-slate-600"> – {opt.note}</span> : null}
              </>) : opt.days === 0 ? "This product isn't returnable according to the policy."
                : opt.noLimit ? "No fixed deadline for these items."
                : "The policy doesn't state a window for this product."}
            </p>
          )}
          {deadline && (
            <>
              <button onClick={track} disabled={busy}
                      className="mt-3 w-full rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 disabled:opacity-60 sm:w-auto">
                {busy ? "Adding…" : "Track this purchase"}
              </button>
              {msg && <p className="mt-2 text-sm text-emerald-700" role="status">{msg}</p>}
              {err && <p className="mt-2 text-sm text-red-700" role="alert">{err}</p>}
            </>
          )}
        </div>
      )}

      <p className="mt-4 text-xs text-slate-500">
        This is an estimate from the store's public pages. Policies change and can differ by location, membership and seller
        (items sold by third-party sellers on a marketplace follow that seller's policy). Always confirm with the store.{" "}
        <button className="underline" onClick={onReport}>Report an error</button>
      </p>
    </div>
  );
}

export function StoreLookup({ onTracked, onReport }) {
  const [store, setStore] = useState("");
  const [country, setCountry] = useState("US");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [data, setData] = useState(null);

  const run = async (name = store) => {
    const q = name.trim();
    if (q.length < 2) return setErr("Enter a store or seller name.");
    setBusy(true); setErr(""); setData(null);
    try {
      setData(await api("/api/policy/lookup", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ store: q, country }),
      }));
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:p-6">
      <h2 className="text-lg font-semibold text-slate-900">Look up a store's return policy</h2>
      <p className="mt-1 text-sm text-slate-600">No receipt needed. Enter a store or seller name to see its return window and exceptions.</p>

      <form className="mt-4 grid gap-3 sm:grid-cols-6" onSubmit={(e) => { e.preventDefault(); run(); }}>
        <label className="block text-sm font-medium text-slate-700 sm:col-span-3">Store or seller
          <input value={store} onChange={(e) => setStore(e.target.value)} maxLength={80} placeholder="e.g. Best Buy"
                 className="mt-1 block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-3 py-2 text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200" />
        </label>
        <label className="block text-sm font-medium text-slate-700 sm:col-span-2">Country
          <select value={country} onChange={(e) => setCountry(e.target.value)}
                  className="mt-1 block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-3 py-2 text-base">
            {COUNTRIES.map(([v, t]) => <option key={t} value={v}>{t}</option>)}
          </select>
        </label>
        <button type="submit" disabled={busy}
                className="self-end rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 disabled:opacity-60 sm:col-span-1">
          {busy ? "Looking…" : "Look up"}
        </button>
      </form>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        <span className="text-slate-500">Try:</span>
        {POPULAR.map((n) => (
          <button key={n} type="button" disabled={busy} onClick={() => { setStore(n); run(n); }}
                  className="rounded-full border border-slate-300 px-3 py-1 text-slate-700 hover:bg-slate-100 disabled:opacity-60">{n}</button>
        ))}
      </div>

      {busy && <p className="mt-4 text-sm text-slate-600" role="status">Checking the store's official return policy… this can take 20–40 seconds.</p>}
      {err && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">{err}</p>}
      {data && <Result key={`${data.store}|${data.country}`} data={data} onTracked={onTracked} onReport={onReport} />}
    </section>
  );
}
