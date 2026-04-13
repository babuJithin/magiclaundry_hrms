from odoo import models, fields, api, _
from datetime import date, timedelta
import calendar
import logging
from odoo.exceptions import UserError, ValidationError
import base64
from odoo.http import request
import openpyxl
from tempfile import TemporaryFile
from odoo import http
import io
import xlsxwriter

_logger = logging.getLogger(__name__)

class LeaveAllocationScheduler(models.Model):
    _inherit = 'hr.leave.allocation'

    @api.model
    def allocation_scheduler(self):
        today = fields.Date.today()
        month_start = today.replace(day=1)
        month_end = today.replace(day=calendar.monthrange(today.year, today.month)[1])

        # Find Annual Leave Type
        leave_type = self.env['hr.leave.type'].search([
            '|', ('code', '=', 'AL'), ('name', 'ilike', 'Annual')
        ], limit=1)

        # if not leave_type:
        #     _logger.warning("Annual Leave type not found (code=AL or name='Annual')")
        #     return

        employees = self.env['hr.employee'].search([
            ('contract_id.state', '=', 'open'),
            ('contract_id.annual_leave_days', 'in', ['21', '30']),
            ('state', 'not in', ['terminated', 'resigned', 'deported', 'absconded']),
        ])

        for employee in employees:
            contract = employee.contract_id

            # Skip already allocated
            already_allocated = self.search([
                ('employee_id', '=', employee.id),
                ('holiday_status_id', '=', leave_type.id),
                ('allocation_type', '=', 'regular'),
                ('date_from', '>=', month_start),
                ('date_from', '<=', month_end),
                ('state', '=', 'validate')
            ], limit=1)
            if already_allocated:
                continue

            # --- Suspension & Rejoin Handling ---
            alloc_start = month_start

            # Check if employee is suspended
            if employee.rejoining_status == 'suspended':
                # Get rejoin record if exists
                rejoin = self.env['employee.rejoin'].search([
                    ('employee_id', '=', employee.id),
                    ('state', '=', 'done'),
                    ('effective_date', '>=', month_start),
                    ('effective_date', '<=', month_end)
                ], limit=1)

                if rejoin:
                    alloc_start = rejoin.effective_date
                else:
                    # No rejoin yet → skip allocation
                    _logger.info(f"Skipping allocation for {employee.name} (Suspended)")
                    continue

            # --- Base allocation days ---
            monthly_days = 2.5 if contract.annual_leave_days == '30' else 1.75

            # Join this month (partial month join)
            if employee.joining_date and month_start <= employee.joining_date <= month_end:
                joining_ref = employee.joining_date
                worked_days = (month_end - joining_ref).days + 1
                total_days = (month_end - month_start).days + 1
                monthly_days = round(monthly_days * (worked_days / total_days), 2)

            # --- Reduce if Annual Leave taken in allocation period ---
            annual_leaves = self.env['hr.leave'].search([
                ('employee_id', '=', employee.id),
                ('holiday_status_id', '=', leave_type.id),
                ('state', '=', 'validate'),
                ('date_from', '<=', month_end),
                ('date_to', '>=', alloc_start),
            ])

            leave_days_in_month = 0
            for leave in annual_leaves:
                leave_start = max(leave.date_from.date(), alloc_start)
                leave_end = min(leave.date_to.date(), month_end)
                if leave_start <= leave_end:
                    leave_days_in_month += (leave_end - leave_start).days + 1

            total_month_days = (month_end - alloc_start).days + 1
            if leave_days_in_month >= total_month_days:
                _logger.info(f"Skipping allocation for {employee.name} (Full allocation period on leave)")
                continue

            # Adjust monthly_days for actual worked days
            if leave_days_in_month:
                worked_days = total_month_days - leave_days_in_month
                monthly_days = round(monthly_days * (worked_days / total_month_days), 2)

            if monthly_days <= 0:
                _logger.info(f"Zero allocation for {employee.name}")
                continue

            # --- Create allocation ---
            alloc = self.create({
                'name': f'Monthly Leave Allocation - {employee.name} - {today.strftime("%B %Y")}',
                'employee_id': employee.id,
                'holiday_status_id': leave_type.id,
                'allocation_type': 'regular',
                'number_of_days': monthly_days,
                'date_from': today,
            })
            alloc.action_approve()
            _logger.info(f"Allocated {monthly_days} days to {employee.name}")


