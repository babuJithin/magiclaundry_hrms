from odoo import models, fields, api, SUPERUSER_ID, _
import base64
from itertools import groupby
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import xlsxwriter
import io
import ast

# from odoo.tools.profiler import profile
date_format = "%Y-%m-%d"
from calendar import monthrange
import math
import logging

_logger = logging.getLogger(__name__)


class PayrollSheetAction(models.Model):
    _name = 'payroll.sheet.action'

    employee_ids = fields.Many2many('hr.employee', string="Employees")
    date_from = fields.Date(string='Date From', required=True,
                            default=lambda self: fields.Date.to_string(date.today().replace(day=1)), )
    date_to = fields.Date(string='Date To', required=True, default=lambda self: fields.Date.to_string(
        (datetime.now() + relativedelta(months=+1, day=1, days=-1)).date()), )
    partner_id = fields.Many2one('res.partner', string='Customer')
    user_id = fields.Many2one('res.users', default=lambda self: self.env.user)
    emp_type = fields.Selection([('staff', 'Staff'), ('labour', 'Labour'), ('all', 'ALL')], string='Employee Type',
                                default='all', required=True)
    report_data = fields.Binary('File Name')
    name = fields.Char('Name', size=252)
    pick_employees_type = fields.Selection([
        ('pick_employees', 'Pick Employees Individually'),
        ('pick_employees_batch', 'Pick Employees by Batch'),
        ('pick_employees_division', 'Pick Employees by Division'),
        ('pick_employees_location', 'Pick Employees by Work Location'),
    ], string="Pick Employees", default="pick_employees_batch")
    pay_arrears = fields.Boolean(string="Arrears to be Paid")
    project_id = fields.Many2many('project.project', string="Project")
    company_id = fields.Many2one('res.company', string="Company")

    leave_settlement = fields.Boolean(string="Leave Settlement")
    final_settlement = fields.Boolean(string="Final Settlement")
    leave_date = fields.Selection([
        ('leave_b_10', 'Leave Starts Before 10th of Next Month'),
        ('leave_a_10', 'Leave Starts After 10th of Next Month'),
    ], string="Leave Starting", default="leave_b_10")

    created_on = fields.Datetime(string="Created On")
    state = fields.Selection([('draft', 'To Approve'), ('done', 'Verfied'), ('cancel', 'Cancelled')], string='Status',
                             default='draft', readonly=True)

    def action_draft(self):
        if self.state != 'draft':
            self.state = 'draft'

    def action_cancel(self):
        self.state = 'cancel'

    def action_done(self):
        if self.state == 'draft':
            self.state = 'done'


