# -*- coding: utf-8 -*-
{
    'name': "Employee Gratuity Settlement",

    'summary': """1-Employee Gratuity Settlement During Resignation
                  2-Automatic Gratuity Request Creation During Contract Expiry
                  3-Proceeding Advance Gratuity Amount""",

    'description': """ Manages The Gratuity Settlements of employees by Resignation,
                       Automatic Gratuity Request Management And Granting Advance Gratuity Amount for Employees""",

    'author': "Infintor Solutions",
    'website': "http://www.infintor.com",

    'category': 'Generic/HRMS',
    'version': '19.0.0.0',


    'depends': ['base','hr','hr_holidays','employee_resignation','mail','om_hr_payroll'],
    #'depends': ['base','hr','hr_holidays','hr_contract','employee_resignation','mail','om_hr_payroll'],

    'data': [
        'security/ir.model.access.csv',
        'views/emp_gratuity_view.xml',
        # 'views/templates.xml',
        'views/other_settlements_13.xml',
        'views/emp_gratuity_sequence.xml',
        # 'views/grat_advnc_payroll.xml',
        # 'views/custm_fields_view.xml',
        'views/salary_rule.xml',
        # 'report/navayuga_custom_layout.xml',
        'report/report_conn.xml',
        'report/report_template.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
