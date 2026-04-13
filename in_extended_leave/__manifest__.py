# -*- coding: utf-8 -*-
{
    'name': 'Extended Leave Split (Paid & Unpaid)',
    'version': '19.0.0.0',
    'category': 'Human Resources/Time Off',
    'summary': 'Split extended leave into paid and unpaid automatically',
    'description': """
Extended Leave Split for Odoo 18
================================
- Adds "Extended Leave" option in leave application
- Automatically creates unpaid leave (Overstay) if leave exceeds balance
- Links paid and unpaid leave records
- Clean payroll and reporting support
- Designed for labour-style HR policies
""",
    'author': 'Infintor Solutions',
    'website': 'https://www.infintor.com',
    'license': 'LGPL-3',
    'depends': [
        'hr_holidays','somerset_leave_custom'
    ],
    'data': [
        'views/extend.xml',
        # Uncomment if you use the security rule
        # 'security/hr_leave_security.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
