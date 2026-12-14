import { postJson } from "./httpClient.js";

export function submitProblemReport(payload) {
  return postJson("/api/reports", payload);
}
