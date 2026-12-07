from pathlib import Path
import json
import sqlite3

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

DATA_DIR.mkdir(exist_ok=True)
DB_FILE = DATA_DIR / "invoices.db"
REPORT_FILE = OUTPUT_DIR / "reconciliation_report.json"


def init_db(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoice_reconciliations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT,
            invoice_number TEXT UNIQUE,
            vendor TEXT,
            po_number TEXT,
            po_match_status TEXT,
            computed_subtotal REAL,
            stated_subtotal REAL,
            computed_total REAL,
            stated_total REAL,
            issues_count INTEGER,
            issues_json TEXT,
            status TEXT,
            review_note TEXT,
            reviewed_at TEXT
        )
    """)
    conn.commit()


def main() -> None:
    if not REPORT_FILE.exists():
        print("No reconciliation_report.json found. Run reconcile_invoices.py first.")
        return

    records = json.loads(REPORT_FILE.read_text(encoding="utf-8"))
    conn = sqlite3.connect(DB_FILE)
    init_db(conn)
    cursor = conn.cursor()

    for rec in records:
        inv_number = rec.get("invoice_number")
        issues_list = rec.get("issues", [])
        incoming_status = rec.get("status")

        existing = cursor.execute(
            "SELECT status FROM invoice_reconciliations WHERE invoice_number = ?",
            (inv_number,),
        ).fetchone()

        # Finalized human decisions ('approved' or 'rejected') stay protected on re-runs.
        final_status = (
            existing[0]
            if existing and existing[0] in {"approved", "rejected"}
            else incoming_status
        )

        cursor.execute("""
            INSERT INTO invoice_reconciliations (
                source_file,
                invoice_number,
                vendor,
                po_number,
                po_match_status,
                computed_subtotal,
                stated_subtotal,
                computed_total,
                stated_total,
                issues_count,
                issues_json,
                status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(invoice_number) DO UPDATE SET
                source_file = excluded.source_file,
                vendor = excluded.vendor,
                po_number = excluded.po_number,
                po_match_status = excluded.po_match_status,
                computed_subtotal = excluded.computed_subtotal,
                stated_subtotal = excluded.stated_subtotal,
                computed_total = excluded.computed_total,
                stated_total = excluded.stated_total,
                issues_count = excluded.issues_count,
                issues_json = excluded.issues_json,
                status = ?
        """, (
            rec.get("source_file"),
            inv_number,
            rec.get("vendor"),
            rec.get("po_number"),
            rec.get("po_match_status"),
            rec.get("computed_subtotal"),
            rec.get("stated_subtotal"),
            rec.get("computed_total"),
            rec.get("stated_total"),
            len(issues_list),
            json.dumps(issues_list),
            final_status,
            final_status,
        ))

    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM invoice_reconciliations")
    total_rows = cursor.fetchone()[0]
    conn.close()

    print(f"Saved/updated {len(records)} invoice(s) in '{DB_FILE.name}' (total rows in table: {total_rows}).")


if __name__ == "__main__":
    main()