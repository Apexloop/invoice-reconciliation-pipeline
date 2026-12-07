from pathlib import Path

BASE_DIR = Path(__file__).parent
INCOMING_DIR = BASE_DIR / "incoming"
INCOMING_DIR.mkdir(exist_ok=True)

pdf_out = INCOMING_DIR / "sample_inv_1004.pdf"

invoice_lines = [
    "Vendor: BrightStar Office Supply",
    "Invoice Number: INV-1004",
    "PO Number: PO-501",
    "Currency: USD",
    "- A4 Paper Reams | qty: 5 | price: 10.00",
    "- Desk Pens Box | qty: 2 | price: 15.00",
    "Subtotal: 80.00",
    "Tax: 8.00",
    "Total: 88.00",
]

# Build a minimal valid PDF containing plain text lines (no extra install needed).
escaped_lines = [
    line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    for line in invoice_lines
]

text_ops = ["BT", "/F1 12 Tf", "50 720 Td", "16 TL"]
for idx, line in enumerate(escaped_lines):
    if idx == 0:
        text_ops.append(f"({line}) Tj")
    else:
        text_ops.append(f"T* ({line}) Tj")
text_ops.append("ET")

stream_content = "\n".join(text_ops) + "\n"
stream_bytes = stream_content.encode("latin-1")

objects = [
    "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
    "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
    "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
    "4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n{stream_content}endstream\nendobj\n",
]

pdf_parts = ["%PDF-1.4\n"]
offsets = [0]
current_len = len(pdf_parts[0].encode("latin-1"))

for obj in objects:
    offsets.append(current_len)
    pdf_parts.append(obj)
    current_len += len(obj.encode("latin-1"))

xref_start = current_len
xref_lines = [f"xref\n0 {len(objects) + 1}\n", "0000000000 65535 f \n"]
for off in offsets[1:]:
    xref_lines.append(f"{off:010d} 00000 n \n")

trailer = (
    f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
    f"startxref\n{xref_start}\n%%EOF\n"
)

full_pdf = ("".join(pdf_parts) + "".join(xref_lines) + trailer).encode("latin-1")
pdf_out.write_bytes(full_pdf)

print("Created sample PDF invoice at:", pdf_out)