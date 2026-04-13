# -*- coding: utf-8 -*-
{
    'name': "Employee Resignation",

    'summary': """
        Manages employees resignation process""",

    'description': """
    This module helps the employee to fill the  necessary details and send his resignation request to the higher officials. 
    The higher officials can approve or reject the request.
    """,

    'author': "Infintor Solutions",
    'website': "http://www.infintor.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/13.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Human Resources',
    'version': '19.0.0.0',
    'sequence':'17',

    # any module necessary for this one to work correctly
    'depends': ['base','hr','mail'],

    # always loaded
    'data': [
         'security/ir.model.access.csv',
        'security/security.xml',
        'views/employee_resignation.xml',
        # 'views/templates.xml',
        'views/employee_view.xml',
        'views/resignation_approved.xml',
        'views/sequence.xml',
        'data/archieved_employee.xml',
        'report/report_conn.xml',
        'report/report_template.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'application': True,
    'installable': True,
    'auto_install': False,

}
