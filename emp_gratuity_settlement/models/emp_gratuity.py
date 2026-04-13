# -*- coding: utf-8 -*-
import datetime
from datetime import datetime
from calendar import monthrange


from dateutil.relativedelta import relativedelta
from odoo import fields, models, api, exceptions, _
from odoo.exceptions import ValidationError,UserError
import calendar
date_format = "%Y-%m-%d"
from num2words import num2words
import string

from datetime import timedelta
import calendar as pycal



class HrEmployeeInfo(models.Model):
    _inherit = "hr.employee"
    _order = 'emp_id asc'



    year_of_service = fields.Float(string='Year Of Service',store = True,digits=(12,1))



    @api.model
    def calculate_employee_year_of_service(self):
        employees = self.env['hr.employee'].search([])
        for rec in employees:
            if rec.joining_date:
                today = fields.Date.today()
                print('today', today)
                # num_of_years = (self.joining_date-today).years
                worked_years = round((today - rec.joining_date).days / 365, 1)
                # worked_years = ((today - rec.joining_date).days / 365)

                print('worked', worked_years)

                rec.year_of_service = worked_years
            else:
                print('no join_date')
                rec.year_of_service = 0

class EmployeeGratuity(models.Model):
    _name = 'hr.gratuity'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Employee Gratuity"

    state = fields.Selection([
        ('draft', 'Draft'),
        ('validate', 'Validated'),
        ('approve', 'Approved'),
        ('cancel', 'Cancelled')],
        default='draft', track_visibility='onchange')
    date = fields.Date(string="Date", default=fields.Date.today())
    name = fields.Char(string='Reference', copy=False, readonly=True, default=lambda self: _('New'))
    employee_name = fields.Many2one('hr.employee',string='Employee', required=True)
    contract_id = fields.Many2one('hr.version',string='Contract',store=True)
    # basic_salary = fields.Monetary(string='Basic Salary')
    salary = fields.Monetary(string='Basic Salary',compute='compute_package',store=True)
    hra_allw = fields.Monetary(string='House Rent Allowance',compute='compute_package',store=True)
    living_allw = fields.Monetary(string='Position Allowance',compute='compute_package',store=True)
    transportation_allw = fields.Monetary(string='Transportation Allowance', compute='compute_package', store=True)
    food_allw = fields.Monetary(string='Food Allowance', compute='compute_package', store=True)
    prof_allw = fields.Monetary(string='Fuel Allowance', compute='compute_package', store=True)
    ls_allw = fields.Monetary(string='LS Allowance', compute='compute_package', store=True)
    social_allw = fields.Monetary(string='Telephone Allowance', compute='compute_package', store=True)


    med_allw = fields.Monetary(string='Medical Allowance', compute='compute_package', store=True)


    da = fields.Monetary(string='DA',compute='compute_package',store=True)


    property_allw = fields.Monetary(string='Property Allowance',compute='compute_package',store=True)
    # proj_allw = fields.Monetary(string='Project',compute='compute_package',store=True)
    # tel_allw = fields.Monetary(string='Telephone',compute='compute_package',store=True)
    # sched_allw = fields.Monetary(string='Scheduled',compute='compute_package',store=True)
    other_allw = fields.Monetary(string='Other',compute='compute_package',store=True)
    settlement_salary = fields.Monetary(string='Settlement Salary',compute='compute_package',store=True)
    gratuity_confirm_date = fields.Date()
    total_leaves_taken = fields.Many2many('hr.leave', string='leaves')
    additional_payslip = fields.Many2many('hr.payslip', string='payslips')
    net_salary = fields.Integer(string=" Net Salary")
    total_gratuity_salary = fields.Integer(string="total amount")
    days_21 = fields.Boolean(string='21 days',default = False)
    days_28 = fields.Boolean(string='28 days',default = False)
    days_30 = fields.Boolean(string='30 days',default = False)
    total = fields.Integer(string=" Total")

    current_no_of_leaves = fields.Float('Current Number Of Leaves(paid)', readonly=1)
    current_leave_amount = fields.Float('Total Leave Amount', readonly=1)
    comments = fields.Text('Reason')
    joined_date = fields.Date(string="Joined Date", related='employee_name.joining_date',store=True)
    worked_years = fields.Float(string="Total Work Years",related='employee_name.year_of_service',store=True)
    last_month_salary = fields.Integer(string="Salary", required=True, default=0)
    allowance = fields.Float(string="Dearness Allowance", default=0)

    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.user.company_id.currency_id)
    company_id = fields.Many2one('res.company', 'Company',  default=lambda self: self.env.user.company_id)
    date_of_exit = fields.Date(string='Last Working Day', compute='compute_package',store=True)
    gratuity = fields.Integer()
    words = fields.Char(string="Amount in Words", store=True,compute='compute_amount')

    ticket_allowance = fields.Float(string='Ticket Allowance')
    overtime_allowance = fields.Float(string='Overtime Allowance')
    other_allowance = fields.Float(string='Other Allowance')

    loan_deduction = fields.Float(string='Loan Deduction')
    other_deduction = fields.Float(string='Other Deduction')
    last_payslip_id = fields.Many2one('hr.payslip',string='Last Payslip')

    entitle_leave_pay = fields.Integer(string='Entitle Leave Days', readonly=True)
    total_working_days = fields.Integer(string='Total Working Days', readonly=True)
    number_of_leave_days = fields.Integer(string='Number of Leave Days', readonly=True)
    total_unpaid_leaves_taken = fields.Integer(string='Unpaid Leaves Taken', readonly=True)
    final_leave_in_cash = fields.Float(string='Leave Salary', readonly=True)

    total_pending_allowance_amount = fields.Float(string="Payable Allowance Amount", default=0,readonly=True)
    total_pending_deduction_amount = fields.Float(string="Payable Deduction Amount", default=0,readonly=True)
    gratuity_days = fields.Integer(string='Gratuity', readonly=True)
    gratuity_entitle_days = fields.Float(string='Entitle Days (21/365)', readonly=True)
    gratuity_amount = fields.Float(string="Gratuity Amount", default=0,
                                     readonly=True, help=("Gratuity is calculated based on the "
                                                         "equation (Basic Salary * Number of years of service * 21)  + (Final leave in cash)"))
    gratuity_payable = fields.Float(string="Gratuity Payable", default=0,
                                     readonly=True)
    total_payable_amount = fields.Float(string="Total Payable", default=0,store=True,
                                     readonly=True)

    exit_month_amount = fields.Float(string="Exit Month Pay", default=0, store=True,
                                        readonly=True)


    prepared_by = fields.Many2one('hr.employee',string='Prepared By')
    checked_by = fields.Many2one('hr.employee',string='Checked By')
    noted_by = fields.Many2one('hr.employee',string='Noted By')
    approved_by = fields.Many2many('hr.employee',string='Approved By')

    last_payslip_id = fields.Many2one('hr.payslip', string='Exit Month Payslip')
    exit_month_net = fields.Monetary(string='Exit Month Net', compute='_compute_exit_month_amounts',
                                     currency_field='currency_id', store=False)
    exit_month_gross = fields.Monetary(string='Exit Month Gross', compute='_compute_exit_month_amounts',
                                       currency_field='currency_id', store=False)

    # === public actions ===

    def action_create_exit_month_payslip(self):
        """Create/Reuse a normal payslip for the partial exit month (1st -> exit-1),
        so salary rules prorate exactly like normal payroll. No leave math here.
        """
        for rec in self:
            if not rec.employee_name or not rec.contract_id:
                raise UserError(_("Employee or active Contract is missing."))
            if not rec.date_of_exit:
                raise UserError(_("Set the Last Working Day before creating the exit payslip."))

            exit_dt = fields.Date.to_date(rec.date_of_exit)
            period_start = exit_dt.replace(day=1)
            period_end = exit_dt - timedelta(days=1)
            days_in_month = pycal.monthrange(exit_dt.year, exit_dt.month)[1]
            days_worked = exit_dt.day - 1
            if days_worked <= 0:
                # Leaving on the 1st → nothing to pay in that month
                # (You can change this to silently skip if preferred.)
                continue
            
            # timesheet_objs = self.env['account.analytic.line'].search([
            #     ('employee_id', '=', rec.employee_id.id),
            #     ('date', '>=', rec.period_start),
            #     ('date', '<=', rec.period_end),
            # ])
            timesheets_created = rec._generate_exit_employee_timesheets(
                period_start, 
                period_end
            )
            # print("timesheets_created",timesheets_created)

            # Reuse if present
            existing = self.env['hr.payslip'].search([
                ('employee_id', '=', rec.employee_name.id),
                ('date_from', '=', period_start),
                ('date_to', '=', period_end),
                ('state', 'in', ['draft', 'verify', 'done']),
            ], limit=1)
            if existing:
                rec.last_payslip_id = existing.id
                # Ensure it’s computed
                if existing.state == 'draft':
                    existing.compute_sheet()
                continue

            # Pick structure: contract → structure_type.default_struct → BASE
            structure = rec.contract_id.struct_id \
                        or (rec.contract_id.structure_type_id and rec.contract_id.structure_type_id.default_struct_id) \
                        or self.env['hr.payroll.structure'].search([('code', '=', 'BASE')], limit=1)
            if not structure:
                raise UserError(_("No payroll structure found (contract structure or code 'BASE')."))

            # Worked days to let rules prorate
            cal = rec.employee_name.resource_calendar_id
            hours_per_day = getattr(cal, 'hours_per_day', 8.0) or 8.0
            worked_days_vals = [{
                'name': _('Worked Days (Exit Month)'),
                'code': 'WORK100',  # match your rules’ worked days code
                'number_of_days': float(days_worked),
                'number_of_hours': float(days_worked) * float(hours_per_day),
                'contract_id': rec.contract_id.id,
            }]

            slip_vals = {
                'name': _('Exit Month Payslip - %s') % rec.employee_name.name,
                'employee_id': rec.employee_name.id,
                'company_id': rec.company_id.id,
                'contract_id': rec.contract_id.id,
                'struct_id': structure.id,
                'date_from': period_start,
                'date_to': period_end,
                'worked_days_line_ids': [(0, 0, wd) for wd in worked_days_vals],
            }
            # Optional: if your rules use these custom fields
            if 'current_month_days' in self.env['hr.payslip']._fields:
                slip_vals['current_month_days'] = days_in_month
            if 'work_days' in self.env['hr.payslip']._fields:
                slip_vals['work_days'] = days_worked

            payslip = self.env['hr.payslip'].create(slip_vals)
            payslip.compute_sheet()
            rec.last_payslip_id = payslip.id

    def _generate_exit_employee_timesheets(self, date_from, date_to):
        """
        Generate missing timesheets for exit employee's final period.
        """
        self.ensure_one()
        
        if not self.employee_name:
            return False
        
        today = fields.Date.today()
        end_date = date_to
        

        existing_timesheets = self.env['account.analytic.line'].search([
            ('employee_id', '=', self.employee_name.id),
            ('date', '>=', date_from),
            ('date', '<=', end_date),
        ])
        existing_dates = set(ts.date for ts in existing_timesheets)

        leave_dates = self._get_employee_leave_dates(date_from, end_date)
        
        default_project = self.env['project.project'].search([('name', '=', 'Internal')], limit=1)
        
        if not default_project:
            raise ValidationError(_('No default project for employee. Cannot generate timesheets.'))
        
        # Generate missing timesheets
        created_count = 0
        current_day = date_from
        while current_day <= end_date:
            if (current_day not in existing_dates and 
                current_day not in leave_dates):
                try:
                    self.env['account.analytic.line'].create({
                        'employee_id': self.employee_name.id,
                        'date': current_day,
                        'company_id': self.employee_name.company_id.id,
                        'name': _('Auto-generated for exit settlement (Exit Date: %s)') % self.date_of_exit,
                        'project_id': default_project.id,
                        'unit_amount': 8.0,
                    })
                    created_count += 1
                        
                except Exception as e:
                    raise ValidationError(_(f'Failed to create timesheet for {self.employee_name.name} on {current_day}: {str(e)}'))
            
            current_day += timedelta(days=1)
        
        return created_count
    
    
    def _get_employee_leave_dates(self, date_from, date_to):
        """Get leave dates for employee (only EL/UP/UL)"""
        self.ensure_one()
        
        leave_dates = set()
        
        leaves = self.env['hr.leave'].search([
            ('employee_id', '=', self.employee_name.id),
            ('state', '=', 'validate'),
            ('request_date_from', '<=', date_to),
            ('request_date_to', '>=', date_from),
            ('holiday_status_id.code', 'in', ['EL', 'UP', 'UL'])
        ])
        
        for leave in leaves:
            current = leave.request_date_from
            while current <= leave.request_date_to:
                if date_from <= current <= date_to:
                    leave_dates.add(current)
                current += timedelta(days=1)
        
        return leave_dates

    # === helpers used by report & totals ===

    def _get_payslip_rule_total(self, code):
        """Sum a payslip rule by code from the exit-month payslip."""
        self.ensure_one()
        if not self.last_payslip_id:
            return 0.0
        return sum(self.last_payslip_id.line_ids.filtered(lambda l: l.code == code).mapped('total'))

    @api.depends('last_payslip_id.line_ids.total')
    def _compute_exit_month_amounts(self):
        for rec in self:
            if not rec.last_payslip_id:
                rec.exit_month_net = 0.0
                rec.exit_month_gross = 0.0
                continue
            # Adjust codes if your structure uses different ones
            rec.exit_month_net = rec._get_payslip_rule_total('NET')
            rec.exit_month_gross = rec._get_payslip_rule_total('GROSS')

    @api.depends('employee_name')
    def compute_package(self):
        for rec in self:
            exit_date = self.env['hr.resignation'].search(
                [('employee_id', '=', rec.employee_name.id), ('state', '=', 'approved')], limit=1).approved_relieving_date
            if not rec.date_of_exit and exit_date:
                rec.date_of_exit = exit_date
                print("exit_date",exit_date,rec.employee_name.name)

                ##### splitup for month days calculation --- Currently Disabled #####
                # number_of_days_in_exit_date = exit_date.day
                # total_days = 0
                # month_days = 0
                # if number_of_days_in_exit_date >= 26:
                #     ### Exit Date with same paysllip month ####
                #     total_days = number_of_days_in_exit_date - 26
                #     month = int(exit_date.month)
                #     year = int(exit_date.year)
                #     month_days = monthrange(year, month)[1]
                # else:
                #     ### Exit Date with two merged payslip months ###
                #     previous_month_payslip_period_start = (exit_date - relativedelta(months=1)).replace(day=26)
                #     month = int(previous_month_payslip_period_start.month)
                #     year = int(previous_month_payslip_period_start.year)
                #     month_days = monthrange(year, month)[1]
                #     # print("month_end",no_of_days)
                #     # month_days=no_of_days
                #
                #     total_days = (exit_date - previous_month_payslip_period_start).days+1
                #     print("total days",total_days)
                rec.contract_id = rec.employee_name.contract_id.id
                contract_id = rec.employee_name.contract_id



                # rec.salary = round((contract_id.wage/month_days)*(total_days))
                rec.salary = contract_id.basic
                # rec.transportation_allw = round((contract_id.transportation_allowance/month_days)*(total_days))travel_allowance
                rec.transportation_allw = contract_id.travel_allowance
                # rec.accom_allw = round(contract_id.accommodation_allowance)
                rec.hra_allw = contract_id.hra
                rec.food_allw = contract_id.meal_allowance
                rec.prof_allw = contract_id.fuel_allowance
                rec.ls_allw = contract_id.ls
                rec.living_allw = contract_id.position_allowance
                # rec.da = contract_id.da
                # rec.med_allw = contract_id.medical_allowance
                rec.social_allw = contract_id.telephone
                # rec.property_allw = contract_id.property_allowance
                # rec.other_allw = contract_id.other_allowance
                rec.settlement_salary = 0

    # @api.onchange('employee_name')
    # def set_employee_domain(self):
    #     id_list = [x.employee_id.id for x in self.env['hr.resignation'].search([('state','=','approved')])]
    #     return {'domain': {'employee_name': [('id', 'in', id_list)
    #                                         ],
    #                        }}

    @api.depends('total_payable_amount')
    def compute_amount(self):
        for i in self:
            try:
                test = num2words(42, lang='en')
            except NotImplementedError:
                lang = 'en'
            i.words = num2words(i.total_payable_amount, lang='en')
            i.words = str(i.words).replace('point', 'and')
            i.words = string.capwords(i.words)

            return True

    # assigning the sequence for the record
    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('hr.gratuity')
        return super(EmployeeGratuity, self).create(vals)

    # Check whether any Gratuity request already exists
    # @api.onchange('employee_name')
    # @api.depends('employee_name')
    # def check_request_existence(self):
    #     for rec in self:
    #         if rec.employee_name:
    #             gratuity_request = self.env['hr.gratuity'].search([('employee_name', '=', rec.employee_name.id),
    #                                                                ('state', 'in', ['draft', 'validate', 'approve', 'cancel'])])
    #             if gratuity_request:
    #                 raise ValidationError(_('A Settlement request is already processed'
    #                                         ' for this employee'))

    def assign_last_payslip(self):
        if not self.last_payslip_id:
            first_day_of_exit = self.date_of_exit.replace(day=1)
            last_payslip = self.env['hr.payslip'].search([('date_from','=',first_day_of_exit),('state','=','confirm')],limit=1)
            number_of_payslip_days = int(self.date_of_exit.day)
            structure_id = self.env['hr.payroll.structure'].search([('code','=','BASE')],limit=1)
            if not last_payslip:
                last_payslip =  self.env['hr.payslip'].create({'employee_id':self.employee_name.id,
                                                               'contract_id':self.employee_name.contract_id.id,
                                                               'struct_id':structure_id.id if structure_id else self.contract_id.struct_id.id,
                                                               'date_from':first_day_of_exit,
                                                               'date_to':self.date_of_exit,
                                                               'name':'Salary Slip of {} for {}-{}'.format(self.employee_name.name,first_day_of_exit.strftime("%B"),first_day_of_exit.strftime("%Y"))},)
            if last_payslip.work_days != number_of_payslip_days:
                last_payslip.write({'work_days':number_of_payslip_days,
                                    'current_month_days':calendar.monthrange(self.date_of_exit.year, self.date_of_exit.month)[1]})
            last_payslip.sudo().compute_sheet()
            self.write({'last_payslip_id':last_payslip})

    def _compute_leave_cash(self, employee, end_date, *, exclude_nonencashable=True):
        """
        Accrued leave days = days between anchor -> end_date, * (annual_leave_days / 365)

        """
        if not employee or not end_date:
            return {'days': 0.0, 'amount': 0.0, 'anchor': False,
                    'service_days_net': 0, 'days_per_year': 0}

        # anchor: last rejoin -> else joining/contract start
        rejoin = employee.sudo().env['employee.rejoin'].search(
            [('employee_id', '=', employee.id), ('state', '=', 'done')],
            order='effective_date desc', limit=1)
        anchor = rejoin.effective_date or employee.joining_date

        if not anchor:
            raise UserError(_("Missing base date: set Joining Date or a Rejoin record."))

        if end_date <= anchor:
            return {'days': 0.0, 'amount': 0.0, 'anchor': anchor,
                    'service_days_net': 0, 'days_per_year': 0}

        # net service days in window
        service_days = (end_date - anchor).days
        # non_enc = 0.0
        # if exclude_nonencashable:
        #     non_enc = sum(employee.env['hr.leave'].search([
        #         ('employee_id', '=', employee.id),
        #         ('state', '=', 'validate'),
        #         ('holiday_status_id.encashable', '=', False),
        #         ('request_date_from', '>=', anchor),
        #         ('request_date_to', '<', end_date),
        #     ]).mapped('number_of_days'))
        service_days_net = service_days

        # policy: entitlement per year and daily divisor
        days_per_year = 21


        divisor = 30

        # compute
        accrued_days = (service_days_net * days_per_year) / 365.0
        daily_rate = float(employee.contract_id.basic or 0.0) / float(divisor)
        amount = accrued_days * daily_rate

        return {
            'days': round(accrued_days, 2),
            'amount': round(amount, 2),
            'anchor': anchor,
            'service_days_net': service_days_net,
            'days_per_year': days_per_year,
        }

    def calculate_settlement(self):
        for rec in self:
            '''Leave Salary Calculations'''
            entitle_leave_days = 28 if rec.employee_name.year_of_service >= 5 else 21
            leaves = self.env["hr.leave.report"].search([('employee_id', '=', rec.employee_name.id)])
            # total_balance_paid_leaves = sum([i.number_of_days for i in leaves if i.holiday_status_id.encashable == True and i.state == 'validate'])
            # print('total_balance_paid_leaves',total_balance_paid_leaves)
            total_unpaid_leaves_taken = sum(self.env['hr.leave'].search([('employee_id', '=', self.employee_name.id),('holiday_status_id.code','=','UP'),('state', '=', 'validate')]).mapped('number_of_days'))
            total_service_days = (rec.date_of_exit - rec.joined_date).days + 1
            check_for_last_annual_leave = self.env['hr.leave'].search([('employee_id','=',rec.employee_name.id),'|',('holiday_status_id.code', '=', 'AL'),('holiday_status_id.name', '=','Annual'),('employee_id', '=', rec.employee_name.id),('state', '=', 'validate')],order='date_to desc',limit=1)
            if check_for_last_annual_leave:
                total_service_days = (rec.date_of_exit - check_for_last_annual_leave.request_date_to).days + 1
                total_unpaid_leaves_taken = sum(self.env['hr.leave'].search([('employee_id', '=', self.employee_name.id), ('holiday_status_id.encashable', '=', False),('request_date_from','>',check_for_last_annual_leave.request_date_to),('state', '=', 'validate')]).mapped('number_of_days'))
            total_working_days = total_service_days - total_unpaid_leaves_taken
            '''Actually here calculating the balance annual leave allocations with total working days between exit date and last leave date or from joining date if no annual leaves are taken.
               It might be similar to the total balance annual leaves in our system.
               For getting same value for their requirement we use this calculation.'''
            number_of_leave_days = round((total_working_days * entitle_leave_days)/365)

            leave_res = self._compute_leave_cash(rec.employee_name, rec.date_of_exit)
            leave_salary = leave_res['amount']
            print(leave_salary)
            exit_month_amount =0
            rec.action_create_exit_month_payslip()


            # leave_salary = ((rec.contract_id.basic)/30) * number_of_leave_days

            '''Pending Payslip'''
            # rec.assign_last_payslip()

            '''Gratuity Calculations'''
            gratuity_entitle_days = (total_service_days * 21)/365
            check_pending_earnings = sum(self.env['hr.deduction.line'].search([('deduction_id.type','=','earnings'),('deduction_id.employee_id','=',rec.employee_name.id),('deduction_id.state','in',['validate','approve']),('paid','=',False)]).mapped('amount'))
            check_pending_deductions = abs(sum(self.env['hr.deduction.line'].search([('deduction_id.type','=','deductions'),('deduction_id.employee_id','=',rec.employee_name.id),('deduction_id.state','in',['validate','approve']),('paid','=',False)]).mapped('amount')))
            gratuity_amount = round(((rec.contract_id.basic*gratuity_entitle_days/30) + check_pending_earnings) - check_pending_deductions)
            gratuity_payable =  gratuity_amount + leave_salary + rec.exit_month_net
            print(gratuity_amount,gratuity_payable)
            vals = {
                    'entitle_leave_pay': entitle_leave_days,
                    'total_working_days':total_working_days,
                    'number_of_leave_days':number_of_leave_days,
                    'final_leave_in_cash':leave_salary,
                    'total_unpaid_leaves_taken':total_unpaid_leaves_taken,
                    'gratuity_days':total_service_days,
                    'total_pending_allowance_amount':check_pending_earnings,
                    'total_pending_deduction_amount':check_pending_deductions,
                    'gratuity_entitle_days':gratuity_entitle_days,
                    'gratuity_amount':gratuity_amount,
                    'gratuity_payable':gratuity_amount,
                    'net_salary':gratuity_payable,
                     }
            rec.write(vals)
            # rec.total_payable_amount = round((rec.final_leave_in_cash + rec.gratuity_amount), 2)
            rec.total_payable_amount = round(( gratuity_payable), 2)
    # @api.onchange('employee_name')
    # def FinalCashCalculation(self):
    #     for rec in self:
    #         if rec.employee_name:
    #             gratuity_request = self.env['hr.gratuity'].search([('employee_name', '=', rec.employee_name.id),
    #                                                                ('state', 'in', ['draft', 'validate', 'approve'])])
    #             if gratuity_request:
    #                 raise ValidationError(_('A Settlement request is already processed'
    #                                         ' for this employee'))
    #
    #             if rec.employee_name.joining_date:
    #                 rec.joined_date = rec.employee_name.joining_date
    #             leaves = self.env["hr.leave.report"].search([('employee_id', '=', rec.employee_name.id)])
    #             unpaid = sum(
    #                 [i.number_of_days for i in leaves if i.holiday_status_id.encashable == True and i.state == 'validate'])
    #             contract = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id), ('state', '=', 'open')],
    #                                                       limit=1)
    #             salary = (contract.wage)
    #
    #             if unpaid > 0:
    #                 # hours = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id)]).work_hours
    #                 # per_hour = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id)]).hourly
    #                 self.current_no_of_leaves = unpaid
    #                 self.current_leave_amount = round(unpaid * (salary / 30))
    #                 self.final_leave_in_cash = round(unpaid * (salary / 30))
    #                 # vals={'current_no_of_leaves':unpaid,'current_leave_amount':(unpaid*(salary/30))}
    #                 # self.env['hr.gratuity'].search([('employee_name', '=', self.employee_name.id)]).write(vals)
    #             else:
    #                 self.current_no_of_leaves = 0
    #                 self.current_leave_amount = 0
    #                 self.final_leave_in_cash = 0
    #
    # def validate_function(self):
    #     unpaid_leave_days = 0
    #     leave = self.env['hr.leave'].search(
    #         [('employee_id', '=', self.employee_name.id), ('state', '=', 'validate')])
    #     vals = []
    #     for i in leave:
    #         if i.holiday_status_id.encashable == False:
    #             unpaid_leave_days = unpaid_leave_days + i.number_of_days
    #         vals.append((i.id))
    #         self.write({'total_leaves_taken': [(6, 0, vals)]})
    #
    #     for i in self:
    #         checkk = self.env['hr.resignation'].search([('employee_id', '=', i.employee_name.id),
    #                                                 ('state', 'in', ['approved'])])
    #     if not checkk:
    #         raise ValidationError(_('The Employee is not resigned'))
    #
    #     resigned=self.env['hr.resignation'].search([('employee_id','=',self.employee_name.id),('state', 'in', ['approved'])]).approved_relieving_date
    #
    #     worked_years = round(((resigned - self.joined_date).days - unpaid_leave_days)/365, 2)
    #
    #     if worked_years < 1:
    #
    #         self.write({
    #             'state': 'draft'})
    #
    #
    #         resigned=self.env['hr.resignation'].search([('employee_id','=',self.employee_name.id),('state', 'in', ['approved'])]).approved_relieving_date
    #         worked_years = round(((resigned - self.joined_date).days - unpaid_leave_days)/365, 2)
    #
    #         self.worked_years = worked_years if not self.worked_years else self.worked_years
    #
    #         raise exceptions.except_orm(_('Employee Working Period in this contract is less than 1 Year'),
    #                                     _('Only an Employee with minimum 1 years of working in current contract, will get the Gratuity'))
    #     else:
    #
    #
    #         resigned=self.env['hr.resignation'].search([('employee_id','=',self.employee_name.id),('state', 'in', ['approved'])]).approved_relieving_date
    #         worked_years = round(((resigned - self.joined_date).days - unpaid_leave_days)/365, 2)
    #         # month = int(resigned.month)
    #         # year = int(resigned.year)
    #         # month_days = monthrange(year, month)[1]
    #
    #         self.worked_years = worked_years if not self.worked_years else self.worked_years
    #
    #         cr = self._cr  # find out the correct  date of last salary of  employee
    #
    #         query = """select amount from hr_payslip_line psl
    #                    inner join hr_payslip ps on ps.id=psl.slip_id
    #                    where ps.employee_id="""+str(self.employee_name.id)+\
    #                    """and ps.state='done' and psl.code='NET'
    #                    order by ps.date_from desc limit 1"""
    #
    #         cr.execute(query)
    #         data = cr.fetchall()
    #         if data :
    #              last_salary = data[0][0]
    #         else :
    #             last_salary = 0
    #
    #         contract=self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id), ('state', '=', 'open')])
    #         # self.last_month_salary = (contract.wage + contract.transportation_allowance + contract.hra_allowance + contract.food_allowance + contract.fuel_allowance + contract.other_allowance + contract.mobile_allowance)
    #         self.last_month_salary = (contract.wage)
    #
    #         resigned = self.env['hr.resignation'].search(
    #             [('employee_id', '=', self.employee_name.id),('state','=','approved')],limit=1).approved_relieving_date
    #         worked_years = round(((resigned - self.joined_date).days - unpaid_leave_days) / 365, 2)
    #         amount = ((contract.wage / 30) * (self.worked_years) * 21) + (self.final_leave_in_cash) + int(
    #             self.allowance)
    #         # if worked_years >= 1 and worked_years < 5:
    #         #     amount = ((contract.wage/30) * (self.worked_years) * 21) + (self.final_leave_in_cash) + int(self.allowance)
    #         #     print('experience 1-5',amount)
    #         # elif worked_years >= 5:
    #         #     amount = ((contract.wage/30) * (self.worked_years) * 28) + (self.final_leave_in_cash) + int(self.allowance)
    #         #     print('experience > 5', amount)
    #         # elif worked_years >= 10 :
    #         #     amount = ((contract.wage/30)  * (self.worked_years) * 30) + (self.final_leave_in_cash) + int(self.allowance)
    #         #     print('experience above 10', amount)
    #         self.gratuity_amount = round(amount) if self.state == 'approve' else 0
    #
    #
    #         self.write({
    #             'state': 'validate'})
    #
    #
    # def approve_function(self):
    #     # if not self.allowance == False:
    #     #     if not self.allowance.isdigit():
    #     #         raise ValidationError(_('Allowance value should be numeric !!'))
    #
    #     self.write({
    #         'state': 'approve'
    #     })
    #     wage = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id),('state','=','open')]).wage
    #     con_sal = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id),('state','=','open')]).wage
    #     self.basic_salary = con_sal
    #     # con_hra = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id),('state','=','open')]).hra_allowance
    #     # self.hra_allw = con_hra
    #     # con_other = self.env['hr.contract'].search([('employee_id', '=', self.employee_name.id),('state','=','open')]).other_allowance
    #     # self.other_allw = con_other
    #
    #     # self.last_month_salary = wage
    #     # month = int(self.date_of_exit.month)
    #     # year = int(self.date_of_exit.year)
    #     # month_days = monthrange(year, month)[1]
    #     amount = ((wage / 30) * (self.worked_years) * 21) + (self.final_leave_in_cash) + int(self.allowance)
    #     amount_without_leave = ((wage / 30) * (self.worked_years) * 21) + int(self.allowance)
    #     self.days_21 = True
    #     # if self.worked_years >= 1 and self.worked_years < 5:
    #     #     amount = ((wage / 30) * (self.worked_years) * 21) + (self.final_leave_in_cash) + int(self.allowance)
    #     #     amount_without_leave = ((wage / 30) * (self.worked_years) * 21)  + int(self.allowance)
    #     #     self.days_21 = True
    #     #     print('experience 1-5', amount)
    #     # elif self.worked_years >= 5:
    #     #     amount = ((wage / 30) * (self.worked_years) * 28) + (self.final_leave_in_cash) + int(self.allowance)
    #     #     amount_without_leave = ((wage / 30) * (self.worked_years) * 28) + int(self.allowance)
    #     #     self.days_28 = True
    #     #     print('experience > 5', amount)
    #     # elif self.worked_years >= 10:
    #     #     amount = ((wage / 30) * (self.worked_years) * 30) + (self.final_leave_in_cash) + int(self.allowance)
    #     #     amount_without_leave = ((wage / 30) * (self.worked_years) * 30) + int(self.allowance)
    #     #     self.days_30 = True
    #     #     print('experience above 10', amount)
    #     self.gratuity_amount = round(amount) if self.state == 'approve' else 0
    #     # without_leave_amnt = (((wage / 30) + int(self.allowance)) * (self.worked_years) * 21)
    #
    #     self.gratuity = round(amount_without_leave) if self.state == 'approve' else 0
    #     total_earnings = self.ticket_allowance + self.overtime_allowance + self.other_allowance
    #     total_deductions = self.loan_deduction + self.other_deduction
    #     total_package = self.salary + self.transportation_allw + self.accom_allw + self.food_allw + self.prof_allw + \
    #                     self.proj_allw + self.tel_allw + self.med_allw + self.sched_allw + self.other_allw
    #     self.settlement_salary = total_package
    #     self.total = (self.gratuity + self.final_leave_in_cash + total_package + total_earnings) - total_deductions
    #     self.gratuity_confirm_date = str(datetime.now())
    #
    #
    #     payslips = self.env['hr.payslip'].search([('employee_id', '=', self.employee_name.id),('state', '=', 'done'),('date_from', '>', self.date_of_exit)])
    #     net_salary_amt = 0
    #
    #     val = []
    #     for i in payslips:
    #         # if i.date_from > exit_date:
    #         val.append((i.id))
    #         self.write({'additional_payslip': [(6, 0, val)]})
    #     for i in payslips:
    #         for j in i.line_ids:
    #             if j.code == 'NET':
    #                 net_salary_amt = net_salary_amt + j.total
    #     self.net_salary = net_salary_amt
    #
    #     self.total_gratuity_salary = self.net_salary + self.final_leave_in_cash + self.gratuity
    #     self.employee_name.active = False

    def action_validate(self):
        self.calculate_settlement()
        self.write({
            'state': 'validate'
        })

    def action_approve(self):
        self.write({
            'state': 'approve'
        })

    def cancel_function(self):
        self.write({
            'state': 'cancel'
        })

    def draft_function(self):
        self.write({
            'state': 'draft'
        })


