from datetime import datetime, timezone
from pathlib import Path
import json
import sqlite3
import sys

BASE_DIR = Path(__file__).parent
DB_FILE = BASE_DIR / "data" / "invoices.db"

ALLOWED_DECISIONS = {"approved", "rejected", "draft_needs_review"}


def ensure_review_columns(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    existing_cols = {
        row[1] for row in cursor.execute("PRAGMA table_info(invoice_reconciliations)").fetchall()
    }
    if "review_note" not in existing_cols:
        cursor.execute("ALTER TABLE invoice_reconciliations ADD COLUMN review_note TEXT")
    if "reviewed_at" not in existing_cols:
        cursor.execute("ALTER TABLE invoice_reconciliations ADD COLUMN reviewed_at TEXT")
    conn.commit()


def main() -> None:
    if not DB_FILE.exists():
        print("No invoices.db found. Run run_all.py first.")
        return

    if len(sys.argv) < 3:
        print("Usage: python review_invoice.py <INVOICE_NUMBER> <approved|rejected|draft_needs_review> [\"note\"]")
        print("Example: python review_invoice.py INV-1005 approved \"Verified against PO-502\"")
        return

    inv_number = sys.argv[1].strip()
    decision = sys.argv[2].strip().lower()
    note = sys.argv[3].strip() if len(sys.argv) >= 4 else ""

    if decision not in ALLOWED_DECISIONS:
        print(f"Invalid decision '{decision}'. Choose one of: {', '.join(sorted(ALLOWED_DECISIONS))}")
        return

    conn = sqlite3.connect(DB_FILE)
    ensure_review_columns(conn)
    cursor = conn.cursor()

    row = cursor.execute(
        "SELECT invoice_number, status, issues_count, issues_json FROM invoice_reconciliations WHERE invoice_number = ?",
        (inv_number,),
    ).fetchone()

    if not row:
        print(f"Invoice '{inv_number}' not found in invoices.db.")
        conn.close()
        return

    _, current_status, issues_count, issues_json = row
    issues = json.loads(issues_json or "[]")

    # Guardrail: prevent approving an invoice that still has flagged issues unless explicitly forced.
    if decision == "approved" and issues_count > 0:
        print(f"BLOCKED: '{inv_number}' still has {issues_count} issue(s) ({current_status}):")
        for item in issues:
            print(f"  - {item}")
        print("Resolve issues or use 'rejected' / 'draft_needs_review' instead.")
        conn.close()
        return

    reviewed_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    cursor.execute(
        """
        UPDATE invoice_reconciliations
        SET status = ?, review_note = ?, reviewed_at = ?
        WHERE invoice_number = ?
        """,
        (decision, note, reviewed_at, inv_number),
    )
    conn.commit()
    conn.close()

    print(f"Updated {inv_number}: '{current_status}' -> '{decision}' (at {reviewed_at})")
    if note:
        print(f"Note: {note}")


if __name__ == "__main__":
    main()