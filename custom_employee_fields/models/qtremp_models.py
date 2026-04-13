# -*- coding: utf-8 -*-
import datetime

from odoo import models, fields, api
from odoo.exceptions import UserError


class QtrEmployView(models.Model):
    _inherit = "hr.employee"


    qatar_id = fields.Char(string="Qatar ID")
    qatar_id_expiry = fields.Date(string="Qatar ID Expiry")
    passport_expiry = fields.Date(string="Passport Expiry")
    driving_license = fields.Boolean(string="Driving License?")
    license_no = fields.Char(string='License Number')
    license_expiry = fields.Date(string="License Expiry")
    date_of_landing = fields.Date(string="Date of Arrival")
    health_card_no = fields.Char(string="Health Card Number")
    health_card_expiry = fields.Date(string="Health Card Expiry")
    joining_date = fields.Date(string = 'Joining Date',store=True)
    emp_id = fields.Char(string='Employee Number')
    transfr_typ = fields.Selection([('pay_card', 'Pay Card Transfer'),
                                           ('own_bank', 'Own Bank Transfer'),
                                           ('other_bank', 'Other Bank Transfer'),
                                           ('cash', 'Cash Transfer')], string='Bank Transfer Type')
    state = fields.Selection([('temporary', 'Temporary'),
                                 ('probation', 'Probation'), ('permanent', 'Permanent'),('terminated', 'Terminated'),('resigned', 'Resigned'), ('deported', 'Deported'), ('settled', 'Settled'),
                              ('sponsor changed', 'Sponsor Changed')], 'Status')
    sponsor = fields.Char(string="Sponsor")
    bank_acc_no = fields.Char(string='Bank Account Number')
    bank = fields.Many2one('res.bank', string="Bank")
    transfr_typ = fields.Selection([('pay card', 'Pay Card Transfer'), ('cash', 'Cash Transfer'),
                                    ('own bank', 'Own Bank Transfer'),
                                    ('other bank', 'Other Bank Transfer')], string='Transfer Type')

    category_id = fields.Many2one('employee.category', string='Category')

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        results = []
        if name:
            employees = self.search([('emp_id', operator, name)] + args, limit=limit)
            if not employees:
                employees = self.search([('name', operator, name)] + args, limit=limit)
        else:
            employees = self.search(args, limit=limit)

        for emp in employees:
            display_name = f"{emp.emp_id or ''} - {emp.name}"
            results.append((emp.id, display_name))
        return results


class ResPartnerBankInherit(models.Model):
    _inherit = 'res.partner.bank'

    iban_no = fields.Char(string='IBAN')
    swift_code = fields.Char(string='Swift Code')
    home_branch = fields.Char(string='Home Branch')


class EmployeeCategory(models.Model):
    _name = 'employee.category'
    _description = 'Employee Category'

    name = fields.Char(string='Category Name', required=True)
    eid = fields.Char(string="Employer EID")


# class HrAttendance(models.Model):
#     _inherit = 'hr.attendance'
#
#     department_id = fields.Many2one(
#         related='employee_id.department_id',
#         string="Department",
#         store=True
#     )
#
#     total_department_employees = fields.Integer(
#         string="Total Employees in Department",
#         compute="_compute_total_department_employees",
#         store=False
#     )
#
#     @api.depends('employee_id.department_id')
#     def _compute_total_department_employees(self):
#         for record in self:
#             department = record.employee_id.department_id
#             if department:
#                 record.total_department_employees = self.env['hr.employee'].search_count([
#                     ('department_id', '=', department.id)
#                 ])
#             else:
#                 record.total_department_employees = 0

# class HrContract(models.Model):
# 
#     _inherit = 'hr.contract'
# 
#     ls = fields.Monetary(string='LS', help="LS.")
#     ota = fields.Monetary(string='OTA', help="OTA.")
#     OTH= fields.Monetary(string='OTH', help="OTH.")
#     OTP = fields.Monetary(string='OTP', help="OTH.")
#     annual_leave_days = fields.Selection([('21','21 Days'),('30','30 Days')])
# 
# 