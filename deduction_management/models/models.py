# # -*- coding: utf-8 -*-
#
# import babel
# from datetime import date, datetime, time
# from dateutil.relativedelta import relativedelta
# from pytz import timezone
#
# from odoo import api, fields, models, tools, _
# # from odoo.addons import decimal_precision as dp
# from odoo.addons.base_setup import decimal_precision as dp
# from odoo.exceptions import UserError, ValidationError
# import string
#
# class HrSalaryRule(models.Model):
#     _inherit = 'hr.salary.rule'
#
#     is_earn_deduct = fields.Boolean(string="Earnings and Deduction")
#
# class HrPayslipInput(models.Model):
#     _inherit = 'hr.payslip.input'
#     _description = 'Payslip Input'
#
#     balance = fields.Float(string="Balance")
#     salary_rule_id =fields.Many2one("hr.salary.rule",string="Salary Rule")
#     e_and_d_line_id =fields.Many2one("hr.deduction.line",string="E & D")
#
#
# class InstallmentLine(models.Model):
#     _name = "hr.deduction.line"
#     _description = "Installment Line"
#
#     date = fields.Date(string="Payment Date", required=True)
#     employee_id = fields.Many2one('hr.employee', string="Employee")
#     amount = fields.Float(string="Amount", required=True)
#     paid = fields.Boolean(string="Paid")
#     deduction_id = fields.Many2one('hr.deduction', string="Deduction Ref.")
#     payslip_id = fields.Many2one('hr.payslip', string="Payslip Ref.")
#     state = fields.Selection([
#
#         ('active', 'Active'),
#         ('skip', 'Skip'), ('paid', 'Paid')
#
#     ], string="State", default='active', track_visibility='onchange', copy=False, )
#
#     def action_skip(self):
#         installment_date = []
#         for deductions in self.deduction_id.deduction_lines:
#             print(deductions, deductions.date)
#             installment_date.append(deductions.date)
#         next_installment_date = max(installment_date) + relativedelta(months=1)
#         news_installment = self.env['hr.deduction.line'].create({
#             'date': next_installment_date,
#             'amount': self.amount,
#             'employee_id': self.employee_id.id,
#             'deduction_id': self.deduction_id.id,
#             'state': 'active'})
#         self.write({'state': 'skip'})
#
#
# class Hrdeduction(models.Model):
#     _name = 'hr.deduction'
#     _inherit = ['mail.thread', 'mail.activity.mixin']
#     _description = "Deduction Management"
#
#     @api.model
#     def default_get(self, field_list):
#         result = super(Hrdeduction, self).default_get(field_list)
#         if result.get('user_id'):
#             ts_user_id = result['user_id']
#         else:
#             ts_user_id = self.env.context.get('user_id', self.env.user.id)
#             result['employee_id'] = self.env['hr.employee'].search([('user_id', '=', ts_user_id)], limit=1).id
#         return result
#
#
#     def _compute_deduction_amount(self):
#         total_paid = 0.0
#         for deduction in self:
#             for line in deduction.deduction_lines:
#                 if line.paid:
#                     total_paid += line.amount
#             balance_amount = deduction.deduction_amount - total_paid
#             self.total_amount = deduction.deduction_amount
#             self.balance_amount = balance_amount
#             self.total_paid_amount = total_paid
#
#     name = fields.Char(string="Reference", default="New", readonly=True)
#     date = fields.Date(string="Date", default=fields.Date.today(), readonly=True)
#     employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
#     contract_id = fields.Many2one('hr.contract', string="Contract", required=True)
#     deduction_rule_id = fields.Many2one('hr.salary.rule', string="Deduction",
#                                         domain=[('category_id.code', '=', 'DED'), ('is_earn_deduct', '=', True)])
#     allowance_rule_id = fields.Many2one('hr.salary.rule', string="Allowance",
#                                         domain=[('category_id.code', '=', 'ALW'), ('is_earn_deduct', '=', True)])
#     deduction = fields.Selection([('traffic_violation', 'Traffic Violation'),
#                                   ('insurance_deduction', 'Insurance Deduction'),
#                                   ('food_deduction', 'Food Deduction'),
#                                   ('car_accident_deduction', 'Car Accident Deduction'),
#                                   ('family_visa_deduction', 'Family Visa Deduction'),
#                                   ('ticket_deduction', 'Ticket Deduction'),
#                                   ('safety_violation', 'Safety Violation'),
#                                   ('warning_deduction', 'Warning Deduction'),
#                                   ('accomodation_deduction', 'Accomodation Deduction'),
#                                   ('arrears_deduction', 'Arrears Deduction')])
#
#     earnings = fields.Selection([('telephone_allowance', 'Telephone Allowance'),
#                                  ('air_ticket_reimbusment', 'Air Ticket Reimbusment'),
#                                  ('bonus_paid', 'Bonus Paid'),
#                                  ('esob_paid', 'ESOB Paid'), ])
#
#     type = fields.Selection([('earnings', 'Earnings'), ('deductions', 'Deductions')], 'Type', default='deductions', )
#     # emp_no = fields.Char(string="Emp.No", related='employee_id.emp_id', store=True)
#
#     department_id = fields.Many2one('hr.department', related="employee_id.department_id", readonly=True,
#                                     string="Department")
#     installment = fields.Integer(string="No Of Installments", default=1)
#     payment_date = fields.Date(string="Payment Start Date", required=True, default=fields.Date.today())
#     deduction_lines = fields.One2many('hr.deduction.line', 'deduction_id', string="Deduction Line", index=True)
#
#     company_id = fields.Many2one('res.company', 'Company', readonly=True,
#
#                                  )
#     currency_id = fields.Many2one('res.currency', string='Currency', required=True,
#                                   default=lambda self: self.env.user.company_id.currency_id)
#     job_position = fields.Many2one('hr.job', related="employee_id.job_id", readonly=True, string="Job Position")
#     deduction_amount = fields.Float(string="Amount", required=True)
#     total_amount = fields.Float(string="Total Amount", readonly=True, compute='_compute_deduction_amount')
#     balance_amount = fields.Float(string="Balance Amount", compute='_compute_deduction_amount')
#     total_paid_amount = fields.Float(string="Total Paid Amount", compute='_compute_deduction_amount')
#
#
#     state = fields.Selection([
#         ('draft', 'Draft'),
#         ('validate', 'Validated'),
#         ('approve', 'Approved'),
#         ('refuse', 'Refused'),
#         ('cancel', 'Canceled'),
#     ], string="State", default='draft', track_visibility='onchange', copy=False, )
#
#     @api.onchange('employee_id')
#     def change_employee(self):
#         self.contract_id = self.employee_id.contract_id.id
#         if self.allowance_rule_id:
#             self.allowance_rule_id = False
#         if self.deduction_rule_id:
#             self.deduction_rule_id = False
#
#     @api.onchange('deduction_rule_id', 'allowance_rule_id', 'employee_id')
#     def employee_ids_earnings_deductions(self):
#         if self.employee_id:
#             return {'domain': {
#                 'deduction_rule_id': [('category_id.code', '=', 'DED'), ('is_earn_deduct', '=', True),
#                                       # ('company_id', '=', self.employee_id.company_id.id)
#                                       ],
#                 'allowance_rule_id': [('category_id.code', '=', 'ALW'), ('is_earn_deduct', '=', True),
#                                       # ('company_id', '=', self.employee_id.company_id.id)
#                                       ]
#             }}
#         else:
#             return {'domain': {
#                 'deduction_rule_id': [('active', '=', False), ('category_id.code', '=', 'DED'),
#                                       ('is_earn_deduct', '=', True),
#                                       ],
#                 'allowance_rule_id': [('active', '=', False), ('category_id.code', '=', 'ALW'),
#                                       ('is_earn_deduct', '=', True),
#                                       ]
#             }}
#
#     @api.model
#     def create(self, values):
#         values['name'] = self.env['ir.sequence'].get('hr.deduction.seq') or ' '
#         res = super(Hrdeduction, self).create(values)
#         return res
#
#     def action_validate(self):
#         self.write({'state': 'validate'})
#
#     def action_draft(self):
#         self.write({'state': 'draft'})
#
#     def action_approve(self):
#         for data in self:
#             if not data.deduction_lines:
#                 raise ValidationError(_("Please Compute installment"))
#             else:
#                 self.write({'state': 'approve'})
#
#     def action_refuse(self):
#         return self.write({'state': 'refuse'})
#
#
#     def action_cancel(self):
#         self.write({'state': 'cancel'})
#
#
#     def unlink(self):
#         for deduction in self:
#             if deduction.state not in ('draft', 'cancel'):
#                 raise UserError(
#                     'You cannot delete a deduction which is not in draft or cancelled state')
#         return super(Hrdeduction, self).unlink()
#
#
#     def compute_installment(self):
#         """This automatically create the installment the employee need to pay to
#         company based on payment start date and the no of installments.
#             """
#         for deduction in self:
#             deduction.deduction_lines.unlink()
#             date_start = datetime.strptime(str(deduction.payment_date), '%Y-%m-%d')
#             amount = deduction.deduction_amount / deduction.installment
#             for i in range(1, deduction.installment + 1):
#                 self.env['hr.deduction.line'].create({
#                     'date': date_start,
#                     'amount': amount,
#                     'employee_id': deduction.employee_id.id,
#                     'deduction_id': deduction.id})
#                 date_start = date_start + relativedelta(months=1)
#         return True
#
#
# class HrPayslipDeduction(models.Model):
#     _inherit = 'hr.payslip'
#
#     @api.onchange('employee_id', 'date_from', 'date_to')
#     def onchange_employee(self):
#         print('##################3')
#         self.ensure_one()
#         if (not self.employee_id) or (not self.date_from) or (not self.date_to):
#             return
#         employee = self.employee_id
#         date_from = self.date_from
#         date_to = self.date_to
#         contract_ids = []
#
#         ttyme = datetime.combine(fields.Date.from_string(date_from), time.min)
#         locale = self.env.context.get('lang') or 'en_US'
#         self.name = _('Salary Slip of %s for %s') % (employee.name, tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)))
#         self.company_id = employee.company_id
#
#         if not self.env.context.get('contract') or not self.contract_id:
#             contract_ids = self.get_contract(employee, date_from, date_to)
#             if not contract_ids:
#                 return
#             self.contract_id = self.env['hr.contract'].browse(contract_ids[0])
#
#         if not self.contract_id.struct_id:
#             return
#         self.struct_id = self.contract_id.struct_id
#
#         #computation of the salary input
#         contracts = self.env['hr.contract'].browse(contract_ids)
#         if contracts:
#             worked_days_line_ids = self.get_worked_day_lines(contracts, date_from, date_to)
#             worked_days_lines = self.worked_days_line_ids.browse([])
#             for r in worked_days_line_ids:
#                 worked_days_lines += worked_days_lines.new(r)
#             self.worked_days_line_ids = worked_days_lines
#
#             input_line_ids = self.get_inputs(contracts, date_from, date_to)
#             input_lines = self.input_line_ids.browse([])
#             for r in input_line_ids:
#                 input_lines += input_lines.new(r)
#             self.input_line_ids = input_lines
#
#             deduction = self.env['hr.deduction'].search(
#                 [('employee_id', '=', self.employee_id.id), ('state', 'in', ['validate','approve'])])
#             print("ded",deduction)
#             for d in deduction:
#                 total_paid = 0.0
#                 for i in d.deduction_lines:
#                     if i.state == 'active' or i.state == 'paid':
#                         if i.paid:
#                             total_paid += i.amount
#                         if i.date >= self.date_from and i.date <= self.date_to:
#                             if total_paid == 0.0:
#                                 balance_amount = d.deduction_amount - i.amount
#                             elif total_paid != 0.0:
#                                 balance_amount = d.deduction_amount - total_paid
#                             if d.contract_id and d.type == 'deductions' and d.deduction_rule_id and d.deduction_rule_id.active:
#                                 print("wrte")
#                                 val = {'name': d.deduction_rule_id.name or '', 'code': d.deduction_rule_id.code or '',
#                                        'amount': i.amount,
#                                        'contract_id': d.contract_id.id,
#                                        'balance': balance_amount,
#                                        'salary_rule_id': d.deduction_rule_id.id,
#                                        'e_and_d_line_id': i.id,
#                                        }
#                                 self.write({'input_line_ids': [(0, 0, val)]})
#                             elif d.contract_id and d.type == 'earnings' and d.allowance_rule_id and d.allowance_rule_id.active:
#                                 val = {'name': d.allowance_rule_id.name or '', 'code': d.allowance_rule_id.code or '',
#                                        'amount': i.amount, 'salary_rule_id': d.allowance_rule_id.id,
#                                        'contract_id': d.contract_id.id, 'balance': balance_amount,
#                                        'e_and_d_line_id': i.id, }
#                                 self.write({'input_line_ids': [(0, 0, val)]})
#
#             return
#
#
#     # @api.onchange('employee_id','date_from','date_to')
#     # def onchange_employee_id_ded(self):
#     #     print('dsdfgregth')
#     #     for record in self:
#     #         record.input_line_ids.unlink()
#     #         deduction = self.env['hr.deduction'].search(
#     #             [('employee_id', '=', record.employee_id.id), ('state', '=', 'validate')])
#     #         for d in deduction:
#     #             total_paid = 0.0
#     #             for i in d.deduction_lines:
#     #                 if i.state == 'active' or i.state == 'paid':
#     #                     if i.paid:
#     #                         total_paid += i.amount
#     #                     if i.date >= record.date_from and i.date <= record.date_to:
#     #                         if total_paid == 0.0:
#     #                             balance_amount = d.deduction_amount - i.amount
#     #                         elif total_paid != 0.0:
#     #                             balance_amount = d.deduction_amount - total_paid
#     #                         if d.contract_id and d.type == 'deductions' and d.deduction_rule_id:
#     #                             val = {'name': d.deduction_rule_id.name or '', 'code': d.deduction_rule_id.code or '',
#     #                                    'amount': i.amount,
#     #                                    'contract_id': d.contract_id.id,
#     #                                    'balance': balance_amount,
#     #                                    'salary_rule_id': d.deduction_rule_id.id,
#     #                                    'e_and_d_line_id': i.id,
#     #                                    }
#     #                             record.write({'input_line_ids': [(0, 0, val)]})
#     #                         elif d.contract_id and d.type == 'earnings' and d.allowance_rule_id:
#     #                             val = {'name': d.allowance_rule_id.name or '', 'code': d.allowance_rule_id.code or '',
#     #                                    'amount': i.amount, 'salary_rule_id': d.allowance_rule_id.id,
#     #                                    'contract_id': d.contract_id.id, 'balance': balance_amount,
#     #                                    'e_and_d_line_id': i.id,}
#     #                             record.write({'input_line_ids': [(0, 0, val)]})
#
#
#
#     def compute_sheet(self):
#         for record in self:
#             record.onchange_employee()
#             result = super(HrPayslipDeduction, record).compute_sheet()
#             for inp in record.input_line_ids:
#                 if inp.e_and_d_line_id:
#                     inp.e_and_d_line_id.write({'state': 'paid',
#                                                'paid': True})
#             return result
#
#
#
# class EarnDedElements(models.Model):
#     _name = "earn.ded.elements"
#     _description = "E&D Elements"
#
#     name = fields.Char(string="Name")
#     short_code = fields.Char('Code',copy=False)
#     salary_struct_id = fields.Many2one('hr.payroll.structure', string="Structure")
#     element_type = fields.Selection([('earn', 'Earnings'),('ded', 'Deduction')])
#     rule_id = fields.Many2one('hr.salary.rule', string="Rule Id",copy=False)
#     active = fields.Boolean('Active')
#
#     #### HIDE EDIT BUTTON ON CONDITION ####
#     # x_css = fields.Html(
#     #     sanitize=False,
#     #     compute='_compute_css',
#     #     store=False,
#     # )
#
#     # def _compute_css(self):
#     #     for rec in self:
#     #         # To Remove Edit Option
#     #         if rec.active:
#     #             rec.x_css = '<style>.o_form_button_edit {display: none !important;}</style>'
#     #         else:
#     #             rec.x_css = False
#
#     _sql_constraints = [
#         ('unique_short_code', 'unique(short_code)', 'The code must be unique!'),
#     ]
#
#
#     @api.onchange('short_code')
#     def set_caps(self):
#         for rec in self:
#             # rec.short_code = string.capwords(rec.short_code) if rec.short_code else False
#             if rec.short_code:
#                 upper_case_short_code = rec.short_code.upper()
#                 if self.search([('short_code','=',upper_case_short_code)],limit=1):
#                     raise UserError(
#                         'This code has been already assigned with an element..Please try another one !!')
#                 else:
#                     rec.short_code = upper_case_short_code
#
#
#     def apply_rule(self):
#         rule_cat_domain = [('code', '=', 'DED')] if self.element_type == 'ded' else [('code', '=', 'ALW')]
#         rule_cat_id = self.env['hr.salary.rule.category'].search(rule_cat_domain, limit=1)
#         code = self.short_code
#         operator = '-' if self.element_type == 'ded' else '+'
#         python_expression = 'result = inputs.{} and {} (inputs.{}.amount)'.format(code, operator, code)
#         vals = {
#             'name': self.name,
#             'category_id': rule_cat_id.id,
#             'code': code,
#             'active': True,
#             'is_earn_deduct': True,
#             'amount_select': 'code',
#             'amount_python_compute': python_expression,
#         }
#         if not self.rule_id:
#             salary_rule_exist = self.env['hr.salary.rule'].search([('code', '=', self.short_code)], limit=1)
#             if not salary_rule_exist:
#                 rule_id=self.env['hr.salary.rule'].create(vals)
#                 self.rule_id=rule_id.id
#                 self.salary_struct_id.rule_ids = [(4,self.rule_id.id)]
#             else:
#                 self.rule_id = salary_rule_exist.id
#                 self.salary_struct_id.rule_ids = [(4,self.rule_id.id)]
#         else:
#             if not self.short_code == self.rule_id.code or not self.check_rule_match():
#                 self.rule_id.write(vals)
#             if not self.rule_id.active:
#                 self.rule_id.active = True
#             if not self.rule_id.id in self.salary_struct_id.rule_ids.ids:
#                 self.salary_struct_id.rule_ids = [(4, self.rule_id.id)]
#         try:
#             self.active = True if not self.active else False
#         except Exception as e:
#             return e
#
#     def copy(self, default=None):
#         default = dict(default or {})
#         default.update(name=_("%s (copy)") % self.name)
#         return super().copy(default)
#
#     def check_rule_match(self):
#         if self.rule_id:
#             if self.element_type == 'earn' and self.rule_id.category_id.code == 'ALW' or self.element_type == 'ded' and self.rule_id.category_id.code == 'DED':
#                 return True
#             else:
#                 return False
#
#     def disable_rule(self):
#         for rec in self:
#             rec.rule_id.active = False
#             rec.active = False
#
#
#     def action_archive(self):
#         self.rule_id.active = False
#         return super(EarnDedElements, self).action_archive()
#
#     def action_unarchive(self):
#         [rec.apply_rule() for rec in self]
#         return super(EarnDedElements, self).action_unarchive()
#
#
#
#
# -*- coding: utf-8 -*-

