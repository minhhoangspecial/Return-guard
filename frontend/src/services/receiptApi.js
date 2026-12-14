import {
  downloadAuthenticatedFile,
  postJson,
  putJson,
  requestJson,
} from "./httpClient.js";

/**
 * API operations for scanning, creating, listing, updating, and exporting receipts.
 */

export function scanReceiptPhoto(file) {
  const formData = new FormData();
  formData.append("file", file);
  return requestJson("/api/scan", { method: "POST", body: formData });
}

export function fetchReceipts() {
  return requestJson("/api/receipts");
}

export function createReceipt(payload) {
  return postJson("/api/receipts", payload);
}

export function updateReceiptPolicy(receiptId, policyPayload) {
  return putJson(`/api/receipts/${receiptId}/policy`, policyPayload);
}

export function recheckReceiptPolicy(receiptId) {
  return requestJson(`/api/receipts/${receiptId}/recheck`, { method: "POST" });
}

export function deleteReceipt(receiptId) {
  return requestJson(`/api/receipts/${receiptId}`, { method: "DELETE" });
}

export function downloadReceiptCalendar(receiptId) {
  return downloadAuthenticatedFile(`/api/receipts/${receiptId}/ics`, `return-${receiptId}.ics`);
}
