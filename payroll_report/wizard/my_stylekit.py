# utils/stylekit.py
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import TableStyle
from reportlab.lib import colors

# Base styles from ReportLab
base = getSampleStyleSheet()

# Title style for report headings
title_style = ParagraphStyle(
    'ReportTitle',
    parent=base['Title'],
    fontName='Helvetica-Bold',
    fontSize=16,
    leading=20,
    alignment=1,  # center
    textColor=colors.HexColor("#2C3E50")
)

# Normal text style (not used much in table, but for paragraphs/spacers if needed)
normal_style = ParagraphStyle(
    'NormalText',
    parent=base['BodyText'],
    fontSize=9,
    leading=12,
    textColor=colors.black
)

# Function that returns a TableStyle
def table_style():
    return TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F2F2F2")),  # header bg
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor("#D0D7DE")),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),

        # Totals row (last row) styling
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#FAFAFA")),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor("#2C3E50")),
    ])

# Optional: header/footer hooks
def on_page(canvas, doc):
    """Draw header/footer on every page."""
    canvas.setFont("Helvetica", 7)
    canvas.drawString(15, doc.pagesize[1] - 20, "Payroll Report")
    canvas.drawRightString(doc.pagesize[0] - 15, 20, f"Page {doc.page}")

def on_page_end(canvas, doc):
    """If you want something at end of page (usually blank)."""
    pass
