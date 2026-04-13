from odoo import api, fields, models, _
from datetime import datetime


class res_company(models.Model):
    _inherit = 'res.company'

    employer_eid = fields.Char(string='Employer EID')
    payer_eid = fields.Char(string='Payer EID')
    payer_qid = fields.Char(string='Payer QID')
    payer_iban = fields.Char(string='Payer IBAN')
    payer_bank = fields.Many2one('res.bank', string='Payer Bank')


class account_voucher(models.Model):
    _inherit = "account.move"

    compute_in_payroll = fields.Boolean(string='Deduct from Payslip')


class hr_payslip(models.Model):
    _inherit = 'hr.payslip'

    no_of_present_days = fields.Integer(string='Number of Worked days', default=0)

class CustomQatarInherit(models.Model):
    _inherit = 'hr.employee'

    bank_transfer_type = fields.Selection([('pay_card', 'Pay Card'),
                                           ('own_bank', 'Bank Transfer'),
                                           ('cash', 'Cash')], string='Bank Transfer Type', required=True,
                                          default='cash')

class hr_contract(models.Model):
    _inherit = 'hr.version'

    # food_allowance = fields.Float(string='Food Allowance', help="Food Allowance of the employee")

    def get_payslip_basic(self, payslip):
        # print "///////////////EXCE"
        if payslip.no_of_present_days:
            start_date = datetime.strptime(payslip.date_from, "%Y-%m-%d")
            end_date = datetime.strptime(payslip.date_to, "%Y-%m-%d")
            diff_days = (end_date - start_date).days
            total_days = diff_days + 1
            result = (self.wage * payslip.no_of_present_days) / total_days
        else:
            result = self.wage
        return result

    # def get_food_allowance(self, payslip):
    #     if payslip.no_of_present_days:
    #         start_date = datetime.strptime(payslip.date_from, "%Y-%m-%d")
    #         end_date = datetime.strptime(payslip.date_to, "%Y-%m-%d")
    #         diff_days = (end_date - start_date).days
    #         total_days = diff_days + 1
    #         result = (self.food_allowance * payslip.no_of_present_days) / total_days
    #     else:
    #         result = self.food_allowance
    #     return result

    def get_advance_amount(self, payslip):
        employee = self.env['hr.employee'].browse(payslip.employee_id)
        if employee:
            partner_id = employee.address_home_id.id
            payments = self.env['account.move'].search(
                [('partner_id', '=', partner_id), ('compute_in_payroll', '=', True), ('date', '>=', payslip.date_from),
                 ('date', '<=', payslip.date_to)])
            # print payments, "/////////PAYMENTS"
            if payments:
                amount = 0
                for voucher in payments:
                    if voucher.move_id.line_ids:
                        for line in voucher.move_id.line_ids:
                            if line.account_id.user_type_id.type == 'payable' and line.debit and not line.full_reconcile_id and not line.matched_debit_ids and not line.matched_credit_ids:
                                amount += line.debit
                result = amount
            else:
                result = 0
        return result

