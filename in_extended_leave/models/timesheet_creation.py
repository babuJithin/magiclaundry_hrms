from odoo import models, api, fields
from datetime import timedelta
from logging import getLogger

_logger = getLogger(__name__)


class HrPayslipEmployees(models.TransientModel):
    _inherit = 'hr.payslip.employees'


    def compute_sheet(self):
        """Override compute_sheet to handle leave settlement timesheet generation"""
        res = super(HrPayslipEmployees, self).compute_sheet()

        # Process leave settlement if enabled
        if self.leave_settlement:
            self._process_leave_settlement()

        return res

    def _process_leave_settlement(self):
        """Process leave settlement for all selected employees"""
        # Get the payslip batch from context or active records
        batch_id = self.env.context.get('active_id')

        if not batch_id:
            _logger.warning("No active payslip batch found in context")
            return

        batch = self.env['hr.payslip.run'].browse(batch_id)

        if not batch.exists():
            _logger.warning(f"Payslip batch {batch_id} not found")
            return

        _logger.info(f"Processing leave settlement for batch {batch.name}")

        # Get all payslips in this batch
        payslips = self.env['hr.payslip'].search([
            ('payslip_run_id', '=', batch.id)
        ])

        _logger.info(f"Found {len(payslips)} payslips in batch")

        for payslip in payslips:
            self._handle_employee_settlement(payslip)

    def _handle_employee_settlement(self, payslip):
        employee = payslip.employee_id
        period_start = payslip.date_from
        period_end = payslip.date_to

        _logger.info(f"Processing settlement for {employee.name} from {period_start} to {period_end}")

        # Find the first validated leave on or after period start
        leave = self.env['hr.leave'].search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate'),
            ('request_date_from', '>=', period_start),
        ], order='request_date_from asc', limit=1)

        # Determine cutoff day (day before leave starts, or period end)
        cutoff_day = period_end
        if leave:
            # Set cutoff to the day before leave starts
            cutoff_day = leave.request_date_from - timedelta(days=1)
            _logger.info(
                f"Employee {employee.name}: Leave found on {leave.request_date_from}, cutoff set to {cutoff_day}")
        else:
            _logger.info(f"Employee {employee.name}: No leave found, using period end {cutoff_day}")

        # Generate timesheets from period start to cutoff day
        self._generate_timesheets_until(employee, period_start, cutoff_day)

    def _generate_timesheets_until(self, employee, date_from, cutoff_day):
        """Generate timesheets for all missing days up to cutoff_day"""
        analytic_line_env = self.env['account.analytic.line']

        # Get or create Internal project
        project = self.env['project.project'].search(
            [('name', '=', 'Internal')],
            limit=1
        )

        if not project:
            _logger.error("Internal project not found. Please create it first.")
            return

        current_day = date_from
        created_count = 0

        while current_day <= cutoff_day:
            # Check if timesheet already exists for this day
            existing = analytic_line_env.search([
                ('employee_id', '=', employee.id),
                ('date', '=', current_day),
                ('unit_amount', '!=', 0),
            ], limit=1)

            if not existing:
                # Create new timesheet entry
                try:
                    analytic_line_env.create({
                        'employee_id': employee.id,
                        'date': current_day,
                        'company_id': employee.company_id.id,
                        'project_id': project.id,
                        'unit_amount': 8.0,
                        'name': 'Auto Timesheet (Settlement)',
                    })
                    created_count += 1
                except Exception as e:
                    _logger.error(f"Error creating timesheet for {employee.name} on {current_day}: {str(e)}")

            current_day += timedelta(days=1)

        if created_count > 0:
            _logger.info(f"Created {created_count} timesheets for {employee.name} from {date_from} to {cutoff_day}")
        else:
            _logger.info(f"No timesheets created for {employee.name} - all days already have entries")