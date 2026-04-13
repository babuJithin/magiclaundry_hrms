# -*- coding: utf-8 -*-
# from odoo import http


# class EmpGratuitySettlement13(http.Controller):
#     @http.route('/emp_gratuity_settlement_13/emp_gratuity_settlement_13/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/emp_gratuity_settlement_13/emp_gratuity_settlement_13/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('emp_gratuity_settlement_13.listing', {
#             'root': '/emp_gratuity_settlement_13/emp_gratuity_settlement_13',
#             'objects': http.request.env['emp_gratuity_settlement_13.emp_gratuity_settlement_13'].search([]),
#         })

#     @http.route('/emp_gratuity_settlement_13/emp_gratuity_settlement_13/objects/<model("emp_gratuity_settlement_13.emp_gratuity_settlement_13"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('emp_gratuity_settlement_13.object', {
#             'object': obj
#         })
