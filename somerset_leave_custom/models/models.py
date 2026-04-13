# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError
import calendar
from odoo.tools import float_compare
import logging

_logger = logging.getLogger(__name__)

class SomersetHrLeaveCustom(models.Model):
    _inherit = 'hr.leave'

    # --- Custom fields (unchanged) ---
    paid = fields.Boolean(string='Paid', readonly=True)
    balance_leave = fields.Float(string="Leave Balance", store=True)
    leave_accrued = fields.Float(string="Leave Accrued", store=True)
    leaves_taken = fields.Float(string="Leaves Taken", store=True)
    forecasted = fields.Boolean(string='Forecasted', store=True, readonly=True)
    forecasted_leave_days = fields.Float(string="Forecasted Leave Days", store=True, readonly=True)
    forecast_approved = fields.Boolean(string='Forecasted', store=True, readonly=True)
    forecasted_allocation_id = fields.Many2one('hr.leave.allocation', 'Forecasted Leave Allocation')
    approval_date = fields.Date(string='Approval Date', store=True)
    is_annual_leave = fields.Boolean('Annual Leave')
    annual_leave_balance = fields.Float(string="AL Balance", store=True)
    casual_leave_balance = fields.Float(string="CL Balance", store=True)
    ph_leave_balance = fields.Float(string="PH Balance", store=True)

    # ------------------------------
    # Helpers compatible with Odoo 18
    # ------------------------------
    def _get_balances_v18(self, employee, leave_type, on_date=None):
        """
        Return (remaining, virtual) using Odoo 18's hr.leave.type.get_allocation_data structure.
        get_allocation_data returns: {employee: [ (name, vals, requires_allocation, leave_type_id), ... ]}
        """
        if not on_date:
            on_date = fields.Date.today()
        data = leave_type.get_allocation_data(employee, on_date)
        rows = data.get(employee, [])
        # Prefer matching by leave_type id (tuple index 3); fallback to name (index 0)
        row = next((t for t in rows if len(t) >= 4 and t[3] == leave_type.id), None)
        if not row:
            row = next((t for t in rows if t[0] == leave_type.name), None)
        if not row:
            return 0.0, 0.0
        vals = row[1] or {}
        remaining = float(vals.get('remaining_leaves', 0.0))
        virtual = float(vals.get('virtual_remaining_leaves', remaining))
        return remaining, virtual

    def _get_single_type_tuple_v18(self, employee, leave_type, on_date=None):
        """Return the whole tuple (name, vals, requires, type_id) for a given employee/type/date."""
        if not on_date:
            on_date = fields.Date.today()
        data = leave_type.get_allocation_data(employee, on_date)
        rows = data.get(employee, [])
        row = next((t for t in rows if len(t) >= 4 and t[3] == leave_type.id), None)
        if not row:
            row = next((t for t in rows if t[0] == leave_type.name), None)
        return row

    # ------------------------------
    # Forecast check (called manually elsewhere as needed)
    # ------------------------------
    def _check_forecast_leave(self):
        for holiday in self:
            if not holiday.employee_id or not holiday.holiday_status_id:
                continue
            # Fetch balances via Odoo 18 API
            check_date = (holiday.request_date_from or (holiday.date_from and holiday.date_from.date())) or fields.Date.today()
            remaining, _virtual = self._get_balances_v18(holiday.employee_id, holiday.holiday_status_id, check_date)

            holiday.forecasted = True
            check_forecasted_leave_days = holiday.number_of_days - (holiday.balance_leave if holiday.balance_leave else remaining)

            # Monthly accrual per contract (keep units consistent: days/month)
            alloc_days = 1.75 if holiday.employee_id.contract_id.annual_leave_days == '21' else 2.5 if holiday.employee_id.contract_id.annual_leave_days == '30' else 0.0
            allowed_forecast_days = 3 * alloc_days  # existing cap logic retained

            if check_forecasted_leave_days <= allowed_forecast_days:
                holiday.forecasted_leave_days = check_forecasted_leave_days
            else:
                raise ValidationError(_('Cannot create the Leave. Forecasting leave days exceeds the limit'))

    # ------------------------------
    # Main constraint adapted for Odoo 18
    # ------------------------------
    @api.constrains('state', 'number_of_days', 'holiday_status_id')
    def _check_holidays(self):
        for holiday in self:
            if not holiday.employee_id or not holiday.holiday_status_id:
                continue

            lt = holiday.holiday_status_id
            emp = holiday.employee_id

            # Use request range when available (v18 semantics)
            check_date_from = (holiday.request_date_from or (holiday.date_from and holiday.date_from.date())) or fields.Date.today()

            if lt.code == 'AL':
                # Get remaining/virtual according to Odoo 18 structure
                remaining, virtual = self._get_balances_v18(emp, lt, check_date_from)

                # If short on balance, consider forecasting path
                if float_compare(remaining, 0.0, precision_digits=2) == -1 or float_compare(virtual, 0.0, precision_digits=2) == -1:
                    # Ensure there is no other approved forecast for the future
                    check_forecasted_leave = self.search([
                        ('employee_id', '=', emp.id),
                        ('id', '!=', holiday.id),
                        ('request_date_from', '>', fields.Date.today()),
                        ('forecasted', '=', True),
                        ('state', '=', 'validate')
                    ], limit=1)
                    if check_forecasted_leave:
                        raise ValidationError(_(
                            'Leave forecasting is not possible. Already an approved forecasted leave exists for this employee.\nPlease check for the leave ({}) for more details.'
                        ).format(check_forecasted_leave.display_name))

                    holiday.forecasted = True
                    leave_balance = holiday.balance_leave if holiday.balance_leave else remaining
                    check_forecasted_leave_days = holiday.number_of_days - leave_balance

                    # Months until leave start
                    no_of_months_to_forecast = int((holiday.date_from.year - date.today().year) * 12 + (holiday.date_from.month - date.today().month)) if holiday.date_from else 0

                    # Pro-rata for the starting month (consistent in days/month units)
                    month_start = holiday.date_from.date().replace(day=1) if holiday.date_from else date.today().replace(day=1)
                    month_days = int(calendar.monthrange(month_start.year, month_start.month)[1])
                    days_in_leave_start = int(((holiday.date_from and holiday.date_from.date()) - month_start).days + 1) if holiday.date_from else 0

                    alloc_per_month = 1.75 if emp.contract_id.annual_leave_days == '21' else 2.5 if emp.contract_id.annual_leave_days == '30' else 0.0
                    prorata_current = (alloc_per_month * days_in_leave_start / month_days) if month_days else 0.0
                    allowed_forecast_days = (no_of_months_to_forecast * alloc_per_month) + prorata_current

                    holiday.forecasted_leave_days = check_forecasted_leave_days
                    total_allowed_leave_days = leave_balance + allowed_forecast_days

                    if check_forecasted_leave_days <= allowed_forecast_days:
                        # store the *cap* so approver sees allowance at start date
                        holiday.forecasted_leave_days = allowed_forecast_days
                    else:
                        holiday.forecasted = True
                        holiday.forecasted_leave_days = allowed_forecast_days
                else:
                    if holiday.state in ['draft', 'confirm']:
                        holiday.forecasted = False
                        holiday.forecasted_leave_days = 0
            else:
                # Non-AL: simple balance check; no forecasting
                remaining, virtual = self._get_balances_v18(emp, lt, check_date_from)

                if float_compare(remaining, 0, precision_digits=2) == -1 or float_compare(virtual, 0, precision_digits=2) == -1:
                    raise ValidationError(
                        _('The number of remaining time off is not sufficient for this time off type.\nPlease also check the time off waiting for validation.')
                    )

    # ------------------------------
    # Forecast allocation creation
    # ------------------------------
    def update_forecasted_leave_allocation(self):
        for rec in self:
            if rec.forecast_approved:
                continue
            annual_leave_id = rec.holiday_status_id or self.env['hr.leave.type'].search([('code', '=', 'AL')], limit=1)
            vals = {
                'name': 'Forecasted Annual Leave Allocation For ' + rec.employee_id.name,
                'holiday_status_id': annual_leave_id.id if annual_leave_id else False,
                'employee_id': rec.employee_id.id,
                                'allocation_type': 'regular',
                'allocation_method': 'manual',
                'number_of_days': rec.forecasted_leave_days,
                'date_from': date.today().replace(day=1),
                'forecasted_leave_allocation': True,
                'forecasted_leave_id': rec.id,
            }
            forecasted_allocation = self.env['hr.leave.allocation'].create(vals)
            # forecasted_allocation.action_confirm()
            forecasted_allocation.action_validate()
            rec.employee_id.forecasted_leave_allocation_days = rec.forecasted_leave_days
            rec.forecasted_allocation_id = forecasted_allocation.id
            rec.forecast_approved = True

    # ------------------------------
    # Approve / Refuse overrides (left mostly intact)
    # ------------------------------
    def action_approve(self):
        res = super(SomersetHrLeaveCustom, self).action_approve()
        if self.forecasted and not self.forecast_approved:
            return {
                'name': _('Confirm'),
                'type': 'ir.actions.act_window',
                'res_model': 'forecast.leave.confirm.wizard',
                'views': [(False, 'form')],
                'target': 'new',
                'context': {
                    'default_leave_id': self.id,
                }
            }
        self.approval_date = date.today()

        # NOTE: dangerous in production to unlink other timesheets. Kept for compatibility.
        timesheet_exists = self.env['account.analytic.line'].search([
            ('employee_id', '=', self.employee_id.id),
            ('holiday_id', '=', False),
            ('date', '>=', self.request_date_from),
            ('date', '<=', self.request_date_to)
        ])
        if timesheet_exists:
            timesheet_exists.unlink()
        return res

    def action_refuse(self):
        result = super(SomersetHrLeaveCustom, self).action_refuse()
        if self.forecast_approved and self.forecasted_allocation_id:
            self.forecast_approved = False
            self.employee_id.forecasted_leave_allocation_days -= self.forecasted_leave_days

            if self.employee_id.forecasted_leave_allocation_days < 0:
                self.forecasted_allocation_id.write({
                    'name': 'Reverted Forecasted Leave Allocation Due to Refuse of Leave ({})'.format(self.display_name),
                    'number_of_days': abs(self.employee_id.forecasted_leave_allocation_days)
                })
                self.employee_id.forecasted_leave_allocation_days = 0
            else:
                self.forecasted_allocation_id.action_refuse()

        # Regenerate deleted timesheets (compatibility with previous behavior)
        work_hours_data = self.employee_id._list_work_time_per_day(
            self.date_from,
            self.date_to,
        )
        for i, (day_date, work_hours_count) in enumerate(work_hours_data[self.employee_id.id]):
            if not self.env['account.analytic.line'].search([
                ('employee_id', '=', self.employee_id.id), ('date', '>=', day_date), ('date', '<=', day_date)
            ], limit=1):
                self.env['account.analytic.line'].sudo().create(self._timesheet_values(day_date))
        return result

    def _timesheet_values(self, day_date):
        project_obj = self.env['project.project'].search([('name', '=', 'Internal')], limit=1)
        self.ensure_one()
        return {
            'name': day_date.strftime('%A'),
            'project_id': project_obj.id,
            'task_id': False,
            'unit_amount': self.employee_id.resource_calendar_id.hours_per_day or 8,
            'user_id': self.employee_id.user_id.id,
            'date': day_date,
            'holiday_id': False,
            'employee_id': self.employee_id.id,
            'company_id': self.employee_id.company_id.id,
        }

    # ------------------------------
    # Remove custom override of number_of_days for Odoo 18 compatibility
    # (Stock hr.leave already computes number_of_days correctly.)
    # ------------------------------
    # NOTE: Your v16 override is intentionally removed here.

    @api.model
    def create(self, vals):
        res = super(SomersetHrLeaveCustom, self).create(vals)
        if res.holiday_status_id.code == 'CL' and res.employee_id.probation_status == 'in_progress':
            raise ValidationError(_("Leave can't be created at this time,The employee hasn't covered his/her probation yet"))
        return res

    def write(self, vals):
        result = super(SomersetHrLeaveCustom, self).write(vals)
        for rec in self:
            if rec.holiday_status_id.code == 'CL' and rec.employee_id.probation_status == 'in_progress':
                raise ValidationError(_("Leave can't be created at this time,The employee hasn't covered his/her probation yet"))
        return result

    # ------------------------------
    # Balances panel (onchange) adapted for Odoo 18
    # ------------------------------
    @api.onchange('holiday_status_id', 'employee_ids', 'employee_id', 'date_from', 'date_to')
    def set_balance_accrued_leaves(self):
        self.is_annual_leave = True if self.holiday_status_id and self.holiday_status_id.code in ['AL', 'Annual', 'AN'] else False
        if self.holiday_status_id and self.employee_id:
            target_date = (self.request_date_from or (self.date_from and self.date_from.date())) or fields.Date.today()

            # Current leave type
            row = self._get_single_type_tuple_v18(self.employee_id, self.holiday_status_id, target_date)
            vals = row[1] if row else {}
            self.balance_leave = vals.get('remaining_leaves', 0.0) or 0.0
            self.leave_accrued = vals.get('max_leaves', 0.0) or 0.0
            self.leaves_taken = vals.get('leaves_taken', 0.0) or 0.0

            # Fetch AL/CL/PH balances consistently by id (Odoo 18)
            leave_types = self.env['hr.leave.type'].search([
                ('code', 'in', ['AL', 'CL', 'PH']),
                ('company_id', 'in', [self.employee_id.company_id.id, False])
            ], order='code asc')
            for lvt in leave_types:
                row = self._get_single_type_tuple_v18(self.employee_id, lvt, target_date)
                vals = row[1] if row else {}
                if lvt.code == 'AL':
                    self.annual_leave_balance = vals.get('remaining_leaves', 0.0) or 0.0
                if lvt.code == 'CL':
                    self.casual_leave_balance = vals.get('remaining_leaves', 0.0) or 0.0
                if lvt.code == 'PH':
                    self.ph_leave_balance = vals.get('remaining_leaves', 0.0) or 0.0


