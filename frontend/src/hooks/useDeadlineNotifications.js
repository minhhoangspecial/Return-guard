import { useCallback, useEffect, useState } from "react";
import { formatDate, pluralize } from "../utils/format.js";

const NOTIFICATION_MILESTONES = [7, 3, 1, 0];

function readInitialPermission() {
  return typeof Notification !== "undefined" ? Notification.permission : "denied";
}

/**
 * Handles browser notification permissions and fires one-time reminders at 7, 3, 1, and 0 days left.
 */
export function useDeadlineNotifications(receipts) {
  const [permission, setPermission] = useState(readInitialPermission);

  const requestPermission = useCallback(() => {
    if (typeof Notification === "undefined") return;
    Notification.requestPermission().then(setPermission);
  }, []);

  useEffect(() => {
    if (permission !== "granted") return;
    receipts.forEach((receipt) => {
      if (!NOTIFICATION_MILESTONES.includes(receipt.days_left)) return;
      const storageKey = `notified:${receipt.id}:${receipt.days_left}`;
      if (localStorage.getItem(storageKey)) return;
      localStorage.setItem(storageKey, "1");
      new Notification(`Return window closing – ${receipt.store}`, {
        body:
          receipt.days_left === 0
            ? "Today is the last day."
            : `${pluralize(receipt.days_left, "day")} left (by ${formatDate(receipt.deadline)}).`,
      });
    });
  }, [receipts, permission]);

  return { permission, requestPermission };
}
