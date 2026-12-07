from collections import Counter
from pathlib import Path
import json
import sqlite3

BASE_DIR = Path(__file__).parent
DB_FILE = BASE_DIR / "data" / "invoices.db"


def get_columns(cursor: sqlite3.Cursor) -> set[str]:
    return {row[1] for row in cursor.execute("PRAGMA table_info(invoice_reconciliations)").fetchall()}


def main() -> None:
    if not DB_FILE.exists():
        print("No invoices.db found. Run run_all.py first.")
        return

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cols = get_columns(cursor)

    note_expr = "review_note" if "review_note" in cols else "NULL"
    reviewed_expr = "reviewed_at" if "reviewed_at" in cols else "NULL"

    rows = cursor.execute(f"""
        SELECT invoice_number, vendor, po_number, stated_total, status, issues_count, issues_json, {note_expr}, {reviewed_expr}
        FROM invoice_reconciliations
        ORDER BY invoice_number ASC
    """).fetchall()
    conn.close()

    if not rows:
        print("Database table is empty.")
        return

    status_counts = Counter()

    print("\n=== INVOICE RECONCILIATION SUMMARY ===")
    for inv_num, vendor, po_num, total, status, issues_count, issues_json, review_note, reviewed_at in rows:
        status_counts[status] += 1
        print(f"\nInvoice : {inv_num} | Vendor: {vendor} | PO: {po_num or 'None'} | Total: {total:.2f}")
        print(f"Status  : {status} | Issues: {issues_count}")

        if reviewed_at:
            print(f"Reviewed: {reviewed_at}")
        if review_note:
            print(f"Note    : {review_note}")

        issues = json.loads(issues_json or "[]")
        for issue in issues:
            print(f"  - {issue}")

    print("\n--- Status Counts ---")
    for state, count in sorted(status_counts.items()):
        print(f"{state}: {count}")


if __name__ == "__main__":
    main()