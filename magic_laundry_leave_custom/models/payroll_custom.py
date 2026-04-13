from odoo import models, fields, api , _
from datetime import date, timedelta
import calendar
import logging
from odoo.exceptions import UserError
from datetime import timedelta

_logger = logging.getLogger(__name__)



class HrTimesheetCustom(models.Model):
    _inherit = 'account.analytic.line'

    overtime_hours = fields.Float('Overtime (Hours)', default=0.0)
    public_ot = fields.Float('Public Holiday OT (Hours)', default=0.0)
    friday_ot = fields.Float('Friday OT (Hours)', default=0.0)

    @api.model
    def action_fill_missing_timesheets(self):

        # Run only once for December
        param = self.env['ir.config_parameter'].sudo()
        if param.get_param('timesheet_gap_fill_done_dec'):
            return

        today = fields.Date.today()
        year = today.year

        # December range of current year
        dec_start = date(year, 12, 1)
        dec_end = today

        # Eligible employees
        employees = self.env['hr.employee'].search([
            ('rejoining_status', '!=', 'suspended'),
            ('active', '=', True)
        ])

        # Internal project
        project = self.env['project.project'].search(
            [('name', '=', 'Internal')], limit=1
        )
        if not project:
            raise UserError(_("Internal project not found"))

        aal = self.env['account.analytic.line']

        for emp in employees:
            current_date = dec_start

            while current_date <= dec_end:

                # Skip if timesheet already exists
                if aal.search([
                    ('employee_id', '=', emp.id),
                    ('date', '=', current_date),
                    ('unit_amount', '!=', 0)
                ], limit=1):
                    current_date += timedelta(days=1)
                    continue

                # Skip if employee is on approved leave
                if self.env['hr.leave'].search([
                    ('employee_id', '=', emp.id),
                    ('state', '=', 'validate'),
                    ('request_date_from', '<=', current_date),
                    ('request_date_to', '>=', current_date)
                ], limit=1):
                    current_date += timedelta(days=1)
                    continue

                # ✅ Create default 8-hour timesheet
                aal.create({
                    'employee_id': emp.id,
                    'date': current_date,
                    'company_id': emp.company_id.id,
                    'project_id': project.id,
                    'unit_amount': 8.0,
                    'name': 'Auto Timesheet',
                })

                current_date += timedelta(days=1)

        # ✅ Mark December gap fill as completed
        param.set_param('timesheet_gap_fill_done_dec', '1')

    @api.model
    def generate_employee_timesheet(self):
        today = date.today()
        #if timesheet missed manaully run
        # cron = self.env.ref("magic_laundry_leave_custom.ir_cron_generate_employee_timesheet", raise_if_not_found=False)
        # print("magic_laundry_leave_custom",cron)
        # today = fields.Date.to_date(cron.nextcall) if cron else fields.Date.context_today(self)
        # print("Cron execution date:", today)
        employees = self.env['hr.employee'].search([('rejoining_status', '!=', 'suspended'),('active', '=', True)])

        project_obj = self.env['project.project'].search([('name', '=', 'Internal')], limit=1)

        for emp in employees:
            # Check if timesheet already exists for today
            exists = self.search([
                ('employee_id', '=', emp.id),
                ('date', '=', today.strftime("%Y-%m-%d")),
                ('unit_amount', '!=', 0)
            ], limit=1)
            if exists:
                continue

            # Check if employee has approved leave today
            leave_exists = self.env['hr.leave'].search([
                ('employee_id', '=', emp.id),
                ('state', '=', 'validate'),
                ('request_date_from', '<=', today),
                ('request_date_to', '>=', today)
            ], limit=1)
            if leave_exists:
                continue

            # Otherwise create default 8 hrs timesheet
            self.create({
                'employee_id': emp.id,
                'date': today.strftime("%Y-%m-%d"),
                'company_id': emp.company_id.id,
                'project_id': project_obj.id,
                'unit_amount': 8.0,
                'name': 'Auto Timesheet',
            })


