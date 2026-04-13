# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime, date
from odoo.exceptions import ValidationError,UserError
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT
date_format = "%Y-%m-%d"





class HrEmployeeInfo(models.Model):
    _inherit = "hr.employee"
    _order = 'emp_id asc'



    year_of_service = fields.Float(string='Year Of Service',store = True,digits=(12,1))



    @api.model
    def calculate_employee_year_of_service(self):
        employees = self.env['hr.employee'].search([])
        for rec in employees:
            if rec.joining_date:
                today = fields.Date.today()
                print('today', today)
                # num_of_years = (self.joining_date-today).years
                worked_years = round((today - rec.joining_date).days / 365, 1)
                # worked_years = ((today - rec.joining_date).days / 365)

                print('worked', worked_years)

                rec.year_of_service = worked_years
            else:
                print('no join_date')
                rec.year_of_service = 0


class GratuityLines(models.Model):
    _name = 'gratuity_lines'

    gratuity_line_values = fields.Many2one('hr.employee', string='Gratuity Advance Payments')
    date=fields.Date('Date')
    description=fields.Char('Description')
    amount=fields.Float('Gratuity Amount')


# class gratuity_custom(models.Model):
#
#     _inherit = 'hr.gratuity'
#
#     current_no_of_leaves = fields.Float('Current Number Of Leaves(paid)', readonly=1,store=True)
#     current_leave_amount = fields.Float('Total Leave Amount', readonly=1,store=True)
#     final_leave_in_cash = fields.Float('Final Leave In cash')
#     comments = fields.Text('Comments')
#
#     @api.onchange('employee_name')
#     def FinalCashCalculation(self):
#         if self.employee_name.joining_date:
#             self.joined_date = self.employee_name.joining_date
#         leaves = self.env["hr.leave.report"].search([('employee_id', '=', self.employee_name.id)])
#         unpaid = sum(
#             [i.number_of_days for i in leaves if i.holiday_status_id.encashable == True and i.state == 'validate'])
#         print('taken unpaid', unpaid)
#         contract = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id), ('state', '=', 'open')],limit=1)
#         salary = (contract.wage + contract.transportation_allowance + contract.hra_allowance + contract.food_allowance +
#                   # contract.fuel_allowance +
#                   contract.other_allowance
#                   # + contract.mobile_allowance
#                   )
#
#
#         if unpaid > 0:
#             # hours = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id)]).work_hours
#             # per_hour = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id)]).hourly
#             self.current_no_of_leaves = unpaid
#             self.current_leave_amount = round(unpaid * (salary / 30))
#             self.final_leave_in_cash = round(unpaid * (salary / 30))
#             # vals={'current_no_of_leaves':unpaid,'current_leave_amount':(unpaid*(salary/30))}
#             # self.env['hr.gratuity'].search([('employee_name', '=', self.employee_name.id)]).write(vals)
#         else:
#             self.current_no_of_leaves = 0
#             self.current_leave_amount = 0
#             self.final_leave_in_cash = 0

# class encash(models.Model):
#     _inherit='hr.leave.type'
#
#     encashable=fields.Boolean('Encashable')

class GratuityDate(models.Model):
    _inherit = 'hr.employee'

    gratuity_settlement_date = fields.Date('Last Gratuity Settled Date')


class GratuityEmployee(models.Model):
    _inherit = 'hr.employee'

    gratuity_line_ids = fields.One2many('gratuity_lines', 'gratuity_line_values', string='Gratuity Payments', copy=True)
    date=fields.Date('Date')
    description=fields.Char('Description')
    amount=fields.Float('Gratuity Amount')

# class PayrollGratuity(models.Model):
#     _inherit='hr.payslip'
#
#
#     sal_amount = fields.Integer('Salary Amount', compute="total_salary" , store=True)
#
#
#     def total_salary(self):
#         payslips = self.env['hr.payslip'].search([])
#         for i in payslips.line_ids:
#             if i.code == 'NET':
#                 amount = i.total
#                 self.sal_amount = amount



    def action_payslip_done(self):
        self.compute_sheet()
        if self.line_ids:
            payslip_lines=self.line_ids
            for i in payslip_lines:
                if i.code == 'GA':
                    print('\n\n\n\n',payslip_lines)
                    amount=i.total
                    vals = {'date': datetime.now().date(), 'amount': amount}
                    emp = self.employee_id
                    emp.write({'gratuity_line_ids': [(0, 0, vals)]})
        return self.write({'state': 'done'})

