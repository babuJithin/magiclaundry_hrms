# -*- coding: utf-8 -*-
# from odoo import http


# class MagicLaundryLeaveCustom(http.Controller):
#     @http.route('/magic_laundry_leave_custom/magic_laundry_leave_custom', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/magic_laundry_leave_custom/magic_laundry_leave_custom/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('magic_laundry_leave_custom.listing', {
#             'root': '/magic_laundry_leave_custom/magic_laundry_leave_custom',
#             'objects': http.request.env['magic_laundry_leave_custom.magic_laundry_leave_custom'].search([]),
#         })

#     @http.route('/magic_laundry_leave_custom/magic_laundry_leave_custom/objects/<model("magic_laundry_leave_custom.magic_laundry_leave_custom"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('magic_laundry_leave_custom.object', {
#             'object': obj
#         })