class HrPayrollCustom(models.Model):
    _inherit = 'hr.payslip'

    total_overtime_hrs = fields.Float('Total Overtime Hrs', compute='_work_days_from_timesheet', store=True,track_visibility='always')
    total_public_ot_hrs = fields.Float('Total Public OT Hrs', compute='_work_days_from_timesheet', store=True, track_visibility='always')
    total_friday_ot = fields.Float('Total Friday OT Hrs', compute='_work_days_from_timesheet', store=True, track_visibility='always')
    current_month_days = fields.Integer('Current Month Days', compute='_work_days_from_timesheet', store=True)
    working_days_count = fields.Integer(string="Working Days", readonly=True,compute='get_working_days',)
    absent_days_count = fields.Integer(string="Absent Days", readonly=True, compute='get_working_days', store=True)

    @api.depends('employee_id', 'date_from', 'date_to')
    def _work_days_from_timesheet(self):
        for recs in self:
            if recs.employee_id and recs.contract_id:
                overtime_timesheet_obj = self.env['account.analytic.line'].search(
                    [('employee_id', '=', recs.employee_id.id), ('date', '>=', recs.date_from),
                     ('date', '<=', recs.date_to), ('overtime_hours', '>', 0), ])
                recs.total_overtime_hrs = sum(
                    overtime_timesheet_obj.mapped('overtime_hours')) if overtime_timesheet_obj else 0
                public_ot_timesheet_obj = self.env['account.analytic.line'].search(
                    [('employee_id', '=', recs.employee_id.id), ('date', '>=', recs.date_from),
                     ('date', '<=', recs.date_to), ('public_ot', '>', 0), ])
                recs.total_public_ot_hrs = sum(
                    public_ot_timesheet_obj.mapped('public_ot')) if public_ot_timesheet_obj else 0

                friday_overtime_timesheet_obj = self.env['account.analytic.line'].search(
                    [('employee_id', '=', recs.employee_id.id), ('date', '>=', recs.date_from),
                     ('date', '<=', recs.date_to), ('friday_ot', '>', 0), ])

                recs.total_friday_ot = sum(
                    friday_overtime_timesheet_obj.mapped('friday_ot')) if friday_overtime_timesheet_obj else 0
                print("recs.total_friday_ot",recs.total_friday_ot)

                recs.current_month_days = calendar.monthrange(recs.date_to.year, recs.date_to.month)[1]

    @api.depends('employee_id', 'date_from', 'date_to')
    def get_working_days(self):
        for record in self:
            unique_days = set()
            absent_days = 0
            leave_days = set()

            if not record.employee_id or not record.date_from or not record.date_to:
                record.working_days_count = 0
                record.absent_days_count = 0
                continue

            # 🔑 Adjust cutoff if leave starts in future
            cutoff_date = record.date_to
            future_leave = self.env['hr.leave'].search([
                ('employee_id', '=', record.employee_id.id),
                ('state', '=', 'validate'),
                ('request_date_from', '>', fields.Date.today()),
            ], order='request_date_from asc', limit=1)

            if future_leave:
                cutoff_date = min(cutoff_date, future_leave.request_date_from - timedelta(days=1))

            # ✅ collect timesheet days
            timesheet_objs = self.env['account.analytic.line'].search([
                ('employee_id', '=', record.employee_id.id),
                ('date', '>=', record.date_from),
                ('date', '<=', cutoff_date),
            ])
            for ts in timesheet_objs:
                unique_days.add(ts.date)

            # ✅ collect leaves (validated only, only EL/UP/UL are absent)
            leave_recs = self.env['hr.leave'].search([
                ('employee_id', '=', record.employee_id.id),
                ('state', '=', 'validate'),
                ('request_date_from', '<=', cutoff_date),
                ('request_date_to', '>=', record.date_from),
            ])
            for leave in leave_recs:
                day = leave.request_date_from
                while day <= leave.request_date_to and day <= cutoff_date:
                    if record.date_from <= day <= cutoff_date:
                        if leave.holiday_status_id.code in ['EL', 'UP', 'UL']:
                            leave_days.add(day)
                    day += timedelta(days=1)

            # ✅ loop through all days in adjusted range
            current_day = record.date_from
            while current_day <= cutoff_date:
                if current_day in leave_days:
                    absent_days += 1
                elif current_day in unique_days:
                    pass
                current_day += timedelta(days=1)

            # ✅ assign results
            record.working_days_count = len(unique_days - leave_days)
            record.absent_days_count = absent_days


