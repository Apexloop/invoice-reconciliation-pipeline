# Automated Document-to-System & Invoice Reconciliation Pipeline

A review-first Python pipeline that ingests vendor invoices (`.json`, `.txt`, `.pdf`), prevents duplicate processing, validates line-item math and purchase order (PO) alignment, persists human review decisions in SQLite, and exports CSV/JSON reports.

## Why "Review-First"?
Financial discrepancies and overcharges are costly when automated systems blindly approve bills. This pipeline:
- Flags math mismatches, vendor mismatches, and PO discrepancies as `draft_needs_review`.
- Marks clean invoices as `draft_ready_for_review` instead of auto-approving them.
- Requires an explicit human `approved` or `rejected` decision (with review notes and UTC timestamps) and protects finalized decisions from being overwritten when the pipeline re-runs.

## Project Structure
```text
invoice-pipeline/
├── data/
│   └── purchased_orders.json   # Approved purchase orders (reference data)
├── incoming/                   # Drop new invoice files here (.json, .txt, .pdf)
├── outputs/                    # Generated reports (reconciliation_report.json, reconciliation_summary.csv)
├── process_invoice.py          # Ingestion, deduplication & field extraction
├── reconcile_invoices.py       # Math & PO reconciliation checks
├── export_summary.py           # Exports CSV report from SQLite + review metadata
├── save_to_db.py               # Upserts results into SQLite while preserving human reviews
├── show_summary.py             # Prints formatted terminal summary & status counts
├── review_invoice.py           # CLI for approving/rejecting invoices with notes
├── run_all.py                  # Runs the end-to-end pipeline stages in order
├── .gitignore
└── README.md