class SalesImport(models.TransientModel):
    _name="timesheet.import"
    _description = 'Overtime input'

    excel_file = fields.Binary(string='Excel File')
    date_timesheet = fields.Date(string='Date',default=fields.Date.today())
    work_location = fields.Many2one('res.partner', string='Work Location',domain=[('is_work_location','=',True)])
    employee_category_ids = fields.Many2many(
        'employee.category',
        string='Employee Categories'
    )
    company_id = fields.Many2one('res.company',default=lambda self: self.env.user.company_id.id)



    def import_excel(self):
        if not self.excel_file:
            raise ValidationError('Please Upload an Excel File to continue !')

        file = base64.b64decode(self.excel_file)
        excel_fileobj = TemporaryFile('wb+')
        excel_fileobj.write(file)
        excel_fileobj.seek(0)
        workbook = openpyxl.load_workbook(excel_fileobj, data_only=True)

        for sheet in workbook.worksheets:
            for row_cells in sheet.iter_rows(min_row=2):
                # Read values from Excel
                employee_id = row_cells[0].value
                employee_name = row_cells[1].value
                project_id = row_cells[2].value
                # task_id = row_cells[4].value
                date_timesheet = row_cells[3].value
                normal_ot = row_cells[4].value or 0
                public_ot = row_cells[5].value or 0
                friday_ot = row_cells[6].value or 0

                timesheet_env = self.env['account.analytic.line']

                # Find Employee
                employee_obj = self.env['hr.employee'].search([('emp_id', '=', employee_id)], limit=1)
                if not employee_obj:
                    raise ValidationError(_("Employee with number '%(emp_no)s' doesn't exist.", emp_no=employee_id))

                # Find Project
                project_obj = self.env['project.project'].search([('name', '=', project_id)], limit=1)
                if not project_obj:
                    project_obj = self.env['project.project'].search([('name', 'ilike', 'Internal')], limit=1)

                # Check if timesheet already exists for employee + date
                existing_ts = timesheet_env.search([
                    ('employee_id', '=', employee_obj.id),
                    ('date', '=', date_timesheet)
                ], limit=1)

                if existing_ts:
                    # Update existing record
                    existing_ts.write({
                        'project_id': project_obj.id,
                        'overtime_hours': normal_ot,
                        'public_ot': public_ot,
                        'friday_ot':friday_ot,
                        'name': 'Overtime'
                    })
                else:
                    # Create new record
                    timesheet_env.create({
                        'employee_id': employee_obj.id,
                        'date': date_timesheet,
                        'project_id': project_obj.id,
                        'overtime_hours': normal_ot,
                        'public_ot': public_ot,
                        'friday_ot':friday_ot,
                        'name': 'Overtime'
                    })

            # break  # stop after first sheet


    def export_timesheet_template(self):
        self.ensure_one()
        url = "/web/employee_timesheet/template/%s" % (str(self.env.user.company_id.id))
        return {
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'new',
        }


class EmployeeTimesheetExport_Custom(http.Controller):

    @http.route("/web/employee_timesheet/template/<int:company_id>", type="http", auth="user")
    def export_template_timesheet(self, company_id=None, **kargs):

        ExportWizard = request.env['timesheet.import'].sudo().search([],order="id desc", limit=1)

        company_id = ExportWizard.company_id

        # Base domain → company + exclude suspended
        domain = [
            ('company_id', '=', int(company_id)),
            ('rejoining_status', '!=', 'suspended')
        ]

        # If employee category selected → filter
        selected_categories = ExportWizard.employee_category_ids  # <-- must add field in timesheet.import

        _logger.info("Selected Categories IDs: %s", selected_categories.ids)
        _logger.info("Selected Categories Names: %s", selected_categories.mapped("name"))

        if selected_categories:
            domain.append(('category_id', 'in', selected_categories.ids))

        employees = request.env['hr.employee'].sudo().search(domain)
        _logger.info("Total Employees fetched: %s", len(employees))

        # Group employees by category
        category_map = {}
        for emp in employees:
            if emp.category_id:
                for cat in emp.category_id:
                    if selected_categories and cat not in selected_categories:
                        continue
                    category_map.setdefault(cat.name, []).append(emp)
            else:
                category_map.setdefault("Uncategorized", []).append(emp)

        # XLSX Creation
        excel = io.BytesIO()
        workbook = xlsxwriter.Workbook(excel, {'in_memory': True})

        head_style = workbook.add_format({'font_name': 'Arial', 'bold': True, 'font_size': 10, 'align': 'center'})
        data_style_left = workbook.add_format({'font_name': 'Arial', 'font_size': 10, 'align': 'left'})

        for cat_name, emp_list in category_map.items():
            worksheet = workbook.add_worksheet(cat_name[:30])  # Sheet name max 31 chars
            worksheet.set_column(0, 7, 15)

            # Header row
            worksheet.write(0, 0, 'Employee Number', head_style)
            worksheet.write(0, 1, 'Employee Name', head_style)
            worksheet.write(0, 2, 'Project', head_style)
            worksheet.write(0, 3, 'Date', head_style)
            worksheet.write(0, 4, 'Normal OT', head_style)
            worksheet.write(0, 5, 'Public OT', head_style)
            worksheet.write(0, 6, 'Friday OT', head_style)

            row = 1
            for rec in emp_list:
                col = 0
                worksheet.write(row, col, rec.emp_id or '', data_style_left);
                col += 1
                worksheet.write(row, col, rec.name or '', data_style_left);
                col += 1

                default_project = request.env['project.project'].sudo().search(
                    [('company_id', '=', rec.company_id.id)], limit=1
                )
                worksheet.write(row, col, default_project.name if default_project else '', data_style_left);
                col += 1

                worksheet.write(row, col, '', data_style_left);
                col += 1  # Date
                worksheet.write(row, col, '', data_style_left);
                col += 1  # Normal OT
                worksheet.write(row, col, '', data_style_left);
                col += 1  # Public OT
                worksheet.write(row, col, '', data_style_left);
                col += 1  # Friday OT

                row += 1

        workbook.close()

        response = request.make_response(
            excel.getvalue(),
            headers=[
                ('Content-Type', 'application/octet-stream'),
                ('Content-Disposition', 'attachment; filename=EmployeeTimesheetFormat.xlsx;')
            ]
        )
        return response
