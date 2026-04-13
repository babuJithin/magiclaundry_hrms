import datetime
from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError,UserError
date_format = "%Y-%m-%d"

class ResignationHrEmployee(models.Model):
    _inherit = 'hr.employee'

    resigned = fields.Boolean('Resigned')
    resign_date = fields.Date('Resign Date', readonly=True)

class HrResignation(models.Model):
    _name = 'hr.resignation'
    _inherit = 'mail.thread'
    _rec_name = 'employee_id'

    # def _get_employee_id(self):
    #     # assigning the related employee of the logged in user
    #     employee_rec = self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)
    #     return employee_rec.id

    name = fields.Char(string='Order Reference', readonly=True,
                       default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string="Employee",default=lambda self: self.env.user.employee_id.id,
                                  help='Name of the employee for whom the request is creating')
    department_id = fields.Many2one('hr.department', string="Department", related='employee_id.department_id',
                                    help='Department of the employee')
    emp_department = fields.Char(string = "Department")
    joined_date = fields.Date(string="Join Date", required=True,
                              help='Joining date of the employee')
    emp_qatar_id = fields.Char(string = "Qatar ID")
    emp_visa_no = fields.Char(string = "Visa No")
    emp_visa_expiry = fields.Date(string = "Visa Expiry Date")
    emp_current_status = fields.Char(string = "Current Status")
    approved_by = fields.Many2one('res.users', default=lambda self:self.env.uid)



    expected_relieving_date = fields.Date(string="Expected Relieving Date", required=True,
                                          help='Date on which he is relieving from the company')
    resign_confirm_date = fields.Date(string="Resign confirm date", help='Date on which the request is confirmed')
    approved_relieving_date = fields.Date(string="Approved Relieving Date", help='The date approved for the relieving')
    # reason = fields.Html(string="Reason", help='Specify reason for leaving the company')
    reason = fields.Selection([
        ('resignation', 'Resignation'),
        ('termination', 'Termination'), ],
        default='resignation', string="Reason")
    notice_period = fields.Integer(string="Notice Period", readonly= True)
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm'), ('approved', 'Approved'), ('cancel', 'Cancel'),('rejected', 'Rejected')],
                             string='Status', default='draft')
    remarks = fields.Html(string="Remarks", help='Remarks if any')

    @api.onchange('employee_id')

    def set_join_date(self):
        self.joined_date = self.employee_id.joining_date if self.employee_id.joining_date else ''
        self.emp_department = self.employee_id.department_id.name if self.employee_id.department_id.name else ''
        self.emp_qatar_id = self.employee_id.qatar_id if self.employee_id.qatar_id else ''
        self.emp_visa_no = self.employee_id.visa_no if self.employee_id.visa_no else ''
        self.emp_visa_expiry = self.employee_id.visa_expire if self.employee_id.visa_expire else ''
        self.emp_current_status = self.employee_id.state if self.employee_id.state else ''



    @api.model
    def create(self, vals):
        # assigning the sequence for the record
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.resignation') or _('New')
        res = super(HrResignation, self).create(vals)
        return res

    @api.constrains('employee_id')
    def check_employee(self):
        # Checking whether the user is creating leave request of his/her own
        for rec in self:
            if not self.env.user.has_group('hr.group_hr_user'):
                if rec.employee_id.user_id.id and rec.employee_id.user_id.id != self.env.uid:
                    raise ValidationError(_('You cannot create request for other employees'))

    @api.constrains('joined_date', 'expected_relieving_date')
    def _check_dates(self):
        # validating the entered dates
        for rec in self:
            if rec.joined_date >= rec.expected_relieving_date:
                raise ValidationError(_('Relieving date must be anterior to joining date'))

    def confirm_resignation(self):
        for rec in self:
            if rec.employee_id:
                resignation_request = self.env['hr.resignation'].search([('employee_id', '=', rec.employee_id.id),
                                                                         ('state', 'in', [ 'approved'])])
                if resignation_request:
                    raise ValidationError(_('There is a resignation request in  approved state for this employee'))
            rec.state = 'confirm'
            rec.resign_confirm_date = str(datetime.now())

    def cancel_resignation(self):
        for rec in self:
            rec.state = 'cancel'
            if rec.employee_id.resign_date:
                rec.employee_id.resign_date = False
            if rec.employee_id.resigned:
                rec.employee_id.resigned = False

    def reject_resignation(self):
        for rec in self:
            rec.state = 'rejected'

    def approve_resignation(self):
        for rec in self:
            if not rec.approved_relieving_date:
                raise ValidationError(_('Enter Approved Relieving Date'))
            if rec.approved_relieving_date and rec.resign_confirm_date:
                if rec.approved_relieving_date <= rec.resign_confirm_date:
                    print("true")
                    raise ValidationError(_('Approved relieving date must be prior to confirmed date'))
                else:
                    approved_date = datetime.strptime(str(rec.approved_relieving_date), date_format)
                    confirmed_date = datetime.strptime(str(rec.resign_confirm_date), date_format)
                    notice_period = approved_date - confirmed_date
                    rec.notice_period = notice_period.days
                rec.state = 'approved'
                rec.employee_id.resigned = True
                rec.employee_id.resign_date = rec.approved_relieving_date

    def update_employee_status(self):
        resignation = self.env['hr.resignation'].search([('state', '=', 'approved')])
        for rec in resignation:
            if rec.approved_relieving_date <= fields.Date.today() and rec.employee_id.active:
                # rec.employee_id.active = False
                rec.employee_id.resign_date = rec.approved_relieving_date

        gratuity = self.env['hr.gratuity'].search([('state', '=', 'approve')])
        for grat in gratuity:
            resignation_request = self.env['hr.resignation'].search(
                [('employee_id', '=', grat.employee_name.id), ('state', '=', 'approved')], limit=1)
            if resignation_request:
                if resignation_request.reason == 'termination':
                    grat.employee_name.state = 'terminated'
                    # grat.employee_name.active = False
                    if grat.employee_name.contract_id:
                        grat.employee_name.contract_id.state = 'close'
                if resignation_request.reason == 'resignation':
                    grat.employee_name.state = 'resigned'
                    if grat.employee_name.contract_id:
                        grat.employee_name.contract_id.state = 'close'

