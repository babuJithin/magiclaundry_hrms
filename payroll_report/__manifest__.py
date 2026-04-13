# -*- coding: utf-8 -*-
{
    'name': "payroll_report",

    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "Infintor Solutions",
    'website': "http://www.infintor.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '19.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','hr','om_hr_payroll','custom_employee_fields',],
    # 'depends': ['base','hr','om_hr_payroll','hr_contract','custom_employee_fields',],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        # 'views/views.xml',
        # 'views/templates.xml',
        'wizard/payroll_report.xml',
        'wizard/payroll_missing_report.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
