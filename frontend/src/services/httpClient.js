/**
 * Low-level HTTP transport and anonymous per-browser client ID management.
 */

const CLIENT_ID_STORAGE_KEY = "rg_client_id";

export function getClientId() {
  let id = localStorage.getItem(CLIENT_ID_STORAGE_KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(CLIENT_ID_STORAGE_KEY, id);
  }
  return id;
}

async function rawRequest(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      ...(options.headers || {}),
      "X-Client-Id": getClientId(),
    },
  });
  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    const message =
      typeof errorPayload.detail === "string"
        ? errorPayload.detail
        : "Something went wrong. Please try again.";
    throw new Error(message);
  }
  return response;
}

export async function requestJson(url, options = {}) {
  const response = await rawRequest(url, options);
  return response.json();
}

export async function postJson(url, body) {
  return requestJson(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function putJson(url, body) {
  return requestJson(url, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

// Files cannot use plain <a href> because the backend requires the X-Client-Id header.
export async function downloadAuthenticatedFile(url, filename) {
  const blob = await (await rawRequest(url)).blob();
  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(objectUrl);
}
