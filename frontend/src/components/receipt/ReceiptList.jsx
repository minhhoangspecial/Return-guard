import { ReceiptCard } from "./ReceiptCard.jsx";

export function ReceiptList({ receipts, isReviewingScan, onDelete, onChanged, onReport }) {
  if (receipts.length === 0 && !isReviewingScan) {
    return (
      <p className="py-10 text-center text-slate-500">
        No receipts yet. Add your first receipt to start tracking return deadlines.
      </p>
    );
  }
  return receipts.map((receipt) => (
    <ReceiptCard
      key={receipt.id}
      receipt={receipt}
      onDelete={onDelete}
      onChanged={onChanged}
      onReport={onReport}
    />
  ));
}
