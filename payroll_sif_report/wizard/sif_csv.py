# -*- coding: utf-8 -*-
import xlwt
import base64
import calendar
from io import StringIO
from odoo import models, fields, api, _
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as dt
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date
import sys
import csv
import pytz


class SIFCSVReport(models.TransientModel):
    _name = "sif.csv.report"

    year = fields.Char(string='Year', required=True, default=datetime.today().year)
    month = fields.Integer(string='Month', required=True, default=datetime.today().month)
    sif_data = fields.Char('Name', )
    file_name = fields.Binary('SIF CSV Report', readonly=True)
    # select=fields.Selection([('all', 'All'),('individual', 'Individual')], string='Employee Selection')
    company_id = fields.Many2one('res.company', string='SIF Company', default=lambda self: self.env.user.company_id,
                                 required=True)
    employee_id=fields.Many2one('hr.employee',string='Employee')
    bank_transfer_type = fields.Selection([('pay_card', 'Pay Card'),
                                           ('own_bank', 'Bank Transfer'),
                                           ('cash', 'Cash')], string='Bank Transfer Type')

    payslip_type = fields.Selection([('payslip', 'Worker Payslip'),
                                     ], string='Payslip Type', required=True,
                                    default='payslip')

    employee_category_ids = fields.Many2many(
        'employee.category',
        string='Employee Categories',
        domain=[('name', 'not in', ['SHQ', 'QIT'])]
    )
    # payslip_type = fields.Selection([('payslip', 'Worker Payslip'),
    #                                        ('leave', 'Leave Salary')], string='Payslip Type', required=True, default='payslip')
    state = fields.Selection([('choose', 'choose'), ('get', 'get')],
                             default='choose')

    _sql_constraints = [
        ('check', 'CHECK((month in (1,2,3,4,5,6,7,8,9,10,11,12) ))', "Not valid Month")
    ]

    @api.onchange('company_id','month','bank_transfer_type','payslip_type')
    def onchange_copmany_id(self):
        for rec in self:
            return {'domain': {'employee_id': [('company_id', '=', rec.company_id.id)]}}


    def action_sif_report(self):

        file = StringIO()
        csv_text = """Employer EID,File Creation Date,File Creation Time,Payer EID,Payer QID,Payer Bank Short Name,Payer IBAN,Salary Year and Month,Total Salaries,Total records\n"""

        year = int(self.year)
        is_leapyear = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        if is_leapyear:
            month_end_dates = {1: '31', 2: '29', 3: '31', 4: '30', 5: '31', 6: '30', 7: '31', 8: '31', 9: '30',
                               10: '31',
                               11: '30', 12: '31'}
        else:
            month_end_dates = {1: '31', 2: '28', 3: '31', 4: '30', 5: '31', 6: '30', 7: '31', 8: '31', 9: '30',
                               10: '31',
                               11: '30', 12: '31'}

        start_date = str(self.year) + '-' + str(self.month) + '-1'
        print("start_date",start_date)
        end_date = str(self.year) + '-' + str(self.month) + '-' + str(month_end_dates[self.month])

        # --- ORIGINAL payslip domain ---
        domain = [
            ('company_id', '=', self.company_id.id),
            ('date_from', '>=', start_date),
            ('date_from', '<=', end_date),
            ('state', '=', 'done'),
            ('credit_note', '=', False),
            ('employee_id.category_id.name', 'not in', ['SHQ', 'QIT']),
            ('leave_settlement','!=', True)
        ]

        # optional bank transfer filter
        if self.bank_transfer_type:
            domain.append(('employee_id.bank_transfer_type', '=', self.bank_transfer_type))

        # optional category filter
        employer_eid = self.company_id.employer_eid or ''
        if self.employee_category_ids:
            domain.append(('employee_id.category_id', 'in', self.employee_category_ids.ids))
            employer_eid = self.employee_category_ids[0].eid or (self.company_id.employer_eid or '')

        # --- NEW: exclude employees who have any leave-settlement payslip in the period ---
        # (Matches Excel logic but does not change other features or date logic)
        ls_emp_ids = self.env['hr.payslip'].search([
            ('company_id', '=', self.company_id.id),
            ('date_from', '>=', start_date),
            ('date_from', '<=', end_date),
            ('state', '=', 'done'),
            ('credit_note', '=', False),
            ('leave_settlement', '=', True),
        ]).mapped('employee_id.id')
        if ls_emp_ids:
            domain.append(('employee_id', 'not in', ls_emp_ids))
        # --- END NEW ---

        print("end_date", end_date)
        print("domain", domain)
        if self.payslip_type == 'payslip':
            payslip = self.env['hr.payslip'].search(domain).sorted(
                key=lambda a: (a.employee_id.emp_id)
            )
            print("payslip",payslip)
        elif self.select == 'all':
            payslip = self.env['hr.payslip'].search(domain).sorted(
                key=lambda a: (a.employee_id.emp_id)
            )
        else:
            if self.employee_id:
                payslip = self.env['hr.payslip'].search(domain).sorted(
                    key=lambda a: (a.employee_id.emp_id)
                )
            else:
                raise ValidationError(_('Please select the employee.'))

        print('Start',start_date)
        print('End', end_date)
        print('payslips',payslip)
        pay_count = 0
        total_net_salary = 0
        payslip_list = []
        for pay in payslip:
            pay_count += 1
            record_id = str(pay_count).zfill(6)
            qid = pay.employee_id.qatar_id
            visa_id = pay.employee_id.visa_no or ''
            if not qid:
                qid = ''
                visa_id = pay.employee_id.visa_no or ''
            name = pay.employee_id.name
            # bank_name = pay.employee_id.bank.name or ''
            bank_name = pay.employee_id.bank.bic or pay.employee_id.bank.name or ''
            bank_account = pay.employee_id.bank_acc_no or ''
            if pay.contract_id:
                salary_frequency = \
                dict(self.env['hr.contract'].fields_get(allfields=['schedule_pay'])['schedule_pay']['selection'])[
                    pay.contract_id.schedule_pay] or ''
                if self.payslip_type =='leave':
                    working_days = pay.working_days_count
                else:
                    working_days = pay.working_days_count
                if salary_frequency == 'Monthly':
                    salary_frequency='M'
                basic = 0
                extra_income = 0
                extra_hrs = 0
                net_salary = 0
                deductions = 0
                comments = ''
                payslip_line = self.env['hr.payslip.line'].search([('slip_id', '=', pay.id)])
                for line in payslip_line:
                    if line.code == 'BASIC':
                        basic = round(line.total)
                    if line.code == 'FA':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Food allowance' + str(line.total)
                    if line.code == 'HRA':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Extra Income' + str(line.total)
                    if line.code == 'OTA':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Education allowance' + str(line.total)
                    if line.code == 'OTH':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Transportation allowance' + str(line.total)

                    if line.code == 'OTP':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Medical allowance' + str(line.total)

                    if line.code == 'DA':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Education' + str(line.total)
                    if line.code == 'PA':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Performance allowance' + str(line.total)
                    if line.code == 'LS':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Leave Salary' + str(line.total)
                    if line.code == 'TEL':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Accommodation allowance' + str(line.total)
                    if line.code == 'OTHER':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Other Allowance' + str(line.total)
                    if line.code == 'EOTHER':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Air Ticket Allowance' + str(line.total)
                    if line.code == 'GHI':
                        if line.total != 0:
                            extra_income += (line.total)
                            # comments += 'Government Holiday Income' + str(line.total)
                    if line.code == 'NOT':
                        if line.total != 0:
                            extra_income += (line.total)

                            # comments += 'Overtime Payment 1.5 QAR(Friday) 1.25 QAR(Working days) per hr' + str(
                            #     line.total)
                    if line.code == 'POT':
                        if line.total != 0:
                            extra_income += (line.total)
                    if line.code == 'OFF':
                        if line.total != 0:
                            extra_income += (line.total)

                    extra_hrs = (pay.total_overtime_hrs+pay.total_public_ot_hrs+pay.total_friday_ot)
                    if line.code == 'FAD':
                        if line.total != 0:
                            deductions += -(line.total)
                            # comments += 'PenaltyDeduction' + str(line.total)
                    if line.code == 'SAD':
                        if line.total != 0:
                            deductions += -(line.total)
                    if line.code == 'LN':
                        if line.total != 0:
                            deductions += -(line.total)

                    #         comments += 'Advance Salary' + str(line.total)
                    # if line.code != 'LO' and line.code !='SAR' and line.code != 'EI' and line.category_id.name !='Deduction':
                    #     comments+='Normal'
                    if line.code == 'NET':
                        net_salary = round(line.total)
                    # if line.category_id.name == 'Deduction':
                    #     deductions += abs(line.total)
                total_net_salary += net_salary
                payment_type = ''
                monthinteger = int(self.month)
                month = date(int(self.year), monthinteger, 1).strftime('%B')
                if self.payslip_type == 'leave':
                    comments="Leave Settlement"+str(self.year)
                else:
                    comments= "Salary for " + str(month) + str(self.year)
                if not comments:
                    comments = ''
                # if working_days==0:
                #     comments = 'On Vacation'
                extra_incomes=round(extra_income)
                payslip_row = (
                record_id, qid, visa_id, name, bank_name, bank_account, salary_frequency, working_days, net_salary,
                basic, extra_hrs, extra_incomes, deductions, payment_type, comments)
                print('Payslip row', payslip_row)
                payslip_list.append(payslip_row)

        comp = self.env['res.company'].search([('id', '=',self.company_id.id)])
        filename = 'SIF'
        employer_row = ''

        # change timezone
        filetime = datetime.strftime(datetime.now(), "%Y-%m-%d %H:%M:%S")
        filetime = datetime.strptime(str(filetime), dt).replace(tzinfo=pytz.UTC).astimezone(
            pytz.timezone(self._context.get('tz') or 'UTC'))

        if self.company_id:
            # employer_eid = self.company_id.employer_eid if self.company_id.employer_eid else ''
            payer_eid = self.company_id.payer_eid if self.company_id.payer_eid else ''
            payer_bank = self.company_id.payer_bank.bic if self.company_id.payer_bank else ''
            payer_qid = self.company_id.payer_qid if self.company_id.payer_qid else ''
            salary_month = str(self.year) + str('%02d' % self.month)
            filedate = str(filetime.year) + '%02d' % int(filetime.month) + '%02d' % int(filetime.day)
            filetime = filetime.strftime("%H%M")  # '%02d'%int(filetime.hour)+'%02d'%int(filetime.minute)
            if len(filetime)==3:
                filetime="0"+str(filetime)
            filename = str(filename) + '_' + str(employer_eid) + '_' + str(payer_bank) + '_' + str(filedate) + '_' + str(filetime)
            # filename = str(payer_bank)
            employer_row = [(employer_eid, filedate, filetime, payer_eid, payer_qid, payer_bank, self.company_id.payer_iban,
                             salary_month, total_net_salary, pay_count)]
            print('fff',employer_row)

        for row in employer_row:
            csv_row = ""
            for item in row:
                csv_row += "{},".format(item)
            csv_text += "{}\n".format(csv_row[:-1])
            print('csv_text',csv_text)

        csv_text += """Record ID,Employee QID,Employee Visa ID,Employee Name,Employee Bank Short Name,Employee Account,Salary Frequency,Number of Working Days,Net Salary,Basic Salary,Extra hours,Extra Income/Total Allowance,Deductions,Payment Type,Notes / Comments\n"""

        for row in payslip_list:
            csv_row = ""
            for item in row:
                csv_row += "{},".format(item)
            csv_text += "{}\n".format(csv_row[:-1])
            print('csv_text_2',csv_text)

        if self.company_id.employer_eid or self.company_id.payer_eid:

            if self.company_id.payer_iban:

                if self.company_id.payer_bank:
                    if payslip:
                        filename = (filename + '.csv')
                        file = open('/opt/odoo18/custom/magiclaundry_hrms/payroll_sif_report/%s' % (filename), "w")
                        # file = open('/opt/odoo/odoo17_virtual/laundry/magiclaundry_hrms/payroll_sif_report/%s' % (filename), "w")
                        file.write(csv_text)
                        file = open('/opt/odoo18/custom/magiclaundry_hrms/payroll_sif_report/%s' % (filename), "rb")
                        # file = open('/opt/odoo/odoo17_virtual/laundry/magiclaundry_hrms/payroll_sif_report/%s' % (filename), "rb")
                        file_data = file.read()
                        out = out = base64.encodebytes(file_data)
                        self.write({'state': 'get', 'file_name': out, 'sif_data': filename})
                        return {
                            'type': 'ir.actions.act_window',
                            'res_model': 'sif.csv.report',
                            'view_mode': 'form',
                            'view_type': 'form',
                            'res_id': self.id,
                            'target': 'new',
                        }
                    else:
                        raise ValidationError(_('No Records were found.'))

                else:
                    raise ValidationError(_('You cannot generate SIF Report, Payer Bank is missing.'))

            else:
                raise ValidationError(_('You cannot generate SIF Report, Payer IBAN is missing.'))

        else:
            raise ValidationError(_('You cannot generate SIF Report, Employer EID or Payer EID is missing.'))
