# -*- coding: utf-8 -*-
from odoo import models, _
from odoo.exceptions import UserError
import base64, io
from datetime import datetime

from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, KeepTogether
)
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm


class PayslipGenerateReport(models.TransientModel):
    _inherit = 'payslip.generate.report'

    # ---------------------- helpers ----------------------
    @staticmethod
    def _fmt(val):
        return 0.0 if val in (None, False, '') else val

    @staticmethod
    def _abbr2(label: str) -> str:
        # kept for potential future use; not used for headers now
        if not label:
            return ''
        overrides = {
            'Over Time Allowance(Normal Days)': 'OTN',
            'Over Time Allowance(Public Days)': 'OTP',
            'Over Time Allowance(Friday)': 'OTF',
            'Food Allowance': 'FD',
            'Basic Salary': 'BS',
            'House Rent': 'HR',
            'HRA Allowance': 'HR',
            'Transportation Allowance': 'TA',
            'Mobile Allowance': 'MA',
            'Project Allowance': 'PA',
            'Other Allowance': 'OA',
            'Fixed OT Allowance': 'FO',
            'Leave Settlement': 'LS',
            'Overtime Pay': 'OT',
        }
        if label in overrides:
            return overrides[label]
        import re
        cleaned = re.sub(r'[^A-Za-z\s]', ' ', label)
        cleaned = re.sub(r'\b(Allowance|Earning|Salary|Amount|Pay|Payment)\b', '', cleaned, flags=re.I)
        words = [w for w in cleaned.strip().split() if w]
        if len(words) >= 2:
            return (words[0][0] + words[1][0]).upper()
        if len(words) == 1:
            return (words[0][:2]).upper()
        return (label[:2]).upper()

    def _wrap_header(self, h: str) -> str:
        """Force neat two-line breaks for known long headers. Others still wrap naturally."""
        forced = {
            'Employee Name': 'Employee<br/>Name',
            'Employee Number': 'Employee<br/>Number',
            'Payment Type': 'Payment<br/>Type',
            'Normal OT Hrs': 'Normal OT<br/>Hrs',
            'Friday OT Hrs': 'Friday OT<br/>Hrs',
            'Public OT Hrs': 'Public OT<br/>Hrs',
            'Total Basic': 'Total<br/>Basic',
            'Gross Salary': 'Gross<br/>Salary',
            'Net Amount': 'Net<br/>Amount',
            'T. DED': 'T.<br/>DED',
        }
        return forced.get(h, h)

    def _collect_dynamic_lists(self, earning_list, all_earn_list, ded_group, element_wise):
        if not element_wise:
            return [], [], [], False
        dyn_e_cols  = [k for k, v in earning_list.items()  if sum(v) != 0]
        dyn_ed_cols = [k for k, v in all_earn_list.items() if sum(v) != 0]
        dyn_d_cols  = [k for k, v in ded_group.items()     if sum(v) != 0]
        return dyn_e_cols, dyn_ed_cols, dyn_d_cols, (len(dyn_d_cols) != 0)

    def _make_headers(self, dyn_e_cols, dyn_ed_cols, dyn_d_cols, element_wise):
        # "Sl. No" added; "Absent Days" removed
        fixed = [
            'Sl. No', 'Employee Number', 'Employee Name', 'Designation', 'Payment Type',
            'Work Days', 'Normal OT Hrs', 'Friday OT Hrs', 'Public OT Hrs',
            'Total Basic',
        ]
        headers = fixed[:]
        if element_wise:
            headers += dyn_e_cols + dyn_ed_cols + dyn_d_cols
        headers += ['Gross Salary', 'T. DED', 'Net Amount']
        return headers

    def _build_rows(self, payslip_rows, dyn_e_cols, dyn_ed_cols, dyn_d_cols, element_wise):
        fmt = self._fmt
        rows = []
        for idx, rec in enumerate(payslip_rows, start=1):
            row = [
                idx,                                   # Sl. No
                rec.get('employee_num'),
                rec.get('employee_name'),
                rec.get('designation'),
                rec.get('bank_trf_label'),
                fmt(rec.get('work_days')),
                fmt(rec.get('normal_ot')),
                fmt(rec.get('friday_ot')),
                fmt(rec.get('public_ot')),
                fmt(rec.get('basic_salary')),
            ]
            if element_wise:
                earn_map = {k: v for d in rec.get('earnings', []) for k, v in d.items()}
                for col in dyn_e_cols:
                    row.append(fmt(earn_map.get(col, 0.0)))

                ed_map = {k: v for d in rec.get('e_and_earns', []) for k, v in d.items()}
                for col in dyn_ed_cols:
                    row.append(fmt(ed_map.get(col, 0.0)))

                ded_map = {k: v for d in rec.get('deductions', []) for k, v in d.items()}
                for col in dyn_d_cols:
                    row.append(fmt(ded_map.get(col, 0.0)))

            row.append(fmt(rec.get('total_earnings')))      # Gross Salary
            row.append(fmt(rec.get('total_deductions')))    # T. DED
            row.append(fmt(rec.get('net_amount')))          # Net Amount
            rows.append(row)
        return rows

    def _totals_row(self, headers, vals, earning_list, all_earn_list, ded_group,
                    dyn_e_cols, dyn_ed_cols, dyn_d_cols):
        fmt = self._fmt
        totals = []
        for h in headers:
            if h == 'Sl. No':
                totals.append('TOTAL')
            elif h == 'Employee Number':
                totals.append('')
            elif h == 'Total Basic':
                totals.append(fmt(vals.get('total_full_basic')))
            elif h in dyn_e_cols:
                totals.append(fmt(sum(earning_list.get(h, []))))
            elif h in dyn_ed_cols:
                totals.append(fmt(sum(all_earn_list.get(h, []))))
            elif h in dyn_d_cols:
                totals.append(fmt(sum(ded_group.get(h, []))))
            elif h == 'Gross Salary':
                totals.append(fmt(vals.get('total_full_earnings')))
            elif h == 'T. DED':
                totals.append(fmt(vals.get('total_full_deductions')))
            elif h == 'Net Amount':
                totals.append(fmt(vals.get('full_net_amount')))
            else:
                totals.append('')
        return totals

    def _auto_fit_col_widths(self, headers, doc_width_pts):
        base_mm_map = {
            'Sl. No': 12,
            'Employee Number': 22, 'Employee Name': 40, 'Designation': 26, 'Payment Type': 22,
            'Work Days': 14, 'Normal OT Hrs': 18, 'Friday OT Hrs': 18, 'Public OT Hrs': 18,
            'Total Basic': 22, 'Gross Salary': 26, 'T. DED': 24, 'Net Amount': 28,
        }
        dyn_default_mm = 18  # dynamic columns: allow wrapping via Paragraphs
        widths_pts = [(base_mm_map.get(h, dyn_default_mm)) * mm for h in headers]
        total_pts = sum(widths_pts)
        scale = 1.0
        if total_pts > doc_width_pts:
            scale = doc_width_pts / total_pts
            widths_pts = [w * scale for w in widths_pts]
        return widths_pts, scale

    def generate_pdf_with_style(self):
        return self._generate_pdf_with_style()

    def _generate_pdf_with_style(self, stylekit=None):
        if self.date_from > self.date_to:
            raise UserError(_("Date From must be earlier than Date To"))

        vals = self.get_employee_working_days(self.date_from, self.date_to, emp_type=False)
        payslip_rows = vals['payslip']
        earning_list = vals['e_group']
        all_earn_list = vals['e_all_group']
        ded_group = vals['ded_group']

        element_wise = bool(self.element_wise)
        dyn_e_cols, dyn_ed_cols, dyn_d_cols, _ = self._collect_dynamic_lists(
            earning_list, all_earn_list, ded_group, element_wise
        )

        headers = self._make_headers(dyn_e_cols, dyn_ed_cols, dyn_d_cols, element_wise)

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=landscape(A4),
            leftMargin=10, rightMargin=10, topMargin=14, bottomMargin=14
        )
        base = getSampleStyleSheet()
        elements = []

        # --- heading ---
        company = self.company_id or self.env.company
        heading_title = company.name or ''
        title_style = ParagraphStyle('CompTitle', parent=base['Heading1'], fontSize=14, leading=16, alignment=1)
        elements.append(Paragraph(f"<b>{heading_title}</b>", title_style))
        elements.append(Spacer(1, 3))

        period_line = f"Payroll Report {self.date_from.strftime('%d-%m-%Y')} to {self.date_to.strftime('%d-%m-%Y')}"
        elements.append(Paragraph(period_line, ParagraphStyle('period', parent=base['Normal'], fontSize=8, leading=10, alignment=1)))
        elements.append(Spacer(1, 5))

        # --- table ---
        col_widths_pts, scale = self._auto_fit_col_widths(headers, doc.width)

        base_font_size = 7
        font_size = base_font_size if scale >= 1.0 else max(5.2, round(base_font_size * max(0.75, scale), 1))

        header_style = ParagraphStyle(
            'hdr', parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=font_size,
            leading=font_size + 1.2,
            alignment=1,              # center headers
            splitLongWords=True,      # break long tokens if no spaces
        )

        cell_style = ParagraphStyle(
            'cell', fontName='Helvetica', fontSize=font_size, leading=font_size + 1.2, alignment=0
        )

        # Header row as Paragraphs so text wraps (with explicit <br/> for known long ones)
        header_row = [Paragraph(self._wrap_header(h), header_style) for h in headers]
        data = [header_row]

        body_rows = self._build_rows(payslip_rows, dyn_e_cols, dyn_ed_cols, dyn_d_cols, element_wise)

        # left-align text columns (indices resolved against updated headers)
        text_cols = {headers.index('Employee Name'), headers.index('Designation')}
        for r in body_rows:
            for i in text_cols:
                r[i] = Paragraph(str(r[i] or ''), cell_style)
        data += body_rows

        totals_row = self._totals_row(headers, vals, earning_list, all_earn_list, ded_group,
                                      dyn_e_cols, dyn_ed_cols, dyn_d_cols)
        data.append(totals_row)

        table = Table(data, colWidths=col_widths_pts, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), font_size),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.25, colors.black),
            ('BACKGROUND', (0,-1), (-1,-1), colors.whitesmoke),
            ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
            ('LEFTPADDING',(0,0), (-1,-1), 3),
            ('RIGHTPADDING',(0,0), (-1,-1), 3),
            ('TOPPADDING', (0,0), (-1,-1), 1.8),
            ('BOTTOMPADDING',(0,0), (-1,-1), 1.8),
        ]))
        first_body_row = 1
        last_body_row = len(data) - 2 if len(data) >= 2 else 1
        if last_body_row >= first_body_row:
            for col_idx in text_cols:
                table.setStyle(TableStyle([('ALIGN', (col_idx, first_body_row), (col_idx, last_body_row), 'LEFT')]))
        table.hAlign = 'LEFT'
        elements.append(table)

        # ---- signatures (3 columns, no "Name & Date") ----
        SPACER_BEFORE_SIGNATURE_MM = 24
        elements.append(Spacer(1, SPACER_BEFORE_SIGNATURE_MM * mm))

        line = "___________________________"
        lab_style = ParagraphStyle('lab', parent=base['Normal'], fontSize=max(6, font_size - 1), alignment=1)

        # Order: HR / Accounts, Operations Manager, General Manager
        sign_tbl = Table([
            [Paragraph('<b>HR / Accounts</b>', lab_style),
             Paragraph('<b>Operations Manager</b>', lab_style),
             Paragraph('<b>General Manager</b>', lab_style)],
            [Paragraph(line, lab_style), Paragraph(line, lab_style), Paragraph(line, lab_style)],
        ], colWidths=[doc.width/3.0]*3)

        sign_tbl.setStyle(TableStyle([
            ('TOPPADDING', (0,0), (-1,-1), 2),
            ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ]))

        printed_by = f"Printed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}   User: {self.env.user.name}"
        footer_para = Paragraph(printed_by, ParagraphStyle('pb', parent=base['Normal'], fontSize=max(6, font_size - 1), alignment=2, textColor=colors.grey))

        elements.append(KeepTogether([sign_tbl, Spacer(1, 8 * mm), footer_para]))

        # build & attach
        doc.build(elements)
        pdf = buf.getvalue()
        buf.close()

        self.write({
            'state': 'get',
            'report_data': base64.b64encode(pdf),
            'name': 'Payslip_Report.pdf',
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'payslip.generate.report',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
