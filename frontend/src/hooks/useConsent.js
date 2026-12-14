import { useCallback, useState } from "react";

const CONSENT_STORAGE_KEY = "rg_consent_v1";

/**
 * Tracks whether the user has acknowledged the first-visit disclaimer & privacy notice.
 */
export function useConsent() {
  const [accepted, setAccepted] = useState(() => localStorage.getItem(CONSENT_STORAGE_KEY) === "1");

  const acceptConsent = useCallback(() => {
    localStorage.setItem(CONSENT_STORAGE_KEY, "1");
    setAccepted(true);
  }, []);

  return { accepted, acceptConsent };
}
