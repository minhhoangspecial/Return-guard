import { useCallback, useEffect, useState } from "react";
import { deleteReceipt, fetchReceipts } from "../services/receiptApi.js";

/**
 * Manages the user's tracked receipts list, loading, reloading, and deletion.
 */
export function useReceipts() {
  const [receipts, setReceipts] = useState([]);

  const reloadReceipts = useCallback(() => {
    return fetchReceipts()
      .then(setReceipts)
      .catch(() => {});
  }, []);

  useEffect(() => {
    reloadReceipts();
  }, [reloadReceipts]);

  const removeReceipt = useCallback(
    async (receiptId) => {
      await deleteReceipt(receiptId);
      await reloadReceipts();
    },
    [reloadReceipts]
  );

  const urgentReceipts = receipts.filter(
    (receipt) => receipt.days_left !== null && receipt.days_left >= 0 && receipt.days_left <= 7
  );

  return { receipts, urgentReceipts, reloadReceipts, removeReceipt };
}
