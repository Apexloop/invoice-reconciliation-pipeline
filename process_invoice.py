from pathlib import Path
import hashlib
import json
import re
from pypdf import PdfReader

BASE_DIR = Path(__file__).parent
INCOMING_DIR = BASE_DIR / "incoming"
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

INCOMING_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

HISTORY_FILE = DATA_DIR / "processed_files.json"


def get_file_hash(file_path: Path) -> str:
    file_bytes = file_path.read_bytes()
    return hashlib.sha256(file_bytes).hexdigest()


def load_history() -> dict:
    if not HISTORY_FILE.exists():
        return {}
    return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))


def save_history(history: dict) -> None:
    HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")


def parse_text_invoice(text: str) -> dict:
    def find_value(pattern: str, default=None):
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        return match.group(1).strip() if match else default

    def find_amount(pattern: str, default: float = 0.0) -> float:
        val = find_value(pattern)
        if not val:
            return default
        cleaned = re.sub(r"[^0-9.]", "", val)
        return float(cleaned) if cleaned else default

    vendor = find_value(r"^Vendor:\s*(.+)$", "UNKNOWN")
    invoice_number = find_value(r"^Invoice(?:\s+Number|#)?:\s*(.+)$", "UNKNOWN")
    po_number = find_value(r"^PO(?:\s+Number|#)?:\s*(.+)$", None)
    currency = find_value(r"^Currency:\s*([A-Z]{3})$", "USD")
    subtotal = find_amount(r"^Subtotal:\s*(.+)$", 0.0)
    tax = find_amount(r"^Tax:\s*(.+)$", 0.0)
    total = find_amount(r"^Total:\s*(.+)$", 0.0)

    line_items = []
    for line in text.splitlines():
        item_match = re.match(
            r"^-\s*(.+?)\s*\|\s*qty:\s*([0-9.]+)\s*\|\s*price:\s*([0-9.]+)\s*$",
            line.strip(),
            re.IGNORECASE,
        )
        if item_match:
            line_items.append({
                "description": item_match.group(1).strip(),
                "qty": float(item_match.group(2)),
                "unit_price": float(item_match.group(3)),
            })

    return {
        "vendor": vendor,
        "invoice_number": invoice_number,
        "po_number": po_number,
        "currency": currency,
        "line_items": line_items,
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
    }


def extract_pdf_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    pages_text = []
    for page in reader.pages:
        pages_text.append(page.extract_text() or "")
    return "\n".join(pages_text)


def process_invoice_file(file_path: Path) -> None:
    file_hash = get_file_hash(file_path)
    history = load_history()

    if file_hash in history:
        previous = history[file_hash]
        print(f"DUPLICATE SKIPPED: '{file_path.name}' matches already-processed '{previous['file_name']}'.")
        return

    suffix = file_path.suffix.lower()
    if suffix == ".json":
        raw_data = json.loads(file_path.read_text(encoding="utf-8"))
    elif suffix == ".txt":
        raw_data = parse_text_invoice(file_path.read_text(encoding="utf-8"))
    elif suffix == ".pdf":
        pdf_text = extract_pdf_text(file_path)
        if not pdf_text.strip():
            print(f"EMPTY/SCANNED PDF: '{file_path.name}' has no selectable text yet (flagged for review).")
            raw_data = {"invoice_number": file_path.stem}
        else:
            raw_data = parse_text_invoice(pdf_text)
    else:
        print(f"UNSUPPORTED FILE TYPE: '{file_path.name}' skipped.")
        return

    cleaned_record = {
        "source_file": file_path.name,
        "file_hash": file_hash,
        "vendor": raw_data.get("vendor", "UNKNOWN"),
        "invoice_number": raw_data.get("invoice_number", "UNKNOWN"),
        "po_number": raw_data.get("po_number"),
        "currency": raw_data.get("currency", "USD"),
        "line_items": raw_data.get("line_items", []),
        "subtotal": raw_data.get("subtotal", 0.0),
        "tax": raw_data.get("tax", 0.0),
        "total": raw_data.get("total", 0.0),
        "status": "draft_needs_review",
    }

    out_path = OUTPUT_DIR / f"{file_path.stem}_extracted.json"
    out_path.write_text(json.dumps(cleaned_record, indent=2), encoding="utf-8")

    history[file_hash] = {
        "file_name": file_path.name,
        "invoice_number": cleaned_record["invoice_number"],
        "output_file": out_path.name,
    }
    save_history(history)

    print(f"PROCESSED: '{file_path.name}' -> saved to '{out_path.name}'")


if __name__ == "__main__":
    files = sorted(
        list(INCOMING_DIR.glob("*.json"))
        + list(INCOMING_DIR.glob("*.txt"))
        + list(INCOMING_DIR.glob("*.pdf"))
    )
    if not files:
        print("No .json, .txt, or .pdf invoice files found in 'incoming'. Add a file and run again.")
    else:
        for invoice_file in files:
            process_invoice_file(invoice_file)