# -*- coding: utf-8 -*-

from odoo import models, fields, api,_
import base64
from odoo import http
from odoo.http import request
import io
import xlsxwriter
import calendar
from calendar import monthrange
from datetime import datetime, date,timedelta
from odoo.exceptions import UserError, ValidationError


class EmployeeRejoin(models.Model):
    _name = 'employee.rejoin'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Employee Rejoin'

    name = fields.Char(string="Reference", default="New", readonly=True)
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
    leave_id = fields.Many2one('hr.leave', string="Leave Id",)
    effective_date = fields.Date(string="Rejoin Date",required=True)
    state = fields.Selection([('process', 'In Draft'),('cancel','Cancelled'), ('done', 'Done'), ], string='Status',
                                        default='process')

    def action_draft(self):
        month_start = self.effective_date.replace(day=1)
        month_days = calendar.monthrange(month_start.year, month_start.month)[1]
        month_end = month_start + timedelta(days=month_days - 1)
        timesheet=self.env['account.analytic.line'].sudo().search([('employee_id','=',self.employee_id.id),('task_id','!=','Time Off'),('date','>=',month_start),('date', '<=', month_end)])
        if timesheet:
            for rec in timesheet:
                rec.employee_id.rejoining_status='suspended'
                rec.sudo().unlink()
        self.state = 'process'

    def action_cancel(self):
        self.state = 'cancel'
        # Delete employee rejoin history
        employee_rejoin_history = self.env['employee.rejoin.history'].search([('employee_rejoin_id', '=', self.id)])
        employee_rejoin_history.unlink()

    def action_done(self):
        self.state = 'done'

        # Create employee rejoin history
        leave = self.leave_id

        print(leave.date_from)
        employee_rejoin_history_vals = {
            'leave_from': leave.request_date_from if not leave.attach_leave_ids else min(leave.request_date_from,leave.attach_leave_ids.sorted(key=lambda lv: lv.request_date_from)[0].request_date_from),
            'leave_to': leave.request_date_to if not leave.attach_leave_ids else max(leave.request_date_to,leave.attach_leave_ids.sorted(key=lambda lv: lv.request_date_from, reverse=True)[0].request_date_to),
            'no_of_days': leave.number_of_days if not leave.attach_leave_ids else leave.number_of_days + sum(leave.attach_leave_ids.mapped('number_of_days')),
            'resumption_date': self.effective_date,
            'leave_type': leave.holiday_status_id.id,
            'employee_id': self.employee_id.id,
            # 'air_ticket': leave.ticket_allocation_id.name,
            'employee_rejoin_id': self.id

        }
        self.env['employee.rejoin.history'].create(employee_rejoin_history_vals)

    @api.model
    def create(self, values):
        values['name'] = self.env['ir.sequence'].get('hr.rejoin.seq') or ' '
        res = super(EmployeeRejoin, self).create(values)
        return res

    def state_activate(self):
         today = fields.Date.today()
         leave = self.env['hr.leave'].sudo().search([('employee_id', '=', self.employee_id.id),('request_date_from','<=',self.effective_date),
                                                     ('request_date_to','>=',self.effective_date)])
         if leave:


             raise ValidationError(
                 'Time off already exists within the date.Please change the date or edit the leave dates')
         else:


             if self.effective_date <= today:
                        self.employee_id.rejoining_status = 'active'
             else:
                    self.employee_id.rejoining_status='suspended'


             return {
                    'name': _('Confirm'),
                    'type': 'ir.actions.act_window',
                    'res_model': 'rejoin.confirm.wizard',
                    'views': [(False, 'form')],
                    'target': 'new',
                    'context': {
                        'default_rejoin_id': self.id,
                    }
                 }



    def check_leave(self):
        for record in self:
            timesheet_with_leave = self.env['account.analytic.line'].search([('employee_id','=',record.employee_id.id),('holiday_id','!=',False)],limit=1,order='date desc')
            if timesheet_with_leave:
                print('timesheet_with_leave',timesheet_with_leave.name)
                leave_end_date = timesheet_with_leave.date
                print('leave_end_date',leave_end_date)
                compare_date = record.effective_date + timedelta(days=-1)
                print('compare_date',compare_date)
                if leave_end_date <= compare_date:
                    delta = compare_date - leave_end_date
                    for dy in range(delta.days + 1):
                        day = leave_end_date + timedelta(days=dy)
                        day_date = day.strftime("%Y-%m-%d")
                        timesheet_obj = self.env['account.analytic.line']
                        timesheet_already_exist = timesheet_obj.search(
                            [('employee_id', '=', record.employee_id.id), ('date', '=', day_date),('holiday_id','=',False),('project_id.name','!=','Global Time Off')],limit=1)
                        if timesheet_already_exist:

                            if not timesheet_already_exist.date.strftime('%A') == 'Friday':
                                timesheet_already_exist.write({'unit_amount': 0.0})


    #### For Somerset ####
    @api.onchange('employee_id')
    def fetch_employee_annual_leave(self):
        for rec in self:
            if rec.employee_id:
                rec.leave_id = self.env['hr.leave'].search([('employee_id','=',rec.employee_id.id),'|',('holiday_status_id.name','ilike','Annual'),('holiday_status_id.code','=','AL'),('state','=','validate')],order='request_date_to desc',limit=1).id or False
                rec.effective_date = rec.leave_id.date_of_resumption or False


