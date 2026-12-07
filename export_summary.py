from pathlib import Path
import csv
import json
import sqlite3

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

DB_FILE = DATA_DIR / "invoices.db"
CSV_FILE = OUTPUT_DIR / "reconciliation_summary.csv"


def get_columns(cursor: sqlite3.Cursor) -> set[str]:
    return {row[1] for row in cursor.execute("PRAGMA table_info(invoice_reconciliations)").fetchall()}


def main() -> None:
    if not DB_FILE.exists():
        print("No invoices.db found. Run save_to_db.py or run_all.py first.")
        return

    OUTPUT_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cols = get_columns(cursor)

    note_expr = "review_note" if "review_note" in cols else "''"
    reviewed_expr = "reviewed_at" if "reviewed_at" in cols else "''"

    rows = cursor.execute(f"""
        SELECT
            invoice_number,
            source_file,
            vendor,
            po_number,
            po_match_status,
            computed_subtotal,
            stated_subtotal,
            computed_total,
            stated_total,
            issues_count,
            issues_json,
            status,
            {reviewed_expr},
            {note_expr}
        FROM invoice_reconciliations
        ORDER BY invoice_number ASC
    """).fetchall()
    conn.close()

    fieldnames = [
        "invoice_number",
        "source_file",
        "vendor",
        "po_number",
        "po_match_status",
        "computed_subtotal",
        "stated_subtotal",
        "computed_total",
        "stated_total",
        "issues_count",
        "issues",
        "status",
        "reviewed_at",
        "review_note",
    ]

    with CSV_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            issues_list = json.loads(row[10] or "[]")
            writer.writerow({
                "invoice_number": row[0],
                "source_file": row[1],
                "vendor": row[2],
                "po_number": row[3] or "",
                "po_match_status": row[4] or "",
                "computed_subtotal": f"{float(row[5] or 0):.2f}",
                "stated_subtotal": f"{float(row[6] or 0):.2f}",
                "computed_total": f"{float(row[7] or 0):.2f}",
                "stated_total": f"{float(row[8] or 0):.2f}",
                "issues_count": row[9] or 0,
                "issues": " | ".join(issues_list),
                "status": row[11] or "",
                "reviewed_at": row[12] or "",
                "review_note": row[13] or "",
            })

    print(f"Exported CSV summary ({len(rows)} rows) to: {CSV_FILE}")


if __name__ == "__main__":
    main()