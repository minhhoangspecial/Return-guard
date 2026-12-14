"""Prompt template for extracting structured fields from a receipt image."""

RECEIPT_SCAN_PROMPT = """Read this receipt image. Return JSON only, no explanation, in this shape:
{"store": "store name as printed on the receipt, or null",
 "country": "ISO 2-letter country code inferred from address/currency/language, or null",
 "purchase_date": "YYYY-MM-DD or null",
 "date_ambiguous": true if the date could be read as both dd/mm and mm/dd,
 "total": number or null, "currency": "USD/CAD/EUR/... or null",
 "items": [{"name": "...", "category": "electronics|appliance|clothing|grocery|software|furniture|beauty|other"}]}
Do not guess: if a field cannot be read, use null. The purchase date is the transaction date,
not a reprint date or a card expiry date. Use the country to decide date order when possible.
Ignore and never output personal data such as names, card numbers, phone numbers or loyalty IDs."""
