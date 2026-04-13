from odoo import models, fields, api,SUPERUSER_ID, _
import base64
from itertools import groupby
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date,timedelta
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



class PayslipGenerateReport(models.TransientModel):
    _name = 'payslip.generate.missing.report'

    date_from = fields.Date(string='Date From',required=True,default=lambda self: fields.Date.to_string(date.today().replace(day=1)),)
    date_to = fields.Date(string='Date To', required=True,default=lambda self: fields.Date.to_string((datetime.now() + relativedelta(months=+1, day=1, days=-1)).date()),)

    report_data = fields.Binary('File Name')
    name = fields.Char('Name', size=252)

    state = fields.Selection([('choose', 'choose'), ('get', 'get')],
                             default='choose')
    department_id=fields.Many2one('hr.department',string='Department')
    company_id = fields.Many2one('res.company',string="Company")





    def get_employee_list(self):
        print("excel")
        employees_missed_group={}
        employees_without_contract_group={}
        suspended=[]
        no_contract=[]
        no_joining_date=[]
        no_emp_number=[]
        # if  self.company_id and self.department_id:
        #     print("both")
        #     suspended = [('rejoining_status', '=', 'suspended'), ('company_id', '=', self.company_id.id)]
        #     no_contract = [('contract_id', '=', False), ('company_id', '=', self.company_id.id)]
        #     no_joining_date=[('joining_date','=',False),('company_id', '=', self.company_id.id)]
        #     no_emp_number = [('emp_id', '=', False), ('company_id', '=', self.company_id.id)]
        if self.company_id:
            print("company")
            suspended = [('rejoining_status', '=', 'suspended'),('company_id','=',self.company_id.id)]
            no_contract = [('contract_id', '=', False),('company_id','=',self.company_id.id)]
            no_joining_date = [('joining_date', '=', False), ('company_id', '=', self.company_id.id)]
            no_emp_number=[('emp_id','=',False),('company_id', '=', self.company_id.id)]

        # elif self.department_id:
        #     print("dept")
        #     suspended = [('rejoining_status', '=', 'suspended'), ('department_id', '=', self.department_id.id)]
        #     no_contract = [('contract_id', '=', False), ('department_id', '=', self.department_id.id)]
        #     no_joining_date = [('joining_date', '=', False), ('department_id', '=', self.department_id.id)]
        #     no_emp_number = [('emp_id', '=', False),('department_id', '=', self.department_id.id)]
        else:
            suspended = [('rejoining_status', '=', 'suspended')]
            no_contract = [('contract_id', '=', False)]
            no_joining_date = [('joining_date', '=', False)]
            no_emp_number = [('emp_id', '=', False)]

        print("suspended",suspended)
        print("no conytcat",no_contract)



        suspended_employees = self.env['hr.employee'].sudo().search(suspended)
        print("suspended",len(suspended_employees))
        all_employees_with_contract = self.env['hr.employee'].sudo().search(no_contract)
        print("contracttt",len(all_employees_with_contract))
        employees_without_joining_date=self.env['hr.employee'].sudo().search(no_joining_date)
        employees_without_emp_number=self.env['hr.employee'].sudo().search(no_emp_number)


        employees_missed_group.update(
            {'Suspended': list(suspended_employees), 'Without Contract': list(all_employees_with_contract),
             'Without Joining Date':list(employees_without_joining_date),'Without Employee Number':list(employees_without_emp_number)})



        file_data = io.BytesIO()
        workbook = xlsxwriter.Workbook(file_data)
        worksheet = workbook.add_worksheet("Payroll Missing Report")

        header_fmt = workbook.add_format(
            {'bold': True, 'border': True, 'font_size': 18, 'align': 'center', 'text_wrap': True})

        header_fmt_package = workbook.add_format(
            {'bold': True, 'border': True, 'font_size': 12, 'align': 'center', 'text_wrap': True})

        custm_fmt = workbook.add_format(
            {'align': 'center', 'bold': True, 'text_wrap': True})
        custom_font = workbook.add_format(
            {'align': 'left', 'bold': True})

        listing_fmt = workbook.add_format(
            {'align': 'center', 'text_wrap': True})

        bold_font = workbook.add_format({'bold': True, 'align': 'center', 'text_wrap': True})

        row = 2
        col = 0
        worksheet.set_column(row, col, 18)
        sheet_1_heading = 'Payroll Missing Report'
        worksheet.merge_range(row, 0, row + 1, 7, sheet_1_heading, header_fmt)
        row += 1

        worksheet.set_row(row, 30)
        row += 2

        col = 0
        worksheet.set_column(0, 0, 20)
        worksheet.set_column(1, 1,50 )
        worksheet.set_column(2, 2, 50)
        worksheet.set_column(3, 3, 50)
        worksheet.set_column(4, 4, 50)
        worksheet.set_column(5, 5, 50)
        worksheet.set_column(6, 6, 20)
        worksheet.set_column(7, 7, 30)
        worksheet.set_column(8, 8, 20)
        worksheet.set_column(9, 9, 20)
        worksheet.set_column(10, 10, 20)
        worksheet.set_column(11, 11, 20)
        worksheet.set_column(12, 12, 20)
        worksheet.set_column(13, 13, 30)
        worksheet.set_column(14, 14, 20)
        worksheet.set_column(15, 15, 20)
        worksheet.set_column(16, 16, 20)
        worksheet.set_column(17, 17, 20)
        worksheet.set_column(18, 18, 35)
        worksheet.set_column(19, 19, 30)
        worksheet.set_column(20, 20, 20)
        worksheet.set_column(21, 21, 20)
        worksheet.set_column(22, 22, 20)
        worksheet.set_column(23, 23, 20)
        worksheet.set_column(24, 24, 20)
        worksheet.set_column(25, 25, 20)
        worksheet.set_column(26, 26, 20)
        worksheet.set_column(27, 27, 20)
        worksheet.set_column(28, 28, 20)
        worksheet.set_column(29, 29, 20)

        col = 1
        worksheet.write(row, col, 'Employees', bold_font)
        # worksheet.write(row, col+1, 'Company', custm_fmt)

        worksheet.write(row, col+1, 'Count of employees suspended', custm_fmt)
        worksheet.write(row + 1, col + 1, len(suspended_employees) or 0, bold_font)

        worksheet.write(row, col+2, 'Count of employees without contract', bold_font)
        worksheet.write(row + 1, col+2, len(all_employees_with_contract) or 0, bold_font)

        worksheet.write(row, col + 3, 'Count of employees without joining date', bold_font)
        worksheet.write(row + 1, col + 3, len(employees_without_joining_date) or 0, bold_font)

        worksheet.write(row, col + 4, 'Count of employees without employee number', bold_font)
        worksheet.write(row + 1, col + 4, len(employees_without_emp_number) or 0, bold_font)

        # worksheet.write(row, col+1, 'Suspended Count', bold_font)

        # row+=1
        # worksheet.write(row, col+1,len(suspended_employees), bold_font)



        # row+=2


        row += 1
        col = 0

        sl_no = 0
        for key in employees_missed_group.keys():

            col = 0
            row += 1


            # sl_no += 1

            worksheet.write(row, col, key or '', custm_fmt)
            # worksheet.write(row, col+1,'Suspended Count :', custm_fmt)
            col += 1


            for recs in employees_missed_group[key]:
                print("recs",recs)
                row += 1


                worksheet.write(row,col, recs.name or '', listing_fmt)



        # row+=2
        #
        # for key in employees_without_contract_group.keys():
        #
        #     col = 0
        #     row += 1
        #
        #
        #     # sl_no += 1
        #
        #     worksheet.write(row, col, key or '', custm_fmt)
        #     # worksheet.write(row, col+1,'Suspended Count :', custm_fmt)
        #     col += 1
        #
        #
        #     for recs in employees_without_contract_group[key]:
        #         print("recs",recs)
        #         row += 1
        #
        #
        #         worksheet.write(row,col, recs.name or '', listing_fmt)
        #

        # # col+=1
        col=0
        #
        # for key in employees_without_contract_group.keys():
        #
        #
        #     row += 1
        #
        #     # sl_no += 1
        #
        #     worksheet.write(row, col, key or '', custm_fmt)
        #     print("employees employees_without_contract_group",employees_without_contract_group)
        #     for recs in employees_without_contract_group[key]:
        #         row += 1
        #
        #         worksheet.write(row, 1, recs or '', listing_fmt)
        #

        workbook.close()
        file_data.seek(0)
        data = file_data.read()
        file_data.close()
        # out = base64.encodestring(data)
        out = base64.encodebytes(data)

        self.write({'state': 'get', 'report_data': out, 'name': 'Payroll_missing.xlsx'})

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'payslip.generate.missing.report',
            'view_mode': 'form',
            'view_type': 'form',
            'res_id': self.id,
            'target': 'new',
        }
