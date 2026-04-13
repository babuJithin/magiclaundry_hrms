# -*- coding: utf-8 -*-

from odoo import models, fields, api

class gratuity_custom(models.Model):
    _inherit = 'hr.gratuity'

    current_no_of_leaves = fields.Float('Current Number Of Leaves(paid)', readonly=1,store=True)
    current_leave_amount = fields.Float('Total Leave Amount', readonly=1,store=True)
    final_leave_in_cash = fields.Float('Final Leave In cash')
    comments = fields.Text('Comments')

    # @api.depends('employee_name')
    @api.onchange('employee_name')
    def FinalCashCalculation(self):
        if self.employee_name.joining_date:
            self.joined_date=self.employee_name.joining_date
        leaves = self.env["hr.leave.report"].search([('employee_id', '=', self.employee_name.id)])
        unpaid = sum([i.number_of_days for i in leaves if i.holiday_status_id.encashable == True and i.state=='validate'])
        print('taken unpaid',unpaid)
        contract = self.env['hr.version'].search([('employee_id', '=', self.employee_name.id), ('state', '=', 'open')])
        salary = (contract.wage + contract.transportation_allowance + contract.hra_allowance + contract.food_allowance + contract.fuel_allowance + contract.other_allowance + contract.mobile_allowance)

        if unpaid > 0:
            hours = self.env['hr.version'].search([('employee_id', '=', self.employee_name.id)]).work_hours
            per_hour = self.env['hr.version'].search([('employee_id', '=', self.employee_name.id)]).hourly
            self.current_no_of_leaves = unpaid
            self.current_leave_amount = round(unpaid*(salary/30))
            self.final_leave_in_cash = round(unpaid*(salary/30))
            # vals={'current_no_of_leaves':unpaid,'current_leave_amount':(unpaid*(salary/30))}
            # self.env['hr.gratuity'].search([('employee_name', '=', self.employee_name.id)]).write(vals)
        else:
            self.current_no_of_leaves = 0
            self.current_leave_amount = 0
            self.final_leave_in_cash = 0


