# -*- coding: utf-8 -*-
{
    'name': "Employee Rejoin Management",

    'summary': """
               Employee rejoining after a vacation is handled
        """,

    'description': """
        Generates timesheet from the rejoining date and rejoining_status will be changed correspondingly
    """,

    'author': "Infintor Solutions",
    'website': "http://www.infintor.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'HR',
    'version': '19.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','hr','hr_holidays'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/employee_leave_history.xml',
        'security/security.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
