from pathlib import Path
import json

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

for candidate_name in ("purchased_orders.json", "purchase_orders.json", "purchase order.json"):
    candidate_path = DATA_DIR / candidate_name
    if candidate_path.exists():
        PO_FILE = candidate_path
        break
else:
    PO_FILE = DATA_DIR / "purchased_orders.json"


def load_pos() -> dict:
    if not PO_FILE.exists():
        return {}
    return json.loads(PO_FILE.read_text(encoding="utf-8"))


def check_invoice(extracted_data: dict, pos: dict) -> dict:
    # Tolerance: a tiny allowed rounding difference (1 cent) when comparing decimal money values.
    tolerance = 0.01
    issues = []

    line_items = extracted_data.get("line_items", [])
    computed_subtotal = round(
        sum(float(item.get("qty", 0)) * float(item.get("unit_price", 0)) for item in line_items),
        2
    )

    stated_subtotal = round(float(extracted_data.get("subtotal", 0.0)), 2)
    stated_tax = round(float(extracted_data.get("tax", 0.0)), 2)
    stated_total = round(float(extracted_data.get("total", 0.0)), 2)
    computed_total = round(computed_subtotal + stated_tax, 2)

    if abs(computed_subtotal - stated_subtotal) > tolerance:
        issues.append(
            f"Subtotal mismatch: line items sum to {computed_subtotal:.2f}, invoice says {stated_subtotal:.2f}"
        )

    if abs(computed_total - stated_total) > tolerance:
        issues.append(
            f"Total mismatch: subtotal + tax is {computed_total:.2f}, invoice says {stated_total:.2f}"
        )

    po_number = extracted_data.get("po_number")
    po_match_status = "not_checked"

    if not po_number:
        po_match_status = "missing_po"
        issues.append("Missing PO number on invoice")
    elif po_number not in pos:
        po_match_status = "po_not_found"
        issues.append(f"PO '{po_number}' not found in purchase orders")
    else:
        po = pos[po_number]
        po_total = round(float(po.get("approved_total", 0.0)), 2)
        po_vendor = po.get("vendor", "")
        inv_vendor = extracted_data.get("vendor", "")

        if po_vendor.strip().lower() != inv_vendor.strip().lower():
            issues.append(f"Vendor mismatch: invoice has '{inv_vendor}', PO has '{po_vendor}'")

        if abs(po_total - stated_total) > tolerance:
            issues.append(f"PO total mismatch: invoice total is {stated_total:.2f}, PO approved total is {po_total:.2f}")

        po_match_status = "matched" if not issues else "mismatch_found"

    # Safe review-first rule: never auto-approve; flag mismatches for human review.
    final_status = "draft_needs_review" if issues else "draft_ready_for_review"

    return {
        "source_file": extracted_data.get("source_file"),
        "invoice_number": extracted_data.get("invoice_number"),
        "vendor": extracted_data.get("vendor"),
        "po_number": po_number,
        "po_match_status": po_match_status,
        "computed_subtotal": computed_subtotal,
        "stated_subtotal": stated_subtotal,
        "computed_total": computed_total,
        "stated_total": stated_total,
        "issues": issues,
        "status": final_status
    }


def main() -> None:
    pos = load_pos()
    extracted_files = list(OUTPUT_DIR.glob("*_extracted.json"))

    if not extracted_files:
        print("No *_extracted.json files found in 'outputs'. Run process_invoice.py first.")
        return

    reconciled_list = []
    for ext_file in extracted_files:
        extracted_data = json.loads(ext_file.read_text(encoding="utf-8"))
        result = check_invoice(extracted_data, pos)
        reconciled_list.append(result)
        print(f"Checked {result['invoice_number']} -> status: {result['status']} | issues: {len(result['issues'])}")

    summary_path = OUTPUT_DIR / "reconciliation_report.json"
    summary_path.write_text(json.dumps(reconciled_list, indent=2), encoding="utf-8")
    print("Saved report to:", summary_path)


if __name__ == "__main__":
    main()