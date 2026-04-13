# -*- coding: utf-8 -*-
# from odoo import http


# class NavayugaLeaveCustom(http.Controller):
#     @http.route('/navayuga_leave_custom/navayuga_leave_custom/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/navayuga_leave_custom/navayuga_leave_custom/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('navayuga_leave_custom.listing', {
#             'root': '/navayuga_leave_custom/navayuga_leave_custom',
#             'objects': http.request.env['navayuga_leave_custom.navayuga_leave_custom'].search([]),
#         })

#     @http.route('/navayuga_leave_custom/navayuga_leave_custom/objects/<model("navayuga_leave_custom.navayuga_leave_custom"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('navayuga_leave_custom.object', {
#             'object': obj
#         })
