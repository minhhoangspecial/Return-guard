import { useEffect, useRef, useState } from "react";
import { api, downloadFile } from "./api.js";
import { LegalModal } from "./Legal.jsx";
import { ReportModal } from "./ReportModal.jsx";

const fmt = (iso) =>
  iso
    ? new Date(iso + "T00:00:00").toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
      })
    : "—";
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
function badge(r) {
  if (r.days_left === null && r.status === "no_limit")
    return {
      text: "No fixed deadline",
      cls: "bg-emerald-100 text-emerald-800",
    };
  if (r.days_left === null)
    return { text: "Unknown", cls: "bg-slate-100 text-slate-700" };
  if (r.days_left < 0)
    return { text: "Expired", cls: "bg-red-100 text-red-700" };
  if (r.days_left === 0)
    return { text: "Due today", cls: "bg-red-100 text-red-700" };
  if (r.days_left <= 7)
    return {
      text: `${plural(r.days_left, "day")} left`,
      cls: "bg-amber-100 text-amber-800",
    };
  return {
    text: `${plural(r.days_left, "day")} left`,
    cls: "bg-emerald-100 text-emerald-800",
  };
}

function Spinner({ label }) {
  return (
    <div className="flex items-center gap-3 text-slate-600" role="status">
      <div className="h-5 w-5 animate-spin rounded-full border-2 border-slate-300 border-t-blue-600" />
      {label}
    </div>
  );
}

