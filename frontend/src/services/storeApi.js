/**
 * Public read-only API calls for curated store return-policy guides.
 */

export async function fetchStoreGuides() {
  const response = await fetch("/api/stores");
  if (!response.ok) {
    throw new Error("Could not load store return policies.");
  }
  return response.json();
}

export async function fetchStoreGuide(slug) {
  const response = await fetch(`/api/stores/${encodeURIComponent(slug)}`);
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error("Could not load this store's return policy.");
  }
  return response.json();
}