import babel
from datetime import date, datetime, time
from dateutil.relativedelta import relativedelta
from pytz import timezone

from odoo import api, fields, models, tools, _
from odoo.exceptions import UserError, ValidationError


class HrSalaryRule(models.Model):
    _inherit = 'hr.salary.rule'

    is_earn_deduct = fields.Boolean(string="Earnings and Deduction")


class HrPayslipInput(models.Model):
    _inherit = 'hr.payslip.input'
    _description = 'Payslip Input'

    balance = fields.Float(string="Balance")
    salary_rule_id = fields.Many2one("hr.salary.rule", string="Salary Rule")
    e_and_d_line_id = fields.Many2one("hr.deduction.line", string="E & D")


class InstallmentLine(models.Model):
    _name = "hr.deduction.line"
    _description = "Installment Line"

    date = fields.Date(string="Payment Date", required=True)
    employee_id = fields.Many2one('hr.employee', string="Employee")
    amount = fields.Float(string="Amount", required=True)
    paid = fields.Boolean(string="Paid")
    deduction_id = fields.Many2one('hr.deduction', string="Deduction Ref.")
    payslip_id = fields.Many2one('hr.payslip', string="Payslip Ref.")
    state = fields.Selection([
        ('active', 'Active'),
        ('skip', 'Skip'),
        ('paid', 'Paid')
    ], string="State", default='active', tracking=True, copy=False)

    def action_skip(self):
        installment_date = []
        for deductions in self.deduction_id.deduction_lines:
            print(deductions, deductions.date)
            installment_date.append(deductions.date)
        next_installment_date = max(installment_date) + relativedelta(months=1)
        self.env['hr.deduction.line'].create({
            'date': next_installment_date,
            'amount': self.amount,
            'employee_id': self.employee_id.id,
            'deduction_id': self.deduction_id.id,
            'state': 'active'
        })
        self.write({'state': 'skip'})