class WatadHrEmployeeCustom(models.Model):
    _inherit = 'hr.employee'

    rejoining_status = fields.Selection([('active', 'Active'), ('suspended', 'Suspended')], string='Rejoining Status',
                                        default='active',store=True,track_visibility='always')


    @api.model
    def employee_rejoin_status_scheduler(self):
        today = fields.Date.today()
        for rec in self.env['hr.employee'].search([]):
             leave_obj = self.env['hr.leave'].search([('employee_id','=',985),
                                                      ('request_date_to', '<=', today),
                                                      ('holiday_status_id.code','=','AL'),('state','in',['validate'])])
             print("leave_obj",leave_obj)
             print("name", leave_obj.employee_id.name)
             if leave_obj:
                 print("date to",leave_obj.request_date_to)
                 print("name", leave_obj.employee_id.name)
                 rejoin=self.env['employee.rejoin'].search([('employee_id','=',leave_obj.employee_id.id),
                                                            ('effective_date', '>=', leave_obj.request_date_to),('state','in',['done'])],limit=1)
                 print("rejoin",rejoin)
                 if not rejoin:
                     print("not rejoin")
                     rec.rejoining_status = 'suspended'
                     print(rec.rejoining_status)
                     print(rec.name)

                 else:
                     if rejoin.effective_date <= today:
                         print("elseactive",rejoin.effective_date)
                         rec.rejoining_status = 'active'
             # else:
             #     print("test3")
             #     rec.rejoining_status = 'active'

    @api.model
    def employee_rejoin_status_scheduler(self):
        print("rejoin")
        today = fields.Date.today()
        for rec in self.env['hr.employee'].search([]):
            leave_obj = self.env['hr.leave'].search([('employee_id', '=', rec.id),
                                                     ('request_date_from', '<=', today),
                                                     ('holiday_status_id.code', '=', 'AL'),
                                                     ('state', 'in', ['validate'])], order="request_date_from desc", limit=1)
            if leave_obj:
                rejoin = self.env['employee.rejoin'].search([('employee_id', '=', leave_obj.employee_id.id),
                                                             ('effective_date', '>', leave_obj.request_date_from),
                                                             ('state', 'in', ['done'])], limit=1)
                if not rejoin:
                    print("test1")
                    rec.rejoining_status = 'suspended'
                else:
                    print("test2")
                    if rejoin.effective_date <= today:
                        rec.rejoining_status = 'active'
            # else:
            #     print("test3")
            #     rec.rejoining_status = 'active'


class RejoinConfirm(models.TransientModel):
    _name = "rejoin.confirm.wizard"

    rejoin_id = fields.Many2one('employee.rejoin')

    def confirm(self):
        self.rejoin_id.update_timesheet()

    def cancel(self):
        if not self.rejoin_id.employee_id.rejoining_status == 'suspended':
            self.rejoin_id.employee_id.rejoining_status = 'suspended'

        return {'type': 'ir.actions.act_window_close'}


class HrLeaveCustom(models.Model):
    _inherit = 'hr.leave'

    date_of_resumption = fields.Date('Date of Resumption')
    attach_leave_ids = fields.Many2many(comodel_name="hr.leave", relation="attach_leaves", column1="leave",
                                        column2="attach",
                                        string="Other Leaves")
    destination = fields.Char('Destination')

    # @api.onchange('request_date_to')
    # def update_resumption_date(self):
    #     for rec in self:
    #         if rec.request_date_to:
    #             rec.date_of_resumption = rec.request_date_to + timedelta(days=1)


class EmployeeRejoinHistory(models.Model):
    _name = 'employee.rejoin.history'
    _description = 'Employee Rejoin History'

    leave_from = fields.Date(string="Leave From")
    leave_to = fields.Date(string="Leave To")
    no_of_days = fields.Char(string="No Of Days")
    resumption_date = fields.Date(string="Resumption Date")
    leave_type = fields.Many2one('hr.leave.type', string="Leave Type")
    air_ticket = fields.Char(string="Air Ticket")
    employee_rejoin_id = fields.Many2one('employee.rejoin', string='Employee Rejoin')
    name = fields.Char(string="name")
    description = fields.Char(string="description")
    employee_id = fields.Many2one('hr.employee', string="Employe Name")


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    leave_history_ids = fields.One2many('employee.rejoin.history', 'employee_id', string='Leave History')
    leave_history_count = fields.Integer(
        string='Leave History Count',
        compute='_compute_leave_history_count'
    )

    def _compute_leave_history_count(self):
        for employee in self:
            employee.leave_history_count = len(employee.leave_history_ids)

    # def action_leave_history_view(self):
    #     # create the action to show the view
    #     action = self.env.ref('rejoining_management.action_rejoin_history').read()[0]
    #     # set the domain to show only the leave history for the current employee
    #     action['domain'] = [('employee_id', '=', self.id)]
    #     # set the context to set the default employee filter to the current employee
    #     action['context'] = {'search_default_employee_id': self.id}
    #     return action

