# -*- coding: utf-8 -*-
{
    'name': "Somerset(HRMS) Leave Custom",

    'summary': """
        Leave Customisation For Somerset (HRMS)""",

    # 'description': """
    #     Long description of module's purpose
    # """,

    'author': "Infintor Solutions",
    'website': "http://www.infintor.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'HR',
    'version': '19.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','hr','hr_holidays','om_hr_payroll','hr_timesheet','project_timesheet_holidays'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/views.xml',
        'report/templates/leave_request_official.xml',
        'report/templates/report_conn.xml',
        # 'views/scheduler.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