class Hrdeduction(models.Model):
    _name = 'hr.deduction'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Deduction Management"

    @api.model
    def default_get(self, field_list):
        result = super(Hrdeduction, self).default_get(field_list)
        if result.get('user_id'):
            ts_user_id = result['user_id']
        else:
            ts_user_id = self.env.context.get('user_id', self.env.user.id)
            result['employee_id'] = self.env['hr.employee'].search(
                [('user_id', '=', ts_user_id)], limit=1).id
        return result

    def _compute_deduction_amount(self):
        total_paid = 0.0
        for deduction in self:
            for line in deduction.deduction_lines:
                if line.paid:
                    total_paid += line.amount
            balance_amount = deduction.deduction_amount - total_paid
            self.total_amount = deduction.deduction_amount
            self.balance_amount = balance_amount
            self.total_paid_amount = total_paid

    name = fields.Char(string="Reference", default="New", readonly=True)
    date = fields.Date(string="Date", default=fields.Date.today(), readonly=True)
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
    contract_id = fields.Many2one('hr.version', string="Contract", required=True)
    deduction_rule_id = fields.Many2one(
        'hr.salary.rule', string="Deduction",
        domain=[('category_id.code', '=', 'DED'), ('is_earn_deduct', '=', True)])
    allowance_rule_id = fields.Many2one(
        'hr.salary.rule', string="Allowance",
        domain=[('category_id.code', '=', 'ALW'), ('is_earn_deduct', '=', True)])
    deduction = fields.Selection([
        ('traffic_violation', 'Traffic Violation'),
        ('insurance_deduction', 'Insurance Deduction'),
        ('food_deduction', 'Food Deduction'),
        ('car_accident_deduction', 'Car Accident Deduction'),
        ('family_visa_deduction', 'Family Visa Deduction'),
        ('ticket_deduction', 'Ticket Deduction'),
        ('safety_violation', 'Safety Violation'),
        ('warning_deduction', 'Warning Deduction'),
        ('accomodation_deduction', 'Accomodation Deduction'),
        ('arrears_deduction', 'Arrears Deduction')
    ])
    earnings = fields.Selection([
        ('telephone_allowance', 'Telephone Allowance'),
        ('air_ticket_reimbusment', 'Air Ticket Reimbusment'),
        ('bonus_paid', 'Bonus Paid'),
        ('esob_paid', 'ESOB Paid'),
    ])
    type = fields.Selection(
        [('earnings', 'Earnings'), ('deductions', 'Deductions')],
        'Type', default='deductions')
    department_id = fields.Many2one(
        'hr.department', related="employee_id.department_id",
        readonly=True, string="Department")
    installment = fields.Integer(string="No Of Installments", default=1)
    payment_date = fields.Date(
        string="Payment Start Date", required=True, default=fields.Date.today())
    deduction_lines = fields.One2many(
        'hr.deduction.line', 'deduction_id', string="Deduction Line", index=True)
    company_id = fields.Many2one('res.company', 'Company', readonly=True)
    currency_id = fields.Many2one(
        'res.currency', string='Currency', required=True,
        default=lambda self: self.env.user.company_id.currency_id)
    job_position = fields.Many2one(
        'hr.job', related="employee_id.job_id", readonly=True, string="Job Position")
    deduction_amount = fields.Float(string="Amount", required=True)
    total_amount = fields.Float(string="Total Amount", readonly=True, compute='_compute_deduction_amount')
    balance_amount = fields.Float(string="Balance Amount", compute='_compute_deduction_amount')
    total_paid_amount = fields.Float(string="Total Paid Amount", compute='_compute_deduction_amount')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validate', 'Validated'),
        ('approve', 'Approved'),
        ('refuse', 'Refused'),
        ('cancel', 'Canceled'),
    ], string="State", default='draft', tracking=True, copy=False)

    @api.onchange('employee_id')
    def change_employee(self):
        self.contract_id = self.employee_id.contract_id.id
        if self.allowance_rule_id:
            self.allowance_rule_id = False
        if self.deduction_rule_id:
            self.deduction_rule_id = False

    @api.onchange('deduction_rule_id', 'allowance_rule_id', 'employee_id')
    def employee_ids_earnings_deductions(self):
        if self.employee_id:
            return {'domain': {
                'deduction_rule_id': [('category_id.code', '=', 'DED'), ('is_earn_deduct', '=', True)],
                'allowance_rule_id': [('category_id.code', '=', 'ALW'), ('is_earn_deduct', '=', True)]
            }}
        else:
            return {'domain': {
                'deduction_rule_id': [('active', '=', False), ('category_id.code', '=', 'DED'),
                                      ('is_earn_deduct', '=', True)],
                'allowance_rule_id': [('active', '=', False), ('category_id.code', '=', 'ALW'),
                                      ('is_earn_deduct', '=', True)]
            }}

    @api.model
    def create(self, values):
        values['name'] = self.env['ir.sequence'].get('hr.deduction.seq') or ' '
        res = super(Hrdeduction, self).create(values)
        return res

    def action_validate(self):
        self.write({'state': 'validate'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_approve(self):
        for data in self:
            if not data.deduction_lines:
                raise ValidationError(_("Please Compute installment"))
            else:
                self.write({'state': 'approve'})

    def action_refuse(self):
        return self.write({'state': 'refuse'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def unlink(self):
        for deduction in self:
            if deduction.state not in ('draft', 'cancel'):
                raise UserError(
                    'You cannot delete a deduction which is not in draft or cancelled state')
        return super(Hrdeduction, self).unlink()

    def compute_installment(self):
        """This automatically create the installment the employee need to pay to
        company based on payment start date and the no of installments.
        """
        for deduction in self:
            deduction.deduction_lines.unlink()
            date_start = datetime.strptime(str(deduction.payment_date), '%Y-%m-%d')
            amount = deduction.deduction_amount / deduction.installment
            for i in range(1, deduction.installment + 1):
                self.env['hr.deduction.line'].create({
                    'date': date_start,
                    'amount': amount,
                    'employee_id': deduction.employee_id.id,
                    'deduction_id': deduction.id
                })
                date_start = date_start + relativedelta(months=1)
        return True


class HrPayslipDeduction(models.Model):
    _inherit = 'hr.payslip'

    @api.onchange('employee_id', 'date_from', 'date_to')
    def onchange_employee(self):
        print('##################3')
        self.ensure_one()
        if (not self.employee_id) or (not self.date_from) or (not self.date_to):
            return
        employee = self.employee_id
        date_from = self.date_from
        date_to = self.date_to
        contract_ids = []

        ttyme = datetime.combine(fields.Date.from_string(date_from), time.min)
        locale = self.env.context.get('lang') or 'en_US'
        self.name = _('Salary Slip of %s for %s') % (
            employee.name,
            tools.ustr(babel.dates.format_date(date=ttyme, format='MMMM-y', locale=locale)))
        self.company_id = employee.company_id

        if not self.env.context.get('contract') or not self.contract_id:
            contract_ids = self.get_contract(employee, date_from, date_to)
            if not contract_ids:
                return
            self.contract_id = self.env['hr.version'].browse(contract_ids[0])

        if not self.contract_id.struct_id:
            return
        self.struct_id = self.contract_id.struct_id

        # computation of the salary input
        contracts = self.env['hr.version'].browse(contract_ids)
        if contracts:
            worked_days_line_ids = self.get_worked_day_lines(contracts, date_from, date_to)
            worked_days_lines = self.worked_days_line_ids.browse([])
            for r in worked_days_line_ids:
                worked_days_lines += worked_days_lines.new(r)
            self.worked_days_line_ids = worked_days_lines

            input_line_ids = self.get_inputs(contracts, date_from, date_to)
            input_lines = self.input_line_ids.browse([])
            for r in input_line_ids:
                input_lines += input_lines.new(r)
            self.input_line_ids = input_lines

            deduction = self.env['hr.deduction'].search(
                [('employee_id', '=', self.employee_id.id), ('state', 'in', ['validate', 'approve'])])
            print("ded", deduction)
            for d in deduction:
                total_paid = 0.0
                for i in d.deduction_lines:
                    if i.state == 'active' or i.state == 'paid':
                        if i.paid:
                            total_paid += i.amount
                        if i.date >= self.date_from and i.date <= self.date_to:
                            if total_paid == 0.0:
                                balance_amount = d.deduction_amount - i.amount
                            elif total_paid != 0.0:
                                balance_amount = d.deduction_amount - total_paid
                            if d.contract_id and d.type == 'deductions' and d.deduction_rule_id and d.deduction_rule_id.active:
                                print("wrte")
                                val = {
                                    'name': d.deduction_rule_id.name or '',
                                    'code': d.deduction_rule_id.code or '',
                                    'amount': i.amount,
                                    'contract_id': d.contract_id.id,
                                    'balance': balance_amount,
                                    'salary_rule_id': d.deduction_rule_id.id,
                                    'e_and_d_line_id': i.id,
                                }
                                self.write({'input_line_ids': [(0, 0, val)]})
                            elif d.contract_id and d.type == 'earnings' and d.allowance_rule_id and d.allowance_rule_id.active:
                                val = {
                                    'name': d.allowance_rule_id.name or '',
                                    'code': d.allowance_rule_id.code or '',
                                    'amount': i.amount,
                                    'salary_rule_id': d.allowance_rule_id.id,
                                    'contract_id': d.contract_id.id,
                                    'balance': balance_amount,
                                    'e_and_d_line_id': i.id,
                                }
                                self.write({'input_line_ids': [(0, 0, val)]})
        return

    def compute_sheet(self):
        for record in self:
            record.onchange_employee()
            result = super(HrPayslipDeduction, record).compute_sheet()
            for inp in record.input_line_ids:
                if inp.e_and_d_line_id:
                    inp.e_and_d_line_id.write({'state': 'paid', 'paid': True})
            return result


class EarnDedElements(models.Model):
    _name = "earn.ded.elements"
    _description = "E&D Elements"

    name = fields.Char(string="Name")
    short_code = fields.Char('Code', copy=False)
    salary_struct_id = fields.Many2one('hr.payroll.structure', string="Structure")
    element_type = fields.Selection([('earn', 'Earnings'), ('ded', 'Deduction')])
    rule_id = fields.Many2one('hr.salary.rule', string="Rule Id", copy=False)
    active = fields.Boolean('Active')

    _sql_constraints = [
        ('unique_short_code', 'unique(short_code)', 'The code must be unique!'),
    ]

    @api.onchange('short_code')
    def set_caps(self):
        for rec in self:
            if rec.short_code:
                upper_case_short_code = rec.short_code.upper()
                if self.search([('short_code', '=', upper_case_short_code)], limit=1):
                    raise UserError(
                        'This code has been already assigned with an element. Please try another one!')
                else:
                    rec.short_code = upper_case_short_code

    def apply_rule(self):
        rule_cat_domain = [('code', '=', 'DED')] if self.element_type == 'ded' else [('code', '=', 'ALW')]
        rule_cat_id = self.env['hr.salary.rule.category'].search(rule_cat_domain, limit=1)
        code = self.short_code
        operator = '-' if self.element_type == 'ded' else '+'
        python_expression = 'result = inputs.{} and {} (inputs.{}.amount)'.format(code, operator, code)
        vals = {
            'name': self.name,
            'category_id': rule_cat_id.id,
            'code': code,
            'active': True,
            'is_earn_deduct': True,
            'amount_select': 'code',
            'amount_python_compute': python_expression,
        }
        if not self.rule_id:
            salary_rule_exist = self.env['hr.salary.rule'].search([('code', '=', self.short_code)], limit=1)
            if not salary_rule_exist:
                rule_id = self.env['hr.salary.rule'].create(vals)
                self.rule_id = rule_id.id
                self.salary_struct_id.rule_ids = [(4, self.rule_id.id)]
            else:
                self.rule_id = salary_rule_exist.id
                self.salary_struct_id.rule_ids = [(4, self.rule_id.id)]
        else:
            if not self.short_code == self.rule_id.code or not self.check_rule_match():
                self.rule_id.write(vals)
            if not self.rule_id.active:
                self.rule_id.active = True
            if self.rule_id.id not in self.salary_struct_id.rule_ids.ids:
                self.salary_struct_id.rule_ids = [(4, self.rule_id.id)]
        try:
            self.active = True if not self.active else False
        except Exception as e:
            return e

    def copy(self, default=None):
        default = dict(default or {})
        default.update(name=_("%s (copy)") % self.name)
        return super().copy(default)

    def check_rule_match(self):
        if self.rule_id:
            if (self.element_type == 'earn' and self.rule_id.category_id.code == 'ALW') or \
               (self.element_type == 'ded' and self.rule_id.category_id.code == 'DED'):
                return True
            else:
                return False

    def disable_rule(self):
        for rec in self:
            rec.rule_id.active = False
            rec.active = False

    def action_archive(self):
        self.rule_id.active = False
        return super(EarnDedElements, self).action_archive()

    def action_unarchive(self):
        [rec.apply_rule() for rec in self]
        return super(EarnDedElements, self).action_unarchive()