# -*- coding: utf-8 -*-
{
    'name': "deduction_management",


    'description': """Module for manage recurring deductions.""",
    'author': "Infintor Solutions",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/13.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '19.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base', 'hr','mail','om_hr_payroll'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/wizard_earnings_ded_view.xml',
        'views/templates.xml',
    ],

    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],

    'installable': True,
    'auto_install': False,
    'application': False,
}
