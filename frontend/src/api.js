// Anonymous per-browser ID: a random UUID kept in localStorage and sent with every request.
// It keeps one visitor's receipts separate from another's. It is NOT a login or password.
const KEY = "rg_client_id";

export function clientId() {
  let id = localStorage.getItem(KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(KEY, id);
  }
  return id;
}

async function request(url, opts = {}) {
  const res = await fetch(url, { ...opts, headers: { ...(opts.headers || {}), "X-Client-Id": clientId() } });
  if (!res.ok) {
    const e = await res.json().catch(() => ({}));
    throw new Error(typeof e.detail === "string" ? e.detail : "Something went wrong. Please try again.");
  }
  return res;
}

export const api = async (url, opts) => (await request(url, opts)).json();

// Files can't be fetched with a plain <a href> because the request needs the X-Client-Id header.
export async function downloadFile(url, filename) {
  const blob = await (await request(url)).blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}
