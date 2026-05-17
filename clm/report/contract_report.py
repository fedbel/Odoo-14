from odoo import models, api, fields, _
from odoo.exceptions import UserError, ValidationError

class LegalContract(models.AbstractModel):
    _name = 'report.clm.legal_contract_template'
    _description = 'Legal Contract Template Generation'

    def _get_templates(self, contracts):
        res = {}

        for contract in contracts:
            if contract.contract_type == 'external':
                raise UserError(_('This contract is external and has no template. Please consult the attached files'))
            if not contract.partner_id.title:
                raise UserError(_('Please fill the representative title for {} for contract {}.').format(contract.partner_id.name, contract.order_number))
            if not contract.partner_id.representative_name:
                raise UserError(_('Please fill the representative name for {} for contact {}.').format(contract.partner_id.name, contract.order_number))

            if not contract.partner_id.function:
                raise UserError(_('Please fill the function of the partner\'s representative for contract {}.').format(contract.order_number))

            if not contract.partner_id.street:
                raise UserError(_('Please fill the address for {} for contract {}.').format(contract.partner_id.name, contract.order_number))
            
            if not contract.partner_id.commercial_register:
                raise UserError(_('Please fill the trade register n° for {} for contract {}.').format(contract.partner_id.name, contract.order_number))
            
            arguments = {}
            
            for field in self.env['legal.contract.template.fields'].search([('template_type', '=', contract.template_id.template_type)]):
                try:
                    arguments.update({field.name: eval('contract.' + field.field_name)})
                except:
                    raise UserError(_(
                        'Please check the field: {} for the contract : {} !'.format(field.name, contract.order_number)))

            
            if not contract.template_id.template:
                raise ValidationError(_('Please select a template before printing the contract {}.').format(contract.order_number))
            else:
                templ = contract.template_id.template.format(**arguments)
                res.update({
                    contract.id: templ
            })
        
        return res

    @api.model
    def _get_report_values(self, docids, data=None):
        _logger.info(f"Fetching report values for docids: {docids}")
        contracts = self.env['legal.contract'].browse(docids)
        records = self._get_templates(contracts)
        return {
            'doc_ids': docids,
            'doc_model': 'legal.contract',
            'docs': contracts,
            'data': data,
            'records': records,
        }
