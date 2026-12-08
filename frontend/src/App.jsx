import { useEffect, useRef, useState } from "react";

const fmt = (iso) => (iso ? new Date(iso + "T00:00:00").toLocaleDateString("vi-VN") : "—");
const api = async (url, opts) => {
  const res = await fetch(url, opts);
  if (!res.ok) {
    const e = await res.json().catch(() => ({}));
    throw new Error(typeof e.detail === "string" ? e.detail : "Có lỗi xảy ra, thử lại sau.");
  }
  return res.json();
};

function badge(r) {
  if (r.days_left === null) return { text: "Chưa xác định", cls: "bg-slate-100 text-slate-700" };
  if (r.days_left < 0) return { text: "Đã hết hạn", cls: "bg-red-100 text-red-700" };
  if (r.days_left === 0) return { text: "Hạn là hôm nay", cls: "bg-red-100 text-red-700" };
  if (r.days_left <= 7) return { text: `Còn ${r.days_left} ngày`, cls: "bg-amber-100 text-amber-800" };
  return { text: `Còn ${r.days_left} ngày`, cls: "bg-emerald-100 text-emerald-800" };
}

function Spinner({ label }) {
  return (
    <div className="flex items-center gap-3 text-slate-600" role="status">
      <div className="h-5 w-5 animate-spin rounded-full border-2 border-slate-300 border-t-blue-600" />
      {label}
    </div>
  );
}