function Upload({ onScanned, disabled }) {
  const input = useRef();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const pick = async (file) => {
    if (!file) return;
    setBusy(true);
    setErr("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      onScanned(await api("/api/scan", { method: "POST", body: fd }));
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm sm:p-6 ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold text-slate-900">Add a receipt</h2>
      <p className="mt-1 text-sm text-slate-600">
        Take or choose a photo of your receipt. We'll read the purchase date and
        store for you.
      </p>
      <input
        ref={input}
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={(e) => pick(e.target.files[0])}
      />
      <button
        onClick={() => input.current.click()}
        disabled={busy || disabled}
        className="mt-4 w-full rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300 disabled:opacity-60 sm:w-auto"
      >
        Take / upload receipt photo
      </button>
      {busy && (
        <div className="mt-4">
          <Spinner label="Reading your receipt…" />
        </div>
      )}
      {err && (
        <p
          className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700"
          role="alert"
        >
          {err}
        </p>
      )}
    </section>
  );
}

function Review({ scan, onCancel, onSaved }) {
  const [f, setF] = useState({
    store: scan.store || "",
    purchase_date: scan.purchase_date || "",
    country: scan.country || "",
    items: scan.items || [],
    total: scan.total,
    currency: scan.currency,
  });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const set = (k, v) => setF((p) => ({ ...p, [k]: v }));
  const field =
    "mt-1 block w-full min-w-0 appearance-none rounded-lg border border-slate-300 bg-white px-3 py-2 text-left text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200";

  const save = async () => {
    if (!f.store || !f.purchase_date)
      return setErr("Please enter the store name and purchase date.");
    setBusy(true);
    setErr("");
    try {
      onSaved(
        await api("/api/receipts", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(f),
        }),
      );
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-2xl bg-white p-4 shadow-sm sm:p-6 ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold text-slate-900">
        Check what we read
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        Fix anything that looks wrong before we look up the return policy.
      </p>
      {scan.date_ambiguous && (
        <p className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          The date on this receipt could be read two ways (day/month or
          month/day). Please double-check the purchase date.
        </p>
      )}
      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <label className="text-sm font-medium text-slate-700 sm:col-span-2">
          Store
          <input
            className={field}
            value={f.store}
            onChange={(e) => set("store", e.target.value)}
          />
        </label>
        <label className="text-sm font-medium text-slate-700">
          Country (2-letter code)
          <input
            className={field}
            maxLength={2}
            value={f.country}
            onChange={(e) => set("country", e.target.value.toUpperCase())}
          />
        </label>
        <label className="text-sm font-medium text-slate-700 sm:col-span-3">
          Purchase date
          <input
            type="date"
            className={field}
            value={f.purchase_date}
            onChange={(e) => set("purchase_date", e.target.value)}
          />
        </label>
      </div>
      {f.items.length > 0 && (
        <ul className="mt-4 divide-y divide-slate-100 rounded-lg border border-slate-200">
          {f.items.map((it, i) => (
            <li
              key={i}
              className="flex items-center justify-between gap-3 px-3 py-2 text-sm"
            >
              <span className="min-w-0 break-words text-slate-800">
                {it.name}{" "}
                <span className="text-slate-500">({it.category})</span>
              </span>
              <button
                className="shrink-0 px-2 py-1 text-slate-500 hover:text-red-600"
                onClick={() =>
                  set(
                    "items",
                    f.items.filter((_, j) => j !== i),
                  )
                }
                aria-label={`Remove ${it.name}`}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}
      {err && (
        <p
          className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700"
          role="alert"
        >
          {err}
        </p>
      )}
      {busy ? (
        <div className="mt-4">
          <Spinner label="Checking the store's official return policy… (this can take 20–40 seconds)" />
        </div>
      ) : (
        <div className="mt-5 flex flex-col gap-2 sm:flex-row sm:gap-3">
          <button
            onClick={save}
            className="w-full rounded-xl bg-blue-600 px-4 py-3 sm:w-auto font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300"
          >
            Check policy &amp; calculate deadline
          </button>
          <button
            onClick={onCancel}
            className="w-full rounded-xl px-4 py-3 text-slate-700 hover:bg-slate-100 sm:w-auto"
          >
            Cancel
          </button>
        </div>
      )}
    </section>
  );
}

function PolicyEditor({ p, onSave, onCancel, busy, err }) {
  const [days, setDays] = useState(p.default_days ?? "");
  const [cond, setCond] = useState(p.conditions || "");
  const [noLimit, setNoLimit] = useState(!!p.no_time_limit);
  const [ex, setEx] = useState(
    (p.exceptions || []).map((e) => ({
      match: (e.match || []).join(", "),
      days: e.days ?? "",
      note: e.note || "",
    })),
  );
  const upd = (i, k, v) =>
    setEx((l) => l.map((e, j) => (j === i ? { ...e, [k]: v } : e)));
  const inp =
    "block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-2 py-2 text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200";
  const submit = () =>
    onSave({
      default_days: days === "" ? null : Number(days),
      no_time_limit: noLimit,
      conditions: cond.trim() || null,
      exceptions: ex
        .filter((e) => e.match.trim())
        .map((e) => ({
          match: e.match
            .split(",")
            .map((m) => m.trim())
            .filter(Boolean),
          days: e.days === "" ? null : Number(e.days),
          note: e.note.trim() || null,
        })),
    });

  return (
    <div className="space-y-3 text-sm">
      <p className="text-slate-600">
        Check the store's website or the back of your receipt, then enter the
        policy here. We'll mark it as entered by you.
      </p>
      <label className="block font-medium text-slate-700">
        Standard return window (days)
        <input
          type="number"
          min="0"
          max="730"
          className={`mt-1 ${inp}`}
          value={days}
          onChange={(e) => setDays(e.target.value)}
          placeholder="e.g. 30 (0 = not returnable)"
        />
      </label>
      <label className="flex items-start gap-2 text-slate-700">
        <input
          type="checkbox"
          className="mt-1"
          checked={noLimit}
          onChange={(e) => setNoLimit(e.target.checked)}
        />
        <span>
          No fixed time limit for most items (only the exceptions below have
          deadlines)
        </span>
      </label>
      <div>
        <p className="font-medium text-slate-700">Exceptions by product</p>
        {ex.map((e, i) => (
          <div key={i} className="mt-2 grid grid-cols-6 gap-2">
            <input
              className={`col-span-6 sm:col-span-3 ${inp}`}
              placeholder="electronics, laptop"
              value={e.match}
              onChange={(ev) => upd(i, "match", ev.target.value)}
              aria-label="Category or keywords"
            />
            <input
              type="number"
              min="0"
              className={`col-span-5 sm:col-span-2 ${inp}`}
              placeholder="days"
              value={e.days}
              onChange={(ev) => upd(i, "days", ev.target.value)}
              aria-label="Days"
            />
            <button
              className="col-span-1 text-center text-slate-500 hover:text-red-600"
              onClick={() => setEx((l) => l.filter((_, j) => j !== i))}
              aria-label="Remove exception"
            >
              ✕
            </button>
            <input
              className={`col-span-6 ${inp}`}
              placeholder="Note (optional)"
              value={e.note}
              onChange={(ev) => upd(i, "note", ev.target.value)}
            />
          </div>
        ))}
        <button
          className="mt-2 text-blue-600 hover:underline"
          onClick={() =>
            setEx((l) => [...l, { match: "", days: "", note: "" }])
          }
        >
          + Add exception
        </button>
      </div>
      <label className="block font-medium text-slate-700">
        Conditions (optional)
        <input
          className={`mt-1 ${inp}`}
          value={cond}
          onChange={(e) => setCond(e.target.value)}
          placeholder="e.g. original packaging, receipt required"
        />
      </label>
      {err && (
        <p className="rounded-lg bg-red-50 p-2 text-red-700" role="alert">
          {err}
        </p>
      )}
      <div className="grid grid-cols-2 gap-2 sm:flex">
        <button
          onClick={submit}
          disabled={busy}
          className="rounded-lg bg-blue-600 px-3 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {busy ? "Saving…" : "Save policy"}
        </button>
        <button
          onClick={onCancel}
          className="rounded-lg px-3 py-2 text-slate-700 hover:bg-slate-100"
        >
          Cancel
        </button>
      </div>
    </div>
  );
}

function PolicyPanel({ r, onChanged }) {
  const p = r.policy || {};
  const [editing, setEditing] = useState(
    r.status === "unknown" && p.confidence !== "high",
  );
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const kind =
    p.confidence === "manual"
      ? "manual"
      : p.confidence === "high"
        ? "official"
        : "unverified";
  const tag = {
    official: {
      t: `Official policy · checked ${fmt(p.verified_at)}`,
      c: "bg-emerald-100 text-emerald-800",
    },
    manual: {
      t: "Entered by you · not verified",
      c: "bg-amber-100 text-amber-800",
    },
    unverified: { t: "Not verified", c: "bg-slate-200 text-slate-700" },
  }[kind];

  const run = async (url, opts, done) => {
    setBusy(true);
    setErr("");
    try {
      await api(url, opts);
      done?.();
      onChanged();
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };
  const save = (body) =>
    run(
      `/api/receipts/${r.id}/policy`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      },
      () => setEditing(false),
    );
  const retry = () =>
    run(`/api/receipts/${r.id}/recheck`, { method: "POST" }, () =>
      setEditing(false),
    );

  return (
    <aside className="min-w-0 break-words rounded-xl bg-slate-50 p-3 ring-1 ring-slate-200 sm:p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="font-semibold text-slate-900">
          {r.store} return policy
        </h4>
        <span
          className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${tag.c}`}
        >
          {tag.t}
        </span>
      </div>

      {p.lookup_error && (
        <p className="mt-3 break-words rounded-lg bg-amber-50 p-2 text-sm text-amber-800">
          Automatic lookup failed: {p.lookup_error}
        </p>
      )}

      {p.lookup_note && (
        <p className="mt-3 rounded-lg bg-amber-50 p-2 text-sm text-amber-800">
          {p.lookup_note}
        </p>
      )}
      {!p.source_url && (p.checked_urls || []).length > 0 && (
        <p className="mt-2 break-words text-sm text-slate-600">
          Pages we checked:{" "}
          {p.checked_urls.map((u, i) => (
            <span key={u}>
              {i > 0 && ", "}
              <a
                className="text-blue-600 underline"
                href={u}
                target="_blank"
                rel="noreferrer"
              >
                {new URL(u).hostname}
              </a>
            </span>
          ))}
        </p>
      )}

      {editing ? (
        <div className="mt-3">
          <PolicyEditor
            p={p}
            onSave={save}
            onCancel={() => setEditing(false)}
            busy={busy}
            err={err}
          />
        </div>
      ) : (
        <div className="mt-3 space-y-3 text-sm text-slate-700">
          <p>
            <span className="text-slate-500">Standard window: </span>
            <span className="font-medium text-slate-900">
              {p.default_days === null || p.default_days === undefined
                ? p.no_time_limit
                  ? "no fixed time limit"
                  : "not stated on the page"
                : p.default_days === 0
                  ? "not returnable"
                  : `${plural(p.default_days, "day")} from ${p.counted_from === "delivery" ? "delivery" : "purchase"}`}
            </span>
          </p>
          {(p.exceptions || []).length > 0 && (
            <div>
              <p className="text-slate-500">Exceptions</p>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {p.exceptions.map((e, i) => (
                  <li key={i}>
                    <span className="font-medium">
                      {(e.match || []).join(", ")}
                    </span>
                    :{" "}
                    {e.days === 0
                      ? "not returnable"
                      : e.days
                        ? plural(e.days, "day")
                        : "unclear"}
                    {e.note ? ` – ${e.note}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {p.member_note && (
            <p>
              <span className="text-slate-500">Membership: </span>
              {p.member_note}
            </p>
          )}
          {p.conditions && (
            <p>
              <span className="text-slate-500">Conditions: </span>
              {p.conditions}
            </p>
          )}
          {p.source_url && (
            <p>
              <a
                className="text-blue-600 underline"
                href={p.source_url}
                target="_blank"
                rel="noreferrer"
              >
                Open original policy page
              </a>
            </p>
          )}
          {err && (
            <p className="rounded-lg bg-red-50 p-2 text-red-700" role="alert">
              {err}
            </p>
          )}
          <div className="grid grid-cols-1 gap-2 pt-1 min-[400px]:grid-cols-2 sm:flex sm:flex-wrap">
            <button
              onClick={() => setEditing(true)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-center font-medium hover:bg-slate-100"
            >
              {kind === "official" ? "Edit policy" : "Enter / edit policy"}
            </button>
            {kind !== "official" && (
              <button
                onClick={retry}
                disabled={busy}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-center font-medium hover:bg-slate-100 disabled:opacity-60"
              >
                {busy ? "Checking…" : "Retry official lookup"}
              </button>
            )}
          </div>
        </div>
      )}
    </aside>
  );
}

function Card({ r, onDelete, onChanged, onReport }) {
  const b = badge(r);
  const p = r.policy || {};
  const exceptions = r.items.filter(
    (i) => i.note || (i.days !== null && i.days !== p.default_days),
  );
  return (
    <article className="rounded-2xl bg-white p-4 shadow-sm sm:p-5 ring-1 ring-slate-200">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="break-words text-lg font-semibold text-slate-900">
            {r.store}
          </h3>
          <p className="text-sm text-slate-600">
            Purchased {fmt(r.purchase_date)}
          </p>
        </div>
        <span
          className={`shrink-0 whitespace-nowrap rounded-full px-3 py-1 text-sm font-medium ${b.cls}`}
        >
          {b.text}
        </span>
      </div>

      <div className="mt-4 grid gap-5 md:grid-cols-2">
        <div className="min-w-0">
          {r.status === "ok" ? (
            <dl className="grid grid-cols-1 gap-3 text-sm min-[400px]:grid-cols-2">
              <div>
                <dt className="text-slate-500">Return window</dt>
                <dd className="font-medium text-slate-900">
                  {plural(p.default_days, "day")}
                  {p.counted_from === "delivery" ? " (from delivery)" : ""}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Estimated last day</dt>
                <dd className="font-medium text-slate-900">
                  {fmt(r.deadline)}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
              {r.status === "non_returnable"
                ? "According to this policy, these items are not returnable."
                : r.status === "no_limit"
                  ? "This store's policy sets no fixed return deadline for these items. Conditions may still apply, so check the policy panel."
                  : p.confidence === "high"
                    ? "The policy page doesn't state a return window for these items. Check the original page, or enter the window yourself."
                    : "We couldn't verify this store's policy. Enter it in the policy panel, or retry the lookup."}
            </p>
          )}

          {p.no_time_limit && r.status === "ok" && (
            <p className="mt-3 text-sm text-slate-600">
              Items without an exception below have no fixed time limit.
            </p>
          )}
          {exceptions.length > 0 && (
            <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm">
              <p className="font-medium text-slate-800">
                Product-specific exceptions
              </p>
              <ul className="mt-1 space-y-1 text-slate-700">
                {exceptions.map((i, k) => (
                  <li key={k}>
                    {i.name}:{" "}
                    {i.days === 0
                      ? "not returnable"
                      : i.days
                        ? `${plural(i.days, "day")} (by ${fmt(i.deadline)})`
                        : "unclear"}
                    {i.note ? ` – ${i.note}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <p className="mt-3 text-xs text-slate-500">
            This is an estimated deadline
            {p.confidence === "manual" ? " based on a policy you entered" : ""};
            please confirm with the store before returning.
          </p>

          <div className="mt-4 grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
            {r.deadline && (
              <button
                onClick={() =>
                  downloadFile(
                    `/api/receipts/${r.id}/ics`,
                    `return-${r.id}.ics`,
                  ).catch((e) => alert(e.message))
                }
                className="col-span-2 rounded-lg bg-slate-900 px-3 py-2.5 text-center text-sm font-medium text-white hover:bg-slate-700"
              >
                Add reminder to calendar
              </button>
            )}
            <button
              onClick={() => onReport(r)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-center text-sm text-slate-600 hover:bg-slate-100"
            >
              Report a problem
            </button>
            <button
              onClick={() => onDelete(r.id)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-center text-sm text-slate-600 hover:bg-slate-100"
            >
              Delete
            </button>
          </div>
        </div>

        <PolicyPanel r={r} onChanged={onChanged} />
      </div>
    </article>
  );
}

export default function App() {
  const [list, setList] = useState([]);
  const [scan, setScan] = useState(null);
  const [accepted, setAccepted] = useState(
    () => localStorage.getItem("rg_consent_v1") === "1",
  );
  const [legal, setLegal] = useState(null);
  const [reporting, setReporting] = useState(null);
  const [perm, setPerm] = useState(
    typeof Notification !== "undefined" ? Notification.permission : "denied",
  );

  const load = () =>
    api("/api/receipts")
      .then(setList)
      .catch(() => {});
  useEffect(() => {
    load();
  }, []);

  // Browser notifications at 7, 3, 1 and 0 days left (once per milestone per receipt)
  useEffect(() => {
    if (perm !== "granted") return;
    list.forEach((r) => {
      if (![7, 3, 1, 0].includes(r.days_left)) return;
      const k = `notified:${r.id}:${r.days_left}`;
      if (localStorage.getItem(k)) return;
      localStorage.setItem(k, "1");
      new Notification(`Return window closing – ${r.store}`, {
        body:
          r.days_left === 0
            ? "Today is the last day."
            : `${plural(r.days_left, "day")} left (by ${fmt(r.deadline)}).`,
      });
    });
  }, [list, perm]);

  const remove = async (id) => {
    await api(`/api/receipts/${id}`, { method: "DELETE" });
    load();
  };
  const urgent = list.filter(
    (r) => r.days_left !== null && r.days_left >= 0 && r.days_left <= 7,
  );

  return (
    <div className="mx-auto max-w-4xl break-words px-4 py-6 font-sans text-slate-800 sm:py-8">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-900">ReturnGuard</h1>
        {perm === "default" && (
          <button
            onClick={() => Notification.requestPermission().then(setPerm)}
            className="whitespace-nowrap rounded-lg border border-slate-300 px-3 py-2 text-sm hover:bg-white"
          >
            Turn on notifications
          </button>
        )}
      </header>

      {urgent.length > 0 && (
        <div
          className="mb-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900"
          role="status"
        >
          {plural(urgent.length, "receipt")}{" "}
          {urgent.length === 1 ? "has" : "have"} a return window closing within
          7 days.
        </div>
      )}

      {!accepted && (
        <div
          className="mb-4 rounded-xl bg-blue-50 p-4 text-sm text-blue-900"
          role="region"
          aria-label="Before you start"
        >
          <p className="font-medium">Before you start</p>
          <p className="mt-1">
            ReturnGuard gives <b>estimated</b> return deadlines and can make
            mistakes. Always confirm with the store. Your receipt photo is
            processed by Google Gemini to read it and is not stored by us.
          </p>
          <p className="mt-2">
            <button
              className="underline"
              onClick={() => setLegal("disclaimer")}
            >
              Disclaimer
            </button>
            {" · "}
            <button className="underline" onClick={() => setLegal("privacy")}>
              Privacy
            </button>
            {" · "}
            <button className="underline" onClick={() => setLegal("terms")}>
              Terms
            </button>
          </p>
          <button
            onClick={() => {
              localStorage.setItem("rg_consent_v1", "1");
              setAccepted(true);
            }}
            className="mt-3 w-full rounded-lg bg-blue-600 px-4 py-2.5 font-medium text-white hover:bg-blue-700 sm:w-auto"
          >
            I understand and agree
          </button>
        </div>
      )}

      <div className="space-y-4">
        {scan ? (
          <Review
            scan={scan}
            onCancel={() => setScan(null)}
            onSaved={() => {
              setScan(null);
              load();
            }}
          />
        ) : (
          <Upload onScanned={setScan} disabled={!accepted} />
        )}
        {list.length === 0 && !scan ? (
          <p className="py-10 text-center text-slate-500">
            No receipts yet. Add your first receipt to start tracking return
            deadlines.
          </p>
        ) : (
          list.map((r) => (
            <Card
              key={r.id}
              r={r}
              onDelete={remove}
              onChanged={load}
              onReport={setReporting}
            />
          ))
        )}
      </div>

      <footer className="mt-10 border-t border-slate-200 pt-6 text-xs text-slate-500">
        <p>
          ReturnGuard provides estimates only, not legal advice. Store policies
          change and each store makes the final decision. Always confirm with
          the store before returning an item. Not affiliated with any store.
        </p>
        <div className="mt-3 flex flex-wrap gap-x-5 gap-y-3">
          <button className="underline" onClick={() => setLegal("disclaimer")}>
            Disclaimer
          </button>
          <button className="underline" onClick={() => setLegal("terms")}>
            Terms
          </button>
          <button className="underline" onClick={() => setLegal("privacy")}>
            Privacy
          </button>
          <button className="underline" onClick={() => setReporting({})}>
            Report a problem
          </button>
          <button
            className="underline"
            onClick={() =>
              downloadFile("/api/me/export", "returnguard-data.json").catch(
                (e) => alert(e.message),
              )
            }
          >
            Export my data
          </button>
          <button
            className="underline"
            onClick={async () => {
              if (
                !window.confirm(
                  "Delete all your receipts and reports? This cannot be undone.",
                )
              )
                return;
              await api("/api/me", { method: "DELETE" });
              localStorage.clear();
              window.location.reload();
            }}
          >
            Delete my data
          </button>
        </div>
      </footer>

      {legal && <LegalModal kind={legal} onClose={() => setLegal(null)} />}
      {reporting && (
        <ReportModal
          receipt={reporting.id ? reporting : null}
          onClose={() => setReporting(null)}
        />
      )}
    </div>
  );
}
