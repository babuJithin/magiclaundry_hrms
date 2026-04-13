# -*- coding: utf-8 -*-

from odoo import models, fields, _, api
from odoo.exceptions import ValidationError
from datetime import timedelta


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    extended_end_date = fields.Date(
        string="Extended End Date",
        help="Final end date including unpaid extension."
    )
    unpaid_days = fields.Integer(
        string="Unpaid Days",
        compute="_compute_unpaid_days",
        store=True
    )
    parent_leave_id = fields.Many2one('hr.leave', readonly=True, copy=False)
    is_system_generated = fields.Boolean(default=False, readonly=True, copy=False)


    @api.onchange('request_date_from', 'holiday_status_id', 'employee_id')
    def _onchange_auto_end_date(self):
        for leave in self:
            if not leave.request_date_from or not leave.employee_id or not leave.holiday_status_id:
                continue
            if leave.holiday_status_id.code != 'AL':
                continue

            # Fetch balance from allocation data
            days_data = leave.holiday_status_id.get_allocation_data(leave.employee_id)
            balance = 0.0
            employee_data = days_data.get(leave.employee_id, [])
            if employee_data:
                allocation_info = employee_data[0][1]
                balance = allocation_info.get('remaining_leaves', 0.0)

            if balance > 0:
                leave.request_date_to = leave.request_date_from + timedelta(days=int(balance) - 1)


    @api.depends('request_date_to', 'extended_end_date')
    def _compute_unpaid_days(self):
        for leave in self:
            leave.unpaid_days = 0
            if leave.extended_end_date and leave.request_date_to:
                delta = (leave.extended_end_date - leave.request_date_to).days
                leave.unpaid_days = max(0, delta)


    def action_validate(self, check_state=True):
        res = super().action_validate(check_state)

        for leave in self:
            if leave.is_system_generated or leave.holiday_status_id.code != 'AL':
                continue

            extra_days = int(leave.unpaid_days or 0)
            if extra_days <= 0:
                continue

            unpaid_type = self.env['hr.leave.type'].search([('unpaid', '=', True)], limit=1)
            if not unpaid_type:
                raise ValidationError(_("Unpaid Leave type not configured."))

            start_ext = leave.request_date_to + timedelta(days=1)
            end_ext = leave.extended_end_date

            ext_leave = self.create({
                'name': _('Unpaid Leave (Extension) - %s') % (leave.name or ''),
                'employee_id': leave.employee_id.id,
                'holiday_status_id': unpaid_type.id,
                'request_date_from': start_ext,
                'request_date_to': end_ext,
                'parent_leave_id': leave.id,
                'is_system_generated': True,
            })
            ext_leave.action_validate(check_state)

        return res