function Upload({ onScanned }) {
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
    <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold text-slate-900">Thêm hóa đơn</h2>
      <p className="mt-1 text-sm text-slate-600">Chụp hoặc chọn ảnh hóa đơn. Chúng tôi đọc ngày mua và cửa hàng cho bạn.</p>
      <input ref={input} type="file" accept="image/*" capture="environment" className="hidden"
             onChange={(e) => pick(e.target.files[0])} />
      <button onClick={() => input.current.click()} disabled={busy}
              className="mt-4 w-full rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300 disabled:opacity-60 sm:w-auto">
        Chụp / tải ảnh hóa đơn
      </button>
      {busy && <div className="mt-4"><Spinner label="Đang đọc hóa đơn…" /></div>}
      {err && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">{err}</p>}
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
  const field = "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-200";

  const save = async () => {
    if (!f.store || !f.purchase_date) return setErr("Hãy nhập tên cửa hàng và ngày mua.");
    setBusy(true);
    setErr("");
    try {
      onSaved(await api("/api/receipts", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(f),
      }));
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold text-slate-900">Kiểm tra thông tin đã đọc</h2>
      <p className="mt-1 text-sm text-slate-600">Sửa lại nếu có chỗ chưa đúng trước khi tra chính sách.</p>
      {scan.date_ambiguous && (
        <p className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          Ngày trên hóa đơn có thể hiểu theo hai cách (ngày/tháng hoặc tháng/ngày). Hãy kiểm tra kỹ ngày mua.
        </p>
      )}
      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <label className="text-sm font-medium text-slate-700 sm:col-span-2">Cửa hàng
          <input className={field} value={f.store} onChange={(e) => set("store", e.target.value)} />
        </label>
        <label className="text-sm font-medium text-slate-700">Quốc gia (mã 2 chữ)
          <input className={field} maxLength={2} value={f.country}
                 onChange={(e) => set("country", e.target.value.toUpperCase())} />
        </label>
        <label className="text-sm font-medium text-slate-700 sm:col-span-3">Ngày mua
          <input type="date" className={field} value={f.purchase_date}
                 onChange={(e) => set("purchase_date", e.target.value)} />
        </label>
      </div>
      {f.items.length > 0 && (
        <ul className="mt-4 divide-y divide-slate-100 rounded-lg border border-slate-200">
          {f.items.map((it, i) => (
            <li key={i} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
              <span className="text-slate-800">{it.name} <span className="text-slate-500">({it.category})</span></span>
              <button className="text-slate-500 hover:text-red-600"
                      onClick={() => set("items", f.items.filter((_, j) => j !== i))}
                      aria-label={`Xóa ${it.name}`}>Xóa</button>
            </li>
          ))}
        </ul>
      )}
      {err && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">{err}</p>}
      {busy ? (
        <div className="mt-4"><Spinner label="Đang tra chính sách chính thức của cửa hàng… (có thể mất 20–40 giây)" /></div>
      ) : (
        <div className="mt-5 flex gap-3">
          <button onClick={save} className="rounded-xl bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-300">
            Tra chính sách và tính hạn
          </button>
          <button onClick={onCancel} className="rounded-xl px-4 py-3 text-slate-700 hover:bg-slate-100">Hủy</button>
        </div>
      )}
    </section>
  );
}

function Card({ r, onDelete }) {
  const b = badge(r);
  const p = r.policy || {};
  const exceptions = r.items.filter((i) => i.note || (i.days !== null && i.days !== p.default_days));
  return (
    <article className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">{r.store}</h3>
          <p className="text-sm text-slate-600">Mua ngày {fmt(r.purchase_date)}</p>
        </div>
        <span className={`rounded-full px-3 py-1 text-sm font-medium ${b.cls}`}>{b.text}</span>
      </div>

      {r.status === "ok" ? (
        <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
          <div><dt className="text-slate-500">Thời hạn theo chính sách</dt>
            <dd className="font-medium text-slate-900">{p.default_days} ngày{p.counted_from === "delivery" ? " (tính từ ngày giao)" : ""}</dd></div>
          <div><dt className="text-slate-500">Ngày cuối dự kiến</dt>
            <dd className="font-medium text-slate-900">{fmt(r.deadline)}</dd></div>
        </dl>
      ) : (
        <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          {r.status === "non_returnable"
            ? "Theo chính sách tìm được, mặt hàng này không được đổi trả."
            : "Chưa tìm được chính sách chính thức đáng tin. Hãy hỏi trực tiếp cửa hàng."}
        </p>
      )}

      {exceptions.length > 0 && (
        <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm">
          <p className="font-medium text-slate-800">Ngoại lệ theo sản phẩm</p>
          <ul className="mt-1 space-y-1 text-slate-700">
            {exceptions.map((i, k) => (
              <li key={k}>{i.name}: {i.days === 0 ? "không đổi trả" : i.days ? `${i.days} ngày (hạn ${fmt(i.deadline)})` : "chưa rõ"}{i.note ? ` – ${i.note}` : ""}</li>
            ))}
          </ul>
        </div>
      )}
      {p.member_note && <p className="mt-3 text-sm text-slate-600">Thành viên: {p.member_note}</p>}
      {p.conditions && <p className="mt-1 text-sm text-slate-600">Điều kiện: {p.conditions}</p>}

      <p className="mt-3 text-xs text-slate-500">
        Kiểm tra ngày {fmt(p.verified_at)}
        {p.confidence === "low" && " · độ tin cậy thấp"}
        {p.source_url && <> · <a className="text-blue-600 underline" href={p.source_url} target="_blank" rel="noreferrer">Xem chính sách gốc</a></>}
        . Đây là hạn dự kiến, hãy xác nhận với cửa hàng trước khi đi trả.
      </p>

      <div className="mt-4 flex gap-2">
        {r.deadline && (
          <a href={`/api/receipts/${r.id}/ics`} className="rounded-lg bg-slate-900 px-3 py-2 text-sm font-medium text-white hover:bg-slate-700">
            Thêm nhắc vào lịch
          </a>
        )}
        <button onClick={() => onDelete(r.id)} className="rounded-lg px-3 py-2 text-sm text-slate-600 hover:bg-slate-100">Xóa</button>
      </div>
    </article>
  );
}

export default function App() {
  const [list, setList] = useState([]);
  const [scan, setScan] = useState(null);
  const [perm, setPerm] = useState(typeof Notification !== "undefined" ? Notification.permission : "denied");

  const load = () => api("/api/receipts").then(setList).catch(() => {});
  useEffect(() => { load(); }, []);

  // Thông báo trình duyệt khi còn 7, 3, 1 hoặc 0 ngày (mỗi mốc 1 lần mỗi hóa đơn)
  useEffect(() => {
    if (perm !== "granted") return;
    list.forEach((r) => {
      if (![7, 3, 1, 0].includes(r.days_left)) return;
      const k = `notified:${r.id}:${r.days_left}`;
      if (localStorage.getItem(k)) return;
      localStorage.setItem(k, "1");
      new Notification(`Sắp hết hạn trả hàng – ${r.store}`, {
        body: r.days_left === 0 ? "Hôm nay là ngày cuối." : `Còn ${r.days_left} ngày (hạn ${fmt(r.deadline)}).`,
      });
    });
  }, [list, perm]);

  const remove = async (id) => { await api(`/api/receipts/${id}`, { method: "DELETE" }); load(); };
  const urgent = list.filter((r) => r.days_left !== null && r.days_left >= 0 && r.days_left <= 7);

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 font-sans text-slate-800">
      <header className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">ReturnGuard</h1>
        {perm === "default" && (
          <button onClick={() => Notification.requestPermission().then(setPerm)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm hover:bg-white">Bật thông báo</button>
        )}
      </header>

      {urgent.length > 0 && (
        <div className="mb-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900" role="status">
          {urgent.length} hóa đơn sắp hết hạn trả hàng trong 7 ngày tới.
        </div>
      )}

      <div className="space-y-4">
        {scan ? (
          <Review scan={scan} onCancel={() => setScan(null)} onSaved={() => { setScan(null); load(); }} />
        ) : (
          <Upload onScanned={setScan} />
        )}
        {list.length === 0 && !scan ? (
          <p className="py-10 text-center text-slate-500">Chưa có hóa đơn nào. Thêm hóa đơn đầu tiên để bắt đầu theo dõi hạn đổi trả.</p>
        ) : (
          list.map((r) => <Card key={r.id} r={r} onDelete={remove} />)
        )}
      </div>
    </div>
  );
}
