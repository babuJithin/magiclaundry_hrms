# -*- coding: utf-8 -*-
# from odoo import http


# class RejoiningManagement(http.Controller):
#     @http.route('/rejoining_management/rejoining_management/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/rejoining_management/rejoining_management/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('rejoining_management.listing', {
#             'root': '/rejoining_management/rejoining_management',
#             'objects': http.request.env['rejoining_management.rejoining_management'].search([]),
#         })

#     @http.route('/rejoining_management/rejoining_management/objects/<model("rejoining_management.rejoining_management"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('rejoining_management.object', {
#             'object': obj
#         })