class ReportGratuitySettlement(models.AbstractModel):
    _name = 'report.emp_gratuity_settlement.report_employee_gratuity_custom'
    _description = 'Gratuity Settlement Report'
    
    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['hr.gratuity'].browse(docids)
        
        # Prepare salary data for each document
        report_data = {}
        for doc in docs:
            report_data[doc.id] = {
                'last_rejoining_date': self._get_last_rejoining_date(doc),
                'salary_breakdown': self._get_current_salary_breakdown(doc),
            }
        
        return {
            'doc_ids': docids,
            'doc_model': 'hr.gratuity',
            'docs': docs,
            'report_data': report_data,
        }
    
    def _get_last_rejoining_date(self, settlement):
        """
        Get the most recent rejoining date for the employee
        """
        if not settlement.employee_name:
            return False
        
        last_rejoining = self.env['employee.rejoin'].search([
            ('employee_id', '=', settlement.employee_name.id),
            ('state', '=', 'done')
        ], order='effective_date desc', limit=1)
        
        if last_rejoining and last_rejoining.effective_date:
            return last_rejoining.effective_date
        else:
            return False

    def _get_current_salary_breakdown(self, settlement):
        """
        Extract current salary breakdown from payslip
        """
        salary_breakdown = {
            'basic': 0.0,
            # 'transportation': 0.0,
            'hra': 0.0,
            'food': 0.0,
            'overtime': 0.0,
            'ls':0.0,
            # 'fuel': 0.0,
            'gross': 0.0,
            'net': 0.0,
        }
        print(settlement, '\n\n', settlement.last_payslip_id, settlement.last_payslip_id.line_ids,'\n\n')
        if not settlement.last_payslip_id or not settlement.last_payslip_id.line_ids:
            return salary_breakdown
        
        payslip = settlement.last_payslip_id
        
        # Map codes to dictionary keys
        code_mapping = {
            'BASIC': 'basic',
            # 'TRANS': 'transportation',
            'HRA': 'hra',
            'FA': 'food',
            'LS': 'ls',
            # 'FUEL': 'fuel',
        }
        
        for code, key in code_mapping.items():
            line = payslip.line_ids.filtered(lambda l: l.code == code)
            for i in payslip.line_ids:
                print('line code',i.code,i.total)
            if line:
                salary_breakdown[key] = line.total

        overtime_codes = ['OTA', 'OTH', 'OTP']
        total_overtime = 0.0
        
        for ot_code in overtime_codes:
            ot_line = payslip.line_ids.filtered(lambda l: l.code == ot_code)
            if ot_line:
                total_overtime += ot_line.total
        
        salary_breakdown['overtime'] = total_overtime

        salary_breakdown['net'] = settlement._get_payslip_rule_total('NET')
        
        # Calculate gross
        # salary_breakdown['gross'] = sum([
        #     salary_breakdown['basic'],
            # salary_breakdown['transportation'],
            # salary_breakdown['hra'],
            # salary_breakdown['food'],
            # salary_breakdown['fuel'],
        #     salary_breakdown['overtime']
        # ])
        print('\n\nsalary_breakdown',salary_breakdown)
        return salary_breakdown
