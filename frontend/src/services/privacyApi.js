import { downloadAuthenticatedFile, requestJson } from "./httpClient.js";

export function exportMyData() {
  return downloadAuthenticatedFile("/api/me/export", "doreturn-data.json");
}

export function deleteMyData() {
  return requestJson("/api/me", { method: "DELETE" });
}