class GratuityCalculation(models.Model):
    _inherit = 'hr.version'

    @api.onchange('state')
    def GratuityChange(self):
        if self.state == 'close':
            old_wage=self.wage
            settlement_date = (
                self.env['hr.employee'].search([('id', '=', self.employee_id.id)])).gratuity_settlement_date
            new=self.env['hr.version'].search([('employee_id', '=', self.employee_id.id),('date_start','>',self.date_end)])
            if len(new)>1:
                raise ValidationError(_('There are multiple contracts in New state for this employee'))
            else:
                date = datetime.strptime(str(datetime.now().date()), DEFAULT_SERVER_DATE_FORMAT)
                print("dddddddddddddddddddddddddddddddddddddddddddddddd",date)
                settlement_date = (
                    self.env['hr.employee'].search([('id', '=', self.employee_id.id)])).gratuity_settlement_date
                if settlement_date:
                    joined = settlement_date
                else:
                    joined = (self.env['hr.employee'].search([('id', '=', self.employee_id.id)])).joining_date
                    joined = joined
                join = datetime.strptime(str(joined), DEFAULT_SERVER_DATE_FORMAT)
                worked_years = (datetime.now().year) - int(join.year)
                new_wage = new.wage
                if new:
                    if new_wage < old_wage:
                        if worked_years >= 1:
                            amount = (((old_wage) * int(worked_years) * 15) / 26)
                            # vals = {'date': datetime.now().date(), 'amount': amount}
                            emp = self.employee_id
                            vals = {'employee_name': emp.id, 'joined_date': joined, 'worked_years': worked_years,
                                    'last_month_salary': old_wage, 'gratuity_amount': amount,
                                    'date': datetime.now().date()}
                            self.env['hr.gratuity'].create(vals)
                            gdate = {'gratuity_settlement_date': self.date_end,'amount': amount}
                            self.env['hr.employee'].search([('id', '=', self.employee_id.id)]).write(gdate)
                            # emp.write({'gratuity_line_ids': [(0, 0, vals)]})
                        else:
                            print('##################','Worked year Condition false','####################333')

                    else:
                        join = datetime.strptime(str(joined), DEFAULT_SERVER_DATE_FORMAT)
                        worked_years = (datetime.now().year) - int(join.year)
                        if worked_years >= 1:
                            amount = (((new_wage) * int(worked_years) * 15) / 26)
                            # vals = {'date': datetime.now().date(), 'amount': amount}
                            emp = self.employee_id
                            vals = {'employee_name': emp.id, 'joined_date': joined, 'worked_years': worked_years,
                                    'last_month_salary': new_wage, 'gratuity_amount': amount,
                                    'date': datetime.now().date()}
                            self.env['hr.gratuity'].create(vals)
                            gdate = {'gratuity_settlement_date': self.date_end,'amount': amount}
                            self.env['hr.employee'].search([('id', '=', self.employee_id.id)]).write(gdate)
                            # emp.write({'gratuity_line_ids': [(0, 0, vals)]})


        elif self.state == 'open':
            settlement_date = (
                self.env['hr.employee'].search([('id', '=', self.employee_id.id)])).gratuity_settlement_date
            old=self.env['hr.version'].search([('employee_id', '=', self.employee_id.id),('date_start','>',settlement_date)])
            print(old)

            if old:
                if len(old) > 1:
                    raise ValidationError(_('There are multiple contracts in New state for this employee'))
                else:
                    date = datetime.strptime(str(datetime.now().date()), DEFAULT_SERVER_DATE_FORMAT)
                    settlement_date = (self.env['hr.employee'].search([('id', '=', self.employee_id.id)])).gratuity_settlement_date
                    if settlement_date:
                        joined = settlement_date
                    else:
                        joined = (self.env['hr.employee'].search([('id', '=', self.employee_id.id)])).joining_date
                        joined = joined
                    join = datetime.strptime(str(joined), DEFAULT_SERVER_DATE_FORMAT)
                    worked_years = (datetime.now().year) - int(join.year)
                    old_wage = old.wage
                    new_wage = self.wage
                    if  old.state == 'close':
                        print('######entererd#####')
                        if new_wage < old_wage and worked_years >= 1:
                            amount = (((old_wage) * int(worked_years) * 15) / 26)
                            # vals = {'date': datetime.now().date(), 'amount': amount}
                            emp = self.employee_id
                            vals = {'employee_name': emp.id, 'joined_date': joined, 'worked_years': worked_years,
                                    'last_month_salary': old_wage, 'gratuity_amount': amount,
                                    'date': datetime.now().date()}

                            self.env['hr.gratuity'].create(vals)
                            gdate = {'gratuity_settlement_date': self.date_strat,'amount': amount}
                            self.env['hr.employee'].search([('id', '=', self.employee_id.id)]).write(gdate)
                            # emp.write({'gratuity_line_ids': [(0, 0, vals)]})

                        else:
                            print('####else entered####')
                            join = datetime.strptime(str(joined), DEFAULT_SERVER_DATE_FORMAT)
                            worked_years = (datetime.now().year) - int(join.year)
                            if worked_years >= 1:
                                amount = (((new_wage) * int(worked_years) * 15) / 26)
                                # vals = {'date': datetime.now().date(), 'amount': amount}
                                emp = self.employee_id
                                vals = {'employee_name': emp.id, 'joined_date': joined, 'worked_years': worked_years,
                                        'last_month_salary': new_wage, 'gratuity_amount': amount,
                                        'date': datetime.now().date()}

                                self.env['hr.gratuity'].create(vals)
                                gdate = {'gratuity_settlement_date': self.date_start,'amount':amount}
                                self.env['hr.employee'].search([('id', '=', self.employee_id.id)]).write(gdate)
                                # emp.write({'gratuity_line_ids': [(0, 0, vals)]})