class SomersetForecastLeaveConfirm(models.TransientModel):
    _name = "forecast.leave.confirm.wizard"

    leave_id = fields.Many2one('hr.leave')

    def confirm(self):
        self.leave_id.update_forecasted_leave_allocation()

    def cancel(self):
        self.leave_id.state = 'confirm'
        return {'type': 'ir.actions.act_window_close'}


class SomersetHrCustom(models.Model):
    _inherit = 'hr.employee'

    forecasted_leave_allocation_days = fields.Float('Forecasted Leave Allocation Days', default=0.0, store=True, readonly=True)


class LeaveAllocationSchedules(models.Model):
    _inherit = 'hr.leave.allocation'

    allocation_method = fields.Selection([('manual', 'Manual'), ('scheduler', 'Scheduler')], default='manual')
    forecasted_leave_allocation = fields.Boolean('Is Forecasted?', store=True)
    forecasted_leave_id = fields.Many2one('hr.leave', 'Forecasted Leave')

    def action_refuse(self):
        dec = super(LeaveAllocationSchedules, self).action_refuse()
        if self.forecasted_leave_id and self.forecasted_leave_id.state in ['validate1', 'validate']:
            raise ValidationError(_('You cannot refuse this allocation until the related forecasted leave is cancelled !'))
        return dec

    # --- Utility used by monthly scheduler ---
    def get_total_allocation_days(self, employee_id, allocation_constant, timesheet_date):
        month_start = timesheet_date.replace(day=1)
        current_month_days = calendar.monthrange(month_start.year, month_start.month)[1]
        month_end = month_start + timedelta(days=current_month_days - 1)
        unpaid_leaves = self.env['account.analytic.line'].search_count([
            ('employee_id', '=', employee_id.id),
            ('date', '>=', month_start),
            ('date', '<=', month_end),
            '|', ('holiday_id.holiday_status_id.code', '=', 'PL'), ('holiday_id.holiday_status_id.name', 'ilike', 'Unpaid')
        ])
        total_allocation_days = allocation_constant - ((int(employee_id.contract_id.annual_leave_days or 0) * unpaid_leaves) / 365.0)
        return total_allocation_days

    @api.model
    def annual_leave_allocation(self):
        today = fields.Date.context_today(self)
        month_start = today.replace(day=1)
        month_end = (month_start + relativedelta(months=1)) - relativedelta(days=1)

        cron_log = self.env['leave.allocation.cron.log'].search([
            ('execution_date', '>=', month_start),
            ('execution_date', '<=', month_end),
            ('cron_executed', '=', True)
        ], limit=1)
        if cron_log:
            _logger.info('Cron already executed for the month %s. Skipping allocation.', month_start)
            return True

        employees = self.env['hr.employee'].search([
            ('state', 'not in', ['absconded', 'terminated', 'resigned']),
            ('joining_date', '!=', False)
        ])
        annual_leave = self.env['hr.leave.type'].search(['|', ('code', '=', 'AL'), ('name', 'ilike', 'Annual')], limit=1)

        check_for_resigned = self.env['hr.resignation'].search([('state', '=', 'approved'), ('exit_date', '!=', False), ('exit_date', '<=', today)])
        if check_for_resigned:
            employees -= check_for_resigned.mapped('employee_id')

        for employee in employees:
            existing_sched = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', employee.id),
                ('holiday_status_id', '=', annual_leave.id),
                ('allocation_type', '=', 'regular'),
                ('allocation_method', '=', 'scheduler'),
                ('forecasted_leave_allocation', '=', False),
                ('state', '=', 'validate')
            ], limit=1)

            alloc_per_month = 1.75 if employee.contract_id.annual_leave_days == '21' else 2.5 if employee.contract_id.annual_leave_days == '30' else 0.0
            if not alloc_per_month:
                continue

            vals = {
                'name': 'Annual Leave Scheduled Allocation For ' + employee.name,
                'holiday_status_id': annual_leave.id,
                'employee_id': employee.id,
                                'allocation_type': 'regular',
                'allocation_method': 'scheduler',
            }

            if employee.forecasted_leave_allocation_days == 0:
                if not existing_sched:
                    if employee.joining_date >= today.replace(day=1) and employee.joining_date <= today:
                        # Pro-rata first month from joining
                        month_start = employee.joining_date.replace(day=1)
                        month_days = calendar.monthrange(month_start.year, month_start.month)[1]
                        month_end = month_start + timedelta(days=month_days - 1)
                        delta = (month_end - employee.joining_date).days + 1
                        no_of_days_in_joining = alloc_per_month * (delta / month_days)
                        allocate_days = self.get_total_allocation_days(employee_id=employee, allocation_constant=no_of_days_in_joining, timesheet_date=today)
                        vals['number_of_days'] = allocate_days
                        vals['date_from'] = month_start
                        if allocate_days > 0:
                            rec = self.env['hr.leave.allocation'].create(vals)
                            rec.action_confirm(); rec.action_validate()
                    else:
                        allocate_days = self.get_total_allocation_days(employee_id=employee, allocation_constant=alloc_per_month, timesheet_date=today)
                        vals['number_of_days'] = allocate_days
                        vals['date_from'] = today.replace(day=1)
                        if allocate_days > 0:
                            rec = self.env['hr.leave.allocation'].create(vals)
                            rec.action_confirm(); rec.action_validate()
                else:
                    current_days = existing_sched.number_of_days
                    allocate_days = self.get_total_allocation_days(employee_id=employee, allocation_constant=alloc_per_month, timesheet_date=today)
                    existing_sched.write({'number_of_days': current_days + allocate_days})
            else:
                # settle forecast debt first
                if not existing_sched:
                    if employee.joining_date >= today.replace(day=1) and employee.joining_date <= today:
                        month_start = employee.joining_date.replace(day=1)
                        month_days = calendar.monthrange(month_start.year, month_start.month)[1]
                        month_end = month_start + timedelta(days=month_days - 1)
                        delta = (month_end - employee.joining_date).days + 1
                        no_of_days_in_joining = alloc_per_month * (delta / month_days)
                        allocate_days = self.get_total_allocation_days(employee_id=employee, allocation_constant=no_of_days_in_joining, timesheet_date=today)
                        employee.forecasted_leave_allocation_days -= allocate_days
                        if employee.forecasted_leave_allocation_days < 0:
                            positive_leave = abs(employee.forecasted_leave_allocation_days)
                            vals['number_of_days'] = positive_leave
                            vals['date_from'] = month_start
                            rec = self.env['hr.leave.allocation'].create(vals)
                            rec.action_confirm(); rec.action_validate()
                            employee.forecasted_leave_allocation_days = 0
                    else:
                        allocate_days = self.get_total_allocation_days(employee_id=employee, allocation_constant=alloc_per_month, timesheet_date=today)
                        employee.forecasted_leave_allocation_days -= allocate_days
                        if employee.forecasted_leave_allocation_days < 0:
                            positive_leave = abs(employee.forecasted_leave_allocation_days)
                            vals['number_of_days'] = positive_leave
                            vals['date_from'] = today.replace(day=1)
                            rec = self.env['hr.leave.allocation'].create(vals)
                            rec.action_confirm(); rec.action_validate()
                            employee.forecasted_leave_allocation_days = 0
                else:
                    current_days = existing_sched.number_of_days
                    allocate_days = self.get_total_allocation_days(employee_id=employee, allocation_constant=alloc_per_month, timesheet_date=today)
                    employee.forecasted_leave_allocation_days -= allocate_days
                    if employee.forecasted_leave_allocation_days < 0:
                        positive_leave = abs(employee.forecasted_leave_allocation_days)
                        existing_sched.write({'number_of_days': current_days + positive_leave})
                        employee.forecasted_leave_allocation_days = 0

        self.env['leave.allocation.cron.log'].create({
            'execution_date': today,
            'cron_executed': True,
        })
        return True

    # --- Yearly/fixed allocations scheduler (kept as in original, with one fix) ---
    @api.model
    def allocation_scheduler(self):
        employees = self.env['hr.employee'].search([('state', 'not in', ['absconded', 'terminated', 'resigned'])])
        sick_leave = self.env['hr.leave.type'].search([('code', '=', 'SL')], limit=1)
        maternity_leave = self.env['hr.leave.type'].search([('code', '=', 'ML')], limit=1)
        compassionate_leave = self.env['hr.leave.type'].search([('code', '=', 'COMPASSION')], limit=1)
        casual_leave = self.env['hr.leave.type'].search(['|', ('code', '=', 'CL'), ('name', 'ilike', 'Casual')], limit=1)

        year_by_date = date.today().replace(month=1, day=1)

        for employee in employees:
            sick_exist = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', employee.id), ('holiday_status_id.code', '=', 'SL'), ('date_to', '>=', date.today()), ('state', '=', 'validate')
            ])
            maternity_exist = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', employee.id), ('holiday_status_id.code', '=', 'ML'), ('date_to', '>=', date.today()), ('state', '=', 'validate')
            ])

            if employee.joining_date:
                if not employee.joining_date > year_by_date:
                    if not sick_exist:
                        vals = {
                            'employee_id': employee.id,
                                                        'name': 'Sick leave allocation For ' + employee.name,
                            'allocation_type': 'regular',
                            'date_from': date.today().replace(month=1, day=1),
                            'date_to': date.today().replace(month=12, day=31),
                            'allocation_method': 'scheduler',
                            'number_of_days': 42,
                            'holiday_status_id': sick_leave.id,
                        }
                        rec = self.env['hr.leave.allocation'].create(vals); rec.action_confirm(); rec.action_validate()

                    if not maternity_exist and employee.gender == 'female':
                        vals = {
                            'employee_id': employee.id,
                                                        'name': 'Maternity leave allocation For ' + employee.name,
                            'allocation_type': 'regular',
                            'date_from': date.today().replace(month=1, day=1),
                            'date_to': date.today().replace(month=12, day=31),
                            'allocation_method': 'scheduler',
                            'number_of_days': 50,
                            'holiday_status_id': maternity_leave.id,  # FIX: was sick_leave.id
                        }
                        rec = self.env['hr.leave.allocation'].create(vals); rec.action_confirm(); rec.action_validate()
                else:
                    if not sick_exist:
                        vals = {
                            'employee_id': employee.id,
                                                        'name': 'Sick leave allocation From Joining ' + employee.name,
                            'allocation_type': 'regular',
                            'date_from': date.today().replace(month=1, day=1),
                            'date_to': date.today().replace(month=12, day=31),
                            'allocation_method': 'scheduler',
                            'number_of_days': self.calculate_allocation_days(employee=employee, days_per_month=(42 / 12.0)),
                            'holiday_status_id': sick_leave.id,
                        }
                        rec = self.env['hr.leave.allocation'].create(vals); rec.action_confirm(); rec.action_validate()

                    if not maternity_exist and employee.gender == 'female':
                        vals = {
                            'employee_id': employee.id,
                                                        'name': 'Maternity allocation From Joining ' + employee.name,
                            'allocation_type': 'regular',
                            'date_from': date.today().replace(month=1, day=1),
                            'date_to': date.today().replace(month=12, day=31),
                            'allocation_method': 'scheduler',
                            'number_of_days': self.calculate_allocation_days(employee=employee, days_per_month=(50 / 12.0)),
                            'holiday_status_id': maternity_leave.id,  # FIX: was sick_leave.id
                        }
                        rec = self.env['hr.leave.allocation'].create(vals); rec.action_confirm(); rec.action_validate()

            # Compassionate & Casual (no prorata)
            compassionate_exist = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', employee.id), ('holiday_status_id.code', '=', 'COMPASSION'), ('date_to', '>=', date.today()), ('state', '=', 'validate')
            ])
            if not compassionate_exist and compassionate_leave:
                vals = {
                    'employee_id': employee.id,
                                        'name': 'Compassionate leave allocation For ' + employee.name,
                    'allocation_type': 'regular',
                    'date_from': date.today().replace(month=1, day=1),
                    'date_to': date.today().replace(month=12, day=31),
                    'allocation_method': 'scheduler',
                    'number_of_days': 3,
                    'holiday_status_id': compassionate_leave.id,
                }
                rec = self.env['hr.leave.allocation'].create(vals); rec.action_confirm(); rec.action_validate()

            casual_exist = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', employee.id),
                '|', ('holiday_status_id.code', '=', 'CL'), ('holiday_status_id.name', 'ilike', 'Casual'),
                ('date_to', '>=', date.today()), ('state', '=', 'validate')
            ])
            if not casual_exist and casual_leave:
                vals = {
                    'employee_id': employee.id,
                                        'name': 'Casual leave allocation For ' + employee.name,
                    'allocation_type': 'regular',
                    'date_from': date.today().replace(month=1, day=1),
                    'date_to': date.today().replace(month=12, day=31),
                    'allocation_method': 'scheduler',
                    'number_of_days': 3,
                    'holiday_status_id': casual_leave.id,
                }
                rec = self.env['hr.leave.allocation'].create(vals); rec.action_confirm(); rec.action_validate()

    def calculate_allocation_days(self, employee, days_per_month):
        month_start = employee.joining_date.replace(day=1)
        month_days = calendar.monthrange(month_start.year, month_start.month)[1]
        month_end = month_start + timedelta(days=month_days - 1)
        delta = (month_end - employee.joining_date).days + 1
        no_of_days_in_joining = days_per_month * (delta / month_days)
        year_end = employee.joining_date.replace(day=31, month=12)
        num_months = int((year_end.year - employee.joining_date.year) * 12 + (year_end.month - employee.joining_date.month))
        no_of_days = (num_months * days_per_month) + no_of_days_in_joining
        return no_of_days


class encash(models.Model):
    _inherit = 'hr.leave.type'

    encashable = fields.Boolean('Encashable')


class AccrualPlan(models.Model):
    _inherit = 'hr.leave.accrual.plan'

    company_id = fields.Many2one('res.company', string='Company')


class LeaveAllocationCronLog(models.Model):
    _name = 'leave.allocation.cron.log'
    _description = 'Leave Allocation Cron Execution Log'

    execution_date = fields.Date(string='Execution Date', required=True)
    cron_executed = fields.Boolean(string='Cron Executed', default=False)
