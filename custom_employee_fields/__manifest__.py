# -*- coding: utf-8 -*-
{

    'name': "Custom Qatar Employee Fields",

    'summary': "Employee Record Management",

    'description':'Simple And Effective Database For Employee Info',


    'author': "Infintor Solutions",
    'website': "http://www.infintor.com",

    'category': 'Extra Tools',
    'version': '19.0.0.0',
    'depends': ['base','hr','om_hr_payroll'],
    # 'depends': ['base','hr','hr_contract','om_hr_payroll'],

    'data': [
        'security/ir.model.access.csv',
        'views/qtremp_views.xml',
        'views/qtremp_expires.xml'
    ],

    'application': True,
    'installable': True,
}