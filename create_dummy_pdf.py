
from fpdf import FPDF

pdf = FPDF()
pdf.add_page()
pdf.set_font("Arial", size=12)
pdf.cell(200, 10, txt="ACME Corp Invoice", ln=1, align="C")
pdf.cell(200, 10, txt="Date: 2023-10-27", ln=1, align="L")
pdf.cell(200, 10, txt="To: John Doe", ln=1, align="L")
pdf.cell(200, 10, txt="Amount: $123.45", ln=1, align="L")
pdf.output("test_invoice.pdf")