class PayslipGenerateReport(models.TransientModel):
    _name = 'payslip.generate.report'

    date_from = fields.Date(string='Date From', required=True,
                            default=lambda self: fields.Date.to_string(date.today().replace(day=1)), )
    date_to = fields.Date(string='Date To', required=True, default=lambda self: fields.Date.to_string(
        (datetime.now() + relativedelta(months=+1, day=1, days=-1)).date()), )
    partner_id = fields.Many2one('res.partner', string='Customer')
    user_id = fields.Many2one('res.users', default=lambda self: self.env.user)
    emp_type = fields.Selection([('staff', 'Staff'), ('labour', 'Labour'), ('all', 'ALL')], string='Employee Type',
                                default='all', required=True)
    report_data = fields.Binary('File Name')
    name = fields.Char('Name', size=252)
    # employee_id=fields.Many2one('hr.employee',string="Employee ID")
    employee_ids = fields.Many2many('hr.employee', string="Employees")
    pick_employees_type = fields.Selection([
        ('pick_employees', 'Pick Employees Individually'),
        ('pick_employees_batch', 'Pick Employees by Category')
    ], string="Pick Employees", default="pick_employees_batch")
    # work_location = fields.Many2one('res.partner', string='Work Location')
    # work_location_id = fields.Many2one('hr.work.location', string='Work Location')
    # division = fields.Selection(selection=[('div_one', 'Guidance Plus Private Limited'),
    #                                        ('div_two', 'Guidance Plus Consultancy'),
    #                                        ('div_three','Guidance Plus Educational Services')])
    pay_arrears = fields.Boolean(string="Arrears to be Paid")
    project_id = fields.Many2many('project.project', string="Project")
    leave_settlement = fields.Boolean(string="Leave Settlement")
    final_settlement = fields.Boolean(string="Final Settlement")
    leave_date = fields.Selection([
        ('leave_b_10', 'Leave Starts Before 10th of Next Month'),
        ('leave_a_10', 'Leave Starts After 10th of Next Month'),
    ], string="Leave Starting", default="leave_b_10")
    state = fields.Selection([('choose', 'choose'), ('get', 'get')],
                             default='choose')
    department_id = fields.Many2one('hr.department', string='Department')
    element_wise = fields.Boolean('Element Wise')
    company_id = fields.Many2one('res.company', string="Company")
    category_id = fields.Many2one('employee.category', string='Category')
    leave_settlement = fields.Boolean("Leave Settlement")

    @api.onchange('company_id')
    def domain_set(self):
        dep_dom_list = [] if not self.company_id else [('company_id','=',self.company_id.id)]
        return {'domain':{'department_id':dep_dom_list}}


    def payroll_elements(self):

        rule_ids = self.env['hr.salary.rule'].search([])
        alw_rules = [alw.name for alw in
                     rule_ids.filtered(lambda xx: xx.category_id.code in ['ALW', 'BASIC'] and not xx.is_earn_deduct)]
        print("ALLW", alw_rules)
        e_and_d_alw_rules = [edd_alw.name for edd_alw in
                             rule_ids.filtered(lambda edxx: edxx.category_id.code == 'ALW' and edxx.is_earn_deduct)]
        ded_rules = [ded.name for ded in rule_ids.filtered(lambda yy: yy.category_id.code == 'DED')]

        return {'earning_elements': alw_rules,
                'e_and_d_earn': e_and_d_alw_rules,
                'deduction_elements': ded_rules, }


    def get_employee_working_days(self, date_start, date_end, emp_type):
        print("excel")
        list = []
        record_list = []
        earning_group = {}
        eallw_group = {}
        ded_group = {}
        domain = []

        # if self.work_location_id:
        #     domain += [('work_location_id', '=', self.work_location_id.id)]
        # elif self.division:
        #     domain += [('division', '=', self.division)]
        if self.pick_employees_type == 'pick_employees':
            domain = [('id', 'in', self.employee_ids.ids), ('rejoining_status', '!=', 'suspended')]
        else:
            if self.category_id:
                domain += [('category_id', '=', self.category_id.id)]

            domain +=  [('rejoining_status', '!=', 'suspended')]
            print(domain)
            employees_to_skip = []
            # domain += [('name', 'ilike', 'aaroos')]
            all_employees = self.env['hr.employee'].search(domain, order='emp_id asc', )
            for each_employee in all_employees:
                annual_payslips = self.env['hr.payslip'].search([
                    ('date_from', '>=', self.date_from),
                    ('date_to', '<=', self.date_to),
                    ('employee_id', '=', each_employee.id),
                ])
                # if annual_payslips:
                #     employees_to_skip.append(each_employee.id)
                if each_employee.rejoining_status == 'suspended':
                    employees_to_skip.append(each_employee.id)
                leave_slip_domain = [
                    ('employee_id', '=', each_employee.id),
                    ('date_from', '>=', self.date_from),
                    ('date_to', '<=', self.date_to),
                    ('state', '!=', 'cancel'),
                ]
                leave_slip_domain.append(('leave_settlement', '=', True))
                existing_leave_slip = self.env['hr.payslip'].search_count(leave_slip_domain)
                if existing_leave_slip:
                    employees_to_skip.append(each_employee.id)
            if employees_to_skip:
                domain += [('id', 'not in', employees_to_skip)]

        employees = self.env['hr.employee'].search(domain, order='emp_id asc')

        employee_count = len(employees)
        total_full_basic=0
        total_full_earnings = 0
        total_full_deductions =0
        full_net_amount=0

        payroll_elements = self.payroll_elements()
        print("payroll_elements",payroll_elements)

        for employee in employees:

            employees_with_running_contract = self.env['hr.contract'].search(
                [('employee_id', '=', employee.id), ('state', '=', 'open'), ('date_start', '<=', self.date_to)])

            if employees_with_running_contract:

                obj = self.env['hr.payslip']
                hr_payslip_dict = {'employee_id': employee.id, 'date_from': date_start, 'date_to': date_end,'leave_settlement': self.leave_settlement
                                   }
                record = obj.create(hr_payslip_dict)
                print("record",record)
                record.onchange_employee()
                record.compute_sheet()
                print("hr_payslip_dict",hr_payslip_dict)

                salary_lines_alw = [slw.name for slw in record.line_ids.filtered(
                    lambda salw: salw.category_id.code in ['ALW',
                                                           'BASIC'] and not salw.salary_rule_id.is_earn_deduct)] if record.line_ids else []
                print("salary_lines_alw",salary_lines_alw)
                input_lines_alw = [rlw.name for rlw in record.input_line_ids.filtered(
                    lambda
                        ipal: ipal.salary_rule_id.category_id.code == 'ALW' and not ipal.salary_rule_id.is_earn_deduct)] if record.input_line_ids else []
                print("input_lines_alw",input_lines_alw)
                e_and_d_salary_lines_alw = [edslw.name for edslw in record.line_ids.filtered(lambda
                                                                                                 edsalw: edsalw.category_id.code == 'ALW' and edsalw.salary_rule_id.is_earn_deduct)] if record.line_ids else []
                print("e_and_d_salary_lines_alw",e_and_d_salary_lines_alw)
                e_and_d_input_lines_alw = [edrlw.name for edrlw in record.input_line_ids.filtered(lambda
                                                                                                      edipal: edipal.salary_rule_id.category_id.code == 'ALW' and edipal.salary_rule_id.is_earn_deduct)] if record.input_line_ids else []
                print("e_and_d_input_lines_alw",e_and_d_input_lines_alw)

                salary_lines_ded = [sld.name for sld in record.line_ids.filtered(
                    lambda salw: salw.category_id.code == 'DED')] if record.line_ids else []
                input_lines_ded = [rld.name for rld in record.input_line_ids.filtered(
                    lambda ipal: ipal.salary_rule_id.category_id.code == 'DED')] if record.input_line_ids else []

                earnings_list = salary_lines_alw + input_lines_alw
                e_and_earnings_list = e_and_d_salary_lines_alw + e_and_d_input_lines_alw
                deductions_list = salary_lines_ded + input_lines_ded

                earnings_collection = []
                for e in payroll_elements['earning_elements']:
                    if e in earnings_list:
                        line = record.line_ids.filtered(lambda y: y.salary_rule_id.name == e)
                        print("line",line)
                        input_line = record.input_line_ids.filtered(lambda z: z.salary_rule_id.name == e)
                        print("input_line",input_line)
                        value = line.total if line.exists() else input_line.amount

                        if e == "Leave Settlement" and (not value or value == 0.0):
                            value = record.leave_salary or 0.0
                            print("valuevaluevaluevalue",value)
                        print("   value for", e, "->", value)
                        earnings_collection.append({e: value})
                    else:
                        print("e leslele", e)
                        earnings_collection.append({e: 0})

                for e in earnings_collection:
                    print("eeeee", e)
                    for ek in e.keys():
                        for values in e.values():
                            earning_group.update({ek: [values]}) if ek not in earning_group else earning_group[
                                ek].append(values)
                        print("earning_groupearning_group", earning_group)

                e_and_d_earns_collection = []
                for edx in payroll_elements['e_and_d_earn']:
                    if edx in e_and_earnings_list:
                        e_and_d_earns_collection.append({edx: record.line_ids.filtered(
                            lambda edyyalw: edyyalw.salary_rule_id.name == edx).total if record.line_ids.filtered(
                            lambda edyyalw: edyyalw.salary_rule_id.name == edx).exists()
                        else record.input_line_ids.filtered(lambda edzzalw: edzzalw.salary_rule_id.name == edx).amount})
                    else:
                        e_and_d_earns_collection.append({edx: 0})

                for edc in e_and_d_earns_collection:
                    for ek in edc.keys():
                        for values in edc.values():
                            eallw_group.update({ek: [values]}) if ek not in eallw_group else eallw_group[
                                ek].append(values)

                deductions_collection = []
                for d in payroll_elements['deduction_elements']:
                    if d in deductions_list:
                        deductions_collection.append({d: abs(record.line_ids.filtered(
                            lambda nnalw: nnalw.salary_rule_id.name == d).total) if record.line_ids.filtered(
                            lambda nnalw: nnalw.salary_rule_id.name == d).exists()
                        else abs(record.input_line_ids.filtered(lambda rralw: rralw.salary_rule_id.name == d).amount)})
                    else:
                        deductions_collection.append({d: 0})

                for e in deductions_collection:
                    for ek in e.keys():
                        print("e", e, e.values())
                        for values in e.values():
                            ded_group.update({ek: [values]}) if ek not in ded_group else ded_group[
                                ek].append(values)

                for inp in record.input_line_ids:
                    if inp.e_and_d_line_id:
                        inp.e_and_d_line_id.write({'state': 'active',
                                                   'paid': False})
                record_list.append(record.id)
                leave_domain = [
                    ('employee_id', '=', employee.id),
                    ('state', '=', 'validate'),
                    ('request_date_from', '<=', date_end),
                    ('request_date_to', '>=', date_start),
                    ('holiday_status_id.code', 'in', ['PL', 'UL','ML','UP','EL']),
                ]
                leaves = self.env['hr.leave'].search(leave_domain)

                pl_days = 0
                ul_days = 0
                year = date_start.year
                month = date_start.month
                total_month_days = monthrange(year, month)[1]
                for leave in leaves:
                    leave_days = leave.number_of_days
                    if leave.holiday_status_id.code == 'ML':
                        pl_days += leave_days
                    elif leave.holiday_status_id.code in ['UL', 'UP', 'EL']:
                        ul_days += leave_days

                date_of_join = employee.joining_date or employee.first_contract_date
                employee_num = employee.emp_id
                employee_name = employee.name
                employee_type = employee.category_id.name or ''


                bank_trf_type = employee.bank_transfer_type

                # get field definition (selection list) from model
                selection = self.env['hr.employee']._fields['bank_transfer_type'].selection

                # find label from value
                bank_trf_label = dict(selection).get(bank_trf_type, bank_trf_type)

                print(bank_trf_label)


                designation = employee.job_id.name
                work_days = record.working_days_count
                absent_days = record.absent_days_count
                normal_ot = record.total_overtime_hrs
                public_ot= record.total_public_ot_hrs
                friday_ot = record.total_friday_ot
                # net_lop = record.net_lop
                # late_coming_count = record.late_coming_count
                # total_half_day_count = record.total_half_day_count
                # total_unpaid_leave_count = record.total_unpaid_leave_count
                # total_paid_leave_count = record.total_paid_leave_count
                employee_dept = employee.department_id.name if employee.department_id else "Unassigned Employees"
                employee_location = employee.work_location_id.name if employee.work_location_id else ""
                absent_days = (int(total_month_days) - int(record.working_days_count))
                basic_salary = record.contract_id.basic

                total_earnings = (
                        sum(record.line_ids.filtered(lambda trn: trn.category_id.code in ['ALW', 'BASIC']).mapped(
                            'total')) +
                        sum(record.input_line_ids.filtered(
                            lambda inp: inp.salary_rule_id.category_id.code in ['ALW', 'BASIC']).mapped('amount'))
                )

                # total_earnings = (
                #         sum(record.line_ids.filtered(lambda trn: trn.category_id.code == 'ALW').mapped('total')) +
                #         sum(record.input_line_ids.filtered(
                #             lambda inp: inp.salary_rule_id.category_id.code == 'ALW').mapped('amount'))
                # )

                total_deductions = abs(
                    sum(record.line_ids.filtered(lambda tdn: tdn.category_id.code == 'DED').mapped('total')))

                net_amount = record.line_ids.filtered(lambda net: net.code == 'NET').total

                list.append({
                    'date_of_join': date_of_join,
                    'employee_num': employee_num,
                    'employee_name': employee_name,
                    'employee_type': employee_type,
                    'designation': designation,
                    'department': employee_dept,
                    'employee_location':employee_location,
                    'bank_trf_label':bank_trf_label,
                    # 'net_lop':net_lop,
                    # 'late_coming_count':late_coming_count,
                    # 'total_half_day_count':total_half_day_count,
                    'total_unpaid_leave_count':ul_days,
                    'total_paid_leave_count':pl_days,
                    'work_days': work_days,
                    'absent_days': absent_days,
                    'normal_ot': normal_ot,
                    'public_ot':public_ot,
                    'friday_ot':friday_ot,
                    'earnings': earnings_collection,
                    'basic_salary': basic_salary,
                    'e_and_earns': e_and_d_earns_collection,
                    'deductions': deductions_collection,
                    'total_earnings': total_earnings,
                    'total_deductions': abs(total_deductions),
                    'net_amount': net_amount,

                })
                total_full_basic += basic_salary
                total_full_earnings += total_earnings
                total_full_deductions += total_deductions
                full_net_amount += net_amount
        if record_list:
            result = obj.browse(record_list)
            result.sudo().unlink()
        # print('RECORD', list)
        # print('RECORD_LENGTH', len(list))
        return {'payslip': list, 'e_group': earning_group, 'ded_group': ded_group,
                'e_all_group': eallw_group,'total_full_basic':total_full_basic,'total_full_earnings':total_full_earnings,
                'total_full_deductions':total_full_deductions,'full_net_amount':full_net_amount,'employee_count': employee_count}



    def generate_excel(self):
        # if self.date_to.year != self.date_from.year:
        #     raise UserError("Both Dates Must Be in Same Year.")
        if self.date_from > self.date_to:
            raise UserError("Date From must be earlier than Date To")
        department_group_by = {}

        file_data = io.BytesIO()
        workbook = xlsxwriter.Workbook(file_data)
        worksheet = workbook.add_worksheet("Payroll Report")

        "calling  to get payslip data of each employee"

        payslip_vals = self.get_employee_working_days(self.date_from, self.date_to, emp_type=False)
        print("padsybfhsbfhsbdsbdsjdnsjdns",payslip_vals)

        dynamic_e_list = []
        dynamic_earn_list = []
        dynamic_ded_list = []
        payslip = payslip_vals['payslip']
        # print("payslip", payslip)
        # print("TOTAL BASICC",payslip_vals['total_full_basic'])

        earning_list = payslip_vals['e_group']
        for kd in earning_list.keys():
            if sum(earning_list[kd]) != 0:
                dynamic_e_list.append(kd)

        ded_all_list = payslip_vals['ded_group']
        for kdd in ded_all_list.keys():
            if sum(ded_all_list[kdd]) != 0:
                dynamic_ded_list.append(kdd)

        all_earn_list = payslip_vals['e_all_group']

        for ke in all_earn_list.keys():
            if sum(all_earn_list[ke]) != 0:
                dynamic_earn_list.append(ke)

        for rec in payslip:
            department = rec['department']
            employee_name = rec['employee_name']

            if not department in department_group_by:

                department_group_by.update({department: [rec]})
            else:
                department_group_by[department].append(rec)


        header_fmt = workbook.add_format(
            {'bold': True, 'border': True, 'font_size': 16, 'align': 'center','text_wrap':True })

        header_fmt_package = workbook.add_format(
            {'bold': True, 'border': True, 'font_size': 12, 'align': 'center','num_format': '0.00' })

        count_fmt = workbook.add_format(
            {'bold': True, 'border': True, 'font_size': 13, 'align': 'left', })

        bold_font = workbook.add_format({'bold': True, 'border': True, 'font_size': 13,'text_wrap':True})
        bold_font_emp = workbook.add_format({'bold': True})
        number_format = workbook.add_format({'num_format': '0.00', 'border': True,'font_size': 11,'text_wrap':True})
        number_format_tot = workbook.add_format({'bold': True,'num_format': '0.00', 'border': True,'font_size': 11})
        wrap_format = workbook.add_format({
            'text_wrap': True,  # allow multi-line in same cell
            'valign': 'top',  # align top (optional)
            'align': 'left'  # align left (optional)
        })
        wrap_format_heading = workbook.add_format({
            'text_wrap': True,  # allow multi-line in same cell
            'valign': 'top',  # align top (optional)
            'align': 'left',  # align left (optional)
            'bold': True
        })

        row = 2
        col = 0
        worksheet.set_column(row, col, 40)
        if self.pick_employees_type == 'pick_employees_batch' and self.category_id:
            heading = 'Payroll Report Of ' + self.category_id.name + ' Employees For the Period of ' \
                      + self.date_from.strftime("%d-%m-%Y") + ' to ' + self.date_to.strftime("%d-%m-%Y")

        else:
            print("hoooo")
            heading = 'Payroll Report For the Period of ' + self.date_from.strftime(
            "%d-%m-%Y") + ' to ' + self.date_to.strftime("%d-%m-%Y")
        sheet_1_heading = heading
        if self.company_id:
            sheet_1_heading += ' ({})'.format(self.company_id.name)
        worksheet.merge_range(row, 3, row + 1, 10, sheet_1_heading, header_fmt)


        row = 9
        col = 5
        # worksheet.set_column(row, col, 8)
        # sheet_package_heading = 'Monthly Full Package'
        # worksheet.merge_range(row, 4, row, 11, sheet_package_heading, header_fmt_package)

        row = 9
        col = 11
        # worksheet.set_column(row, col, 8)
        # sheet_package_heading = 'Actual Earning'
        # worksheet.merge_range(row, 13, row, 19, sheet_package_heading, header_fmt_package)

        row = 9
        col = 30
        # worksheet.set_column(row, col, 8)
        # sheet_package_heading = 'Deductions'
        # worksheet.merge_range(row, 37, row, 50, sheet_package_heading, header_fmt_package)

        row = 5
        # col = 20
        # worksheet.set_column(row, col, 8)
        # sheet_package_heading = ''
        # worksheet.merge_range(row, 20, row, 21, sheet_package_heading, header_fmt_package)

        worksheet.set_row(row, 30)
        row += 1

        col = 0
        worksheet.set_column(0, 0, 22)
        worksheet.set_column(1, 1, 22)
        worksheet.set_column(2, 2, 18)
        worksheet.set_column(3, 3, 18)
        worksheet.set_column(4, 4, 20)
        worksheet.set_column(5, 5, 18)
        worksheet.set_column(6, 6, 18)
        worksheet.set_column(7, 7, 20)
        worksheet.set_column(8, 8, 18)
        worksheet.set_column(9, 9, 20)
        worksheet.set_column(10, 10, 20)
        worksheet.set_column(11, 11, 30)
        worksheet.set_column(12, 12, 30)
        worksheet.set_column(13, 13, 22)
        worksheet.set_column(14, 14, 31)
        worksheet.set_column(15, 15, 31)
        worksheet.set_column(16, 16, 28)
        worksheet.set_column(17, 17, 31)
        worksheet.set_column(18, 18, 22)

        worksheet.set_column(19, 19, 22)
        worksheet.set_column(20, 20, 22)
        worksheet.set_column(21, 21, 22)
        worksheet.set_column(22, 22, 22)
        worksheet.set_column(23, 23, 22)
        worksheet.set_column(24, 24, 22)
        worksheet.set_column(25, 25, 22)
        worksheet.set_column(26, 26, 22)
        worksheet.set_column(27, 27, 22)
        worksheet.set_column(28, 28, 22)
        worksheet.set_column(29, 29, 22)

        worksheet.set_column(30, 30, 22)
        worksheet.set_column(31, 31, 22)
        worksheet.set_column(32, 32, 22)
        worksheet.set_column(33, 33, 22)
        worksheet.set_column(34, 34, 22)
        worksheet.set_column(35, 35, 22)
        worksheet.set_column(35, 35, 22)
        worksheet.set_column(36, 36, 22)
        worksheet.set_column(37, 37, 22)
        worksheet.set_column(38, 38, 22)
        worksheet.set_column(39, 39, 22)
        worksheet.set_column(40, 40, 22)
        worksheet.set_column(41, 41, 22)
        worksheet.set_column(42, 42, 22)
        worksheet.set_column(43, 43, 22)
        worksheet.set_column(43, 43, 22)

        worksheet.set_column(44, 44, 22)
        worksheet.set_column(45, 45, 22)
        worksheet.set_column(46, 46, 22)
        worksheet.set_column(47, 47, 22)
        worksheet.set_column(48, 48, 22)
        worksheet.set_column(49, 49, 22)
        worksheet.set_column(50, 50, 22)
        worksheet.set_column(51, 51, 22)
        worksheet.set_column(52, 52, 22)
        worksheet.set_column(53, 53, 22)
        worksheet.set_column(54, 54, 22)
        worksheet.set_column(55, 55, 22)
        worksheet.set_column(56, 56, 22)
        worksheet.set_column(57, 57, 22)

        row += 1

        worksheet.write(row, col, 'Employee Number', bold_font)
        col += 1
        worksheet.write(row, col, 'Employee Name', bold_font)
        col += 1
        worksheet.write(row, col, 'Department', bold_font)
        col += 1
        worksheet.write(row, col, 'Location', bold_font)
        col += 1
        worksheet.write(row, col, 'Employee Category', bold_font)
        col += 1
        worksheet.write(row, col, 'Designation', bold_font)
        col += 1
        worksheet.write(row, col, 'Payment Type', bold_font)
        col += 1

        worksheet.write(row, col, 'Work Days', bold_font)
        col += 1
        worksheet.write(row, col, 'Absent Days', bold_font)
        col += 1
        worksheet.write(row, col, 'Normal OT Hrs', bold_font)
        col += 1
        worksheet.write(row, col, 'Friday OT Hrs', bold_font)
        col += 1
        worksheet.write(row, col, 'Public OT Hrs', bold_font)
        col += 1
        worksheet.write(row, col, 'Total Basic', bold_font)
        col += 1

        if self.element_wise == True:

            for ern in self.payroll_elements()['earning_elements']:
                if ern in dynamic_e_list:
                    worksheet.write(row, col, ern, bold_font)
                    col += 1

            for e_and_d in self.payroll_elements()['e_and_d_earn']:
                if e_and_d in dynamic_earn_list:
                    worksheet.write(row, col, e_and_d, bold_font)
                    col += 1
            for dedn in self.payroll_elements()['deduction_elements']:
                if dedn in dynamic_ded_list:
                    worksheet.write(row, col, dedn, bold_font)
                    col += 1


        worksheet.write(row, col, 'Gross Salary', bold_font)
        col += 1
        if len(dynamic_ded_list)!=0:
            worksheet.write(row, col, 'Total Deductions', bold_font)
            col += 1
        worksheet.write(row, col, 'Net Amount', bold_font)


        employee_no_count = 1
        for key in department_group_by.keys():
            col = 0
            row += 1

            # worksheet.write(row, col, key or '', bold_font)
            for recs in department_group_by[key]:
                row += 1
                # date_string = ''
                # if recs['date_of_join']:
                #     date_string = recs['date_of_join'].strftime('%d-%m-%Y')

                col = 0
                # row += 1

                # worksheet.write(row, col, date_string or '')
                # col += 1
                worksheet.write(row, col, recs['employee_num'] or '', number_format)
                col += 1
                worksheet.write(row, col, recs['employee_name'] or '', wrap_format)
                col += 1
                worksheet.write(row, col, recs['department'] or '', number_format)
                col += 1
                worksheet.write(row, col, recs['employee_location'] or '', number_format)
                col += 1

                worksheet.write(row, col, recs['employee_type'] or '', number_format)
                col += 1
                worksheet.write(row, col, recs['designation'] or '', number_format)
                col += 1
                worksheet.write(row, col, recs['bank_trf_label'] or '', number_format)
                col += 1
                worksheet.write(row, col, recs['work_days'] or 0.0,number_format)
                col += 1
                worksheet.write(row, col, recs['absent_days'] or 0.0, number_format)
                col += 1
                worksheet.write(row, col, recs['normal_ot'] or 0.0, number_format)
                col += 1
                worksheet.write(row, col, recs['friday_ot'] or 0.0, number_format)
                col += 1
                worksheet.write(row, col, recs['public_ot'] or 0.0, number_format)
                col += 1
                worksheet.write(row, col, recs['basic_salary'] or '',number_format)
                col += 1
                if self.element_wise == True:
                    for earn in recs['earnings']:
                        for ks in earn.keys():
                            if ks in dynamic_e_list:
                                worksheet.write(row, col, earn[ks] or 0.00,number_format)
                                col += 1

                    for e_d_earn in recs['e_and_earns']:
                        for ks in e_d_earn.keys():
                            if ks in dynamic_earn_list:
                                worksheet.write(row, col, e_d_earn[ks] or 0.00,number_format)
                                col += 1

                    for ded in recs['deductions']:
                        for ks in ded.keys():
                            if ks in dynamic_ded_list:
                                worksheet.write(row, col, ded[ks] or 0.00,number_format)
                                col += 1

                worksheet.write(row, col, recs['total_earnings'] or 0, number_format)
                col += 1
                if len(dynamic_ded_list) != 0:
                    worksheet.write(row, col, recs['total_deductions'] or 0, number_format)
                    col += 1
                worksheet.write(row, col, recs['net_amount'] or 0, number_format)

        row += 1
        col=0

        # Build base headers
        fixed_cols = [
            'Employee Number', 'Employee Name', 'Department', 'Location',
            'Employee Category', 'Designation', 'Payment Type',
            'Work Days', 'Absent Days', 'Normal OT Hrs', 'Friday OT Hrs', 'Public OT Hrs', 'Total Basic'
        ]

        # Cache payroll elements once
        _pe = self.payroll_elements()
        dyn_e_cols = [e for e in _pe['earning_elements'] if e in dynamic_e_list] if self.element_wise else []
        dyn_ed_cols = [e for e in _pe['e_and_d_earn'] if e in dynamic_earn_list] if self.element_wise else []
        dyn_d_cols = [d for d in _pe['deduction_elements'] if d in dynamic_ded_list] if self.element_wise else []

        tail_cols = ['Gross Salary'] + (['Total Deductions'] if dynamic_ded_list else []) + ['Net Amount']

        # Full header sequence (used for sizing/indices)
        headers = fixed_cols + (dyn_e_cols + dyn_ed_cols + dyn_d_cols if self.element_wise else []) + tail_cols

        # Merge the main heading across the exact number of columns (cap at 60 to be safe)
        total_columns = len(headers)
        # worksheet.merge_range(2, 3, 3, min(3 + total_columns - 1, 60), sheet_1_heading, header_fmt)

        # Find the exact column where "Total" figures begin — right under "Total Basic"
        first_total_col = headers.index('Total Basic')

        # Merge the "Total" label across all columns BEFORE "Total Basic"
        worksheet.merge_range(row, 0, row, first_total_col - 1, 'Total', header_fmt_package)

        # Start writing totals from the "Total Basic" column
        col = first_total_col

        # then write element totals in the same order used for headers

        # worksheet.merge_range(row, col, row, col + 6, 'Total', header_fmt_package)
        # worksheet.write(row, col, 'Total' or '', number_format)
        # col =7

        worksheet.write(row, col, payslip_vals['total_full_basic'] or '', number_format_tot)
        col += 1

        if self.element_wise == True:
            for kd in earning_list.keys():
                if sum(earning_list[kd]) != 0:
                    worksheet.write(row, col, sum(earning_list[kd]), number_format_tot)
                    col += 1

            for ke in all_earn_list.keys():
                if sum(all_earn_list[ke]) != 0:
                    worksheet.write(row, col, sum(all_earn_list[ke]) or 0.00, number_format_tot)
                    col += 1

            for kdd in ded_all_list.keys():
                if sum(ded_all_list[kdd]) != 0:
                    worksheet.write(row, col, sum(ded_all_list[kdd]) or 0.00, number_format_tot)
                    col += 1

        worksheet.write(row, col, payslip_vals['total_full_earnings'], number_format_tot)
        col += 1
        if len(dynamic_ded_list) != 0:
                worksheet.write(row, col, payslip_vals['total_full_deductions'], number_format_tot)
                col += 1
        worksheet.write(row, col, payslip_vals['full_net_amount'], number_format_tot)

        workbook.close()
        file_data.seek(0)
        data = file_data.read()
        file_data.close()
        out = base64.encodebytes(data)
        self.write({'state': 'get', 'report_data': out, 'name': 'Payslip_Report.xlsx'})
        self.env['payroll.sheet.action'].create({
            'date_from': self.date_from,
            'date_to': self.date_to,
            'pick_employees_type': self.pick_employees_type,
            'report_data': self.report_data,
            'name': self.name,
            'created_on': datetime.now(),
            'user_id': self.user_id.id,
            'employee_ids': self.employee_ids.ids,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'payslip.generate.report',
            'view_mode': 'form',
            'view_type': 'form',
            'res_id': self.id,
            'target': 'new',
        }
