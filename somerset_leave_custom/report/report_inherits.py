from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
import string

class SomersetLeaveRequestFormManagement(models.AbstractModel):
    _name = 'report.somerset_leave_custom.report_leave_req_form_doc'
    _description = 'Management Leave Request Form'

    def get_no_of_days(self,employee_id,leave_id):
        last_rejoin_record = self.env['employee.rejoin'].search([('employee_id','=',employee_id.id),('leave_id','!=',leave_id.id),('effective_date','<',leave_id.request_date_from),('state','=','done'),'|',('leave_id.holiday_status_id.code','=','AL'),('leave_id.holiday_status_id.name','ilike','Annual')],order='effective_date desc',limit=1)
        no_of_days = ((leave_id.request_date_from - last_rejoin_record.effective_date).days + 1) if last_rejoin_record else 0
        return no_of_days

    def get_leave_history(self,employee_id,leave_id):
        leave_history_records = self.env['employee.rejoin.history'].search(
            [('employee_id', '=', employee_id.id), ('employee_rejoin_id.leave_id', '!=', leave_id.id),
             ('leave_from', '<', leave_id.request_date_from),
             # ('employee_rejoin_id.leave_id.holiday_status_id.code', '!=', 'CL')
             # '|',('employee_rejoin_id.leave_id.holiday_status_id.name', 'ilike', 'Annual'),('employee_rejoin_id.leave_id.holiday_status_id.code', '=', 'AL')
             ], limit=4, order='leave_from desc')
        return leave_history_records if leave_history_records else False

    def get_custom_datas(self, leave_ids):
        records = leave_ids
        final_custom_data_dict = {}
        if records:
            for rec in records:
                leave_ids = (rec)
                if rec.attach_leave_ids:
                    leave_ids += rec.attach_leave_ids
                leave_ids = leave_ids.sorted(key=lambda lv: lv.request_date_from)
                custom_datas_dict = {'no_of_days':self.get_no_of_days(employee_id=rec.employee_id,leave_id=leave_ids[0]),
                                     'leave_history':self.get_leave_history(employee_id=rec.employee_id,leave_id=leave_ids[0])}
                final_custom_data_dict.update({rec:custom_datas_dict})
        return final_custom_data_dict

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['hr.leave'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'hr.leave',
            'docs': docs,
            'custom_datas': self.get_custom_datas(leave_ids=docs),
        }