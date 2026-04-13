# -*- coding: utf-8 -*-
# from odoo import http


# class PayrollReport(http.Controller):
#     @http.route('/payroll_report/payroll_report', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/payroll_report/payroll_report/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('payroll_report.listing', {
#             'root': '/payroll_report/payroll_report',
#             'objects': http.request.env['payroll_report.payroll_report'].search([]),
#         })

#     @http.route('/payroll_report/payroll_report/objects/<model("payroll_report.payroll_report"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('payroll_report.object', {
#             'object': obj
#         })
