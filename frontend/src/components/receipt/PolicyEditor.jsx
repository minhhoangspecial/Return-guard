import { useState } from "react";

const INPUT_CLASS =
  "block w-full min-w-0 rounded-lg border border-slate-300 bg-white px-2 py-2 text-base focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200";

function toEditableExceptions(exceptions = []) {
  return exceptions.map((entry) => ({
    match: (entry.match || []).join(", "),
    days: entry.days ?? "",
    note: entry.note || "",
  }));
}

function serializePolicyForm({ days, noLimit, conditions, exceptions }) {
  return {
    default_days: days === "" ? null : Number(days),
    no_time_limit: noLimit,
    conditions: conditions.trim() || null,
    exceptions: exceptions
      .filter((entry) => entry.match.trim())
      .map((entry) => ({
        match: entry.match.split(",").map((keyword) => keyword.trim()).filter(Boolean),
        days: entry.days === "" ? null : Number(entry.days),
        note: entry.note.trim() || null,
      })),
  };
}

export function PolicyEditor({ policy, onSave, onCancel, busy, error }) {
  const [days, setDays] = useState(policy.default_days ?? "");
  const [conditions, setConditions] = useState(policy.conditions || "");
  const [noLimit, setNoLimit] = useState(!!policy.no_time_limit);
  const [exceptions, setExceptions] = useState(() => toEditableExceptions(policy.exceptions));

  const updateException = (index, field, value) => {
    setExceptions((list) =>
      list.map((entry, idx) => (idx === index ? { ...entry, [field]: value } : entry))
    );
  };

  const removeException = (index) => {
    setExceptions((list) => list.filter((_, idx) => idx !== index));
  };

  const addException = () => {
    setExceptions((list) => [...list, { match: "", days: "", note: "" }]);
  };

  const handleSubmit = () => {
    onSave(serializePolicyForm({ days, noLimit, conditions, exceptions }));
  };

  return (
    <div className="space-y-3 text-sm">
      <p className="text-slate-600">
        Check the store's website or the back of your receipt, then enter the policy here. We'll mark it as entered by you.
      </p>

      <label className="block font-medium text-slate-700">
        Standard return window (days)
        <input
          type="number"
          min="0"
          max="730"
          className={`mt-1 ${INPUT_CLASS}`}
          value={days}
          onChange={(event) => setDays(event.target.value)}
          placeholder="e.g. 30 (0 = not returnable)"
        />
      </label>

      <label className="flex items-start gap-2 text-slate-700">
        <input
          type="checkbox"
          className="mt-1"
          checked={noLimit}
          onChange={(event) => setNoLimit(event.target.checked)}
        />
        <span>No fixed time limit for most items (only the exceptions below have deadlines)</span>
      </label>

      <div>
        <p className="font-medium text-slate-700">Exceptions by product</p>
        {exceptions.map((entry, index) => (
          <div key={index} className="mt-2 grid grid-cols-6 gap-2">
            <input
              className={`col-span-6 sm:col-span-3 ${INPUT_CLASS}`}
              placeholder="electronics, laptop"
              value={entry.match}
              onChange={(event) => updateException(index, "match", event.target.value)}
              aria-label="Category or keywords"
            />
            <input
              type="number"
              min="0"
              className={`col-span-5 sm:col-span-2 ${INPUT_CLASS}`}
              placeholder="days"
              value={entry.days}
              onChange={(event) => updateException(index, "days", event.target.value)}
              aria-label="Days"
            />
            <button
              className="col-span-1 text-center text-slate-500 hover:text-red-600"
              onClick={() => removeException(index)}
              aria-label="Remove exception"
            >
              ✕
            </button>
            <input
              className={`col-span-6 ${INPUT_CLASS}`}
              placeholder="Note (optional)"
              value={entry.note}
              onChange={(event) => updateException(index, "note", event.target.value)}
            />
          </div>
        ))}
        <button className="mt-2 text-blue-600 hover:underline" onClick={addException}>
          + Add exception
        </button>
      </div>

      <label className="block font-medium text-slate-700">
        Conditions (optional)
        <input
          className={`mt-1 ${INPUT_CLASS}`}
          value={conditions}
          onChange={(event) => setConditions(event.target.value)}
          placeholder="e.g. original packaging, receipt required"
        />
      </label>

      {error && (
        <p className="rounded-lg bg-red-50 p-2 text-red-700" role="alert">
          {error}
        </p>
      )}

      <div className="grid grid-cols-2 gap-2 sm:flex">
        <button
          onClick={handleSubmit}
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
