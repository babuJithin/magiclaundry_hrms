# -*- coding: utf-8 -*-
# from odoo import http


# class EmployeeResignation(http.Controller):
#     @http.route('/employee_resignation/employee_resignation/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/employee_resignation/employee_resignation/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('employee_resignation.listing', {
#             'root': '/employee_resignation/employee_resignation',
#             'objects': http.request.env['employee_resignation.employee_resignation'].search([]),
#         })

#     @http.route('/employee_resignation/employee_resignation/objects/<model("employee_resignation.employee_resignation"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('employee_resignation.object', {
#             'object': obj
#         })
