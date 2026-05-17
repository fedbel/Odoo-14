from odoo import models, api, fields, _
from odoo.exceptions import UserError

class LegalContractAmendment(models.AbstractModel):
    _name = 'report.clm.legal_contract_amendment_template'
    _description = 'Legal Contract Amendment Template Generation'

    def _get_templates(self, amendments):
        res = {}

        for amendment in amendments:
            if amendment.is_external :
                raise UserError(_('This amendment is external and has no template. Please consult the attached files'))
            arguments = {}
            
            for field in self.env['legal.contract.template.fields'].search([('template_type', '=', amendment.template_id.template_type)]):
                try:
                    arguments.update({field.name: eval('amendment.' + field.field_name)})
                except:
                    raise UserError(_(
                        'Please check the field: {} for the amendment : {} !'.format(field.name, amendment.amendment_title)))

            if not amendment.template_id.template:
                raise UserError(_(f'Please select a template before printing the amendment.'))
            else:
                templ = amendment.template_id.template.format(**arguments)
                res.update({
                    amendment.id: templ
                })
        
        return res

    @api.model
    def _get_report_values(self, docids, data=None):
        _logger.info(f"Fetching report values for docids: {docids}")
        amendments = self.env['legal.contract.amendment'].browse(docids)
        records = self._get_templates(amendments)
        _logger.info(f"Report values: {records}")
        return {
            'doc_ids': docids,
            'doc_model': 'legal.contract.amendment',
            'docs': amendments,
            'data': data,
            'records': records,
        }
