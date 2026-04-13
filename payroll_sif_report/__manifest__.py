# -*- coding: utf-8 -*-
{
    'name': "Payroll Sif Report",

    'summary': """
    Provides sif report of employees payroll
       """,

    'author': "Infintor Solutions",
    'website': "http://www.infintor.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/13.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Human Resources',
    'version': '19.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','om_hr_payroll','custom_employee_fields','account'],
    # 'depends': ['base','om_hr_payroll','hr_contract','custom_employee_fields','account'],

    # always loaded
    'data': [
        'views/payroll_report_view.xml',
        'wizard/sif_csv_view.xml',
        'wizard/security/ir.model.access.csv'
    ],
    # only loaded in demonstration mode
    # 'demo': [
    #     'demo/demo.xml',
    # ],
    'installable': True,
    'auto_install': False,
}
