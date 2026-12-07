from pathlib import Path
import json

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

sample_invoice = {
    "invoice_number": "INV-1001",
    "vendor": "Acme Office Supplies",
    "currency": "USD",
    "subtotal": 100.00,
    "tax": 10.00,
    "total": 110.00,
    "status": "draft_needs_review"
}

output_file = OUTPUT_DIR / "first_check.json"
output_file.write_text(json.dumps(sample_invoice, indent=2), encoding="utf-8")

print("Step 1 setup complete!")
print("Saved sample check to:", output_file)