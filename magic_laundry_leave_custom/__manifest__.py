# -*- coding: utf-8 -*-
{
    'name': "magic_laundry_leave_custom",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "Infintor Solutions",
    'website': "https://www.infintor.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '19.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','hr_holidays','om_hr_payroll','hr_timesheet'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/templates.xml',
        'data/scheduler_cron.xml',
        'data/missing_fill.xml',
        'views/timesheet_import.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}

