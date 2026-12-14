import { postJson } from "./httpClient.js";

export function lookupStorePolicy(store, country) {
  return postJson("/api/policy/lookup", { store, country });
}
