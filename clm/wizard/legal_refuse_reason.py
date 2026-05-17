from odoo import api, fields, models, _
from odoo.exceptions import UserError


class LegalRefuseReason(models.TransientModel):
    _name = 'legal.refuse.reason'
    _description = 'Get Refuse Reason'

    refuse_reason_id = fields.Many2one('refuse.reason', _('Reason'), required=True)
    contract_request_id = fields.Many2one('contract.request', default=lambda self: self.env.context.get('default_contract_request_id'))
    amendment_request_id = fields.Many2one('amendment.request', default=lambda self: self.env.context.get('default_amendment_request_id'))
    contract_id = fields.Many2one('legal.contract', default=lambda self: self.env.context.get('default_contract_id'))
    amendment_id = fields.Many2one('legal.contract.amendment', default=lambda self: self.env.context.get('default_amendment_id'))

    is_contract_request = fields.Boolean(string="Is Contract Request", compute='_compute_is_contract_request')
    is_amendment_request = fields.Boolean(string="Is Amendment Request", compute='_compute_is_amendment_request')
    is_contract = fields.Boolean(string="Is Legal Contract", compute='_compute_is_contract')
    is_amendment = fields.Boolean(string="Is Amendment", compute='_compute_is_amendment')

    @api.depends('contract_request_id')
    def _compute_is_contract_request(self):
        for record in self:
            record.is_contract_request = bool(record.contract_request_id)

    @api.depends('amendment_request_id')
    def _compute_is_amendment_request(self):
        for record in self:
            record.is_amendment_request = bool(record.amendment_request_id)

    @api.depends('contract_id')
    def _compute_is_contract(self):
        for record in self:
            record.is_contract = bool(record.contract_id)
    
    @api.depends('amendment_id')
    def _compute_is_amendment(self):
        for record in self:
            record.is_amendment = bool(record.amendment_id)

    @api.onchange('contract_request_id', 'amendment_request_id', 'contract_id', 'amendment_id')
    def _onchange_model_fields(self):
        #to chheck active_model from context
        active_model = self.env.context.get('active_model')
        if active_model == 'contract.request':
            self.amendment_request_id = False
            self.contract_id = False
            self.amendment_id = False
        
        elif active_model == 'amendment.request':
            self.contract_request_id = False
            self.contract_id = False
            self.amendment_id = False
        
        elif active_model == 'legal.contract':
            self.contract_request_id = False
            self.amendment_request_id = False
            self.amendment_id = False
       
        elif active_model == 'legal.contract.amendment':
            self.contract_request_id = False
            self.amendment_request_id = False
            self.contract_id = False
    

    
    def action_confirm_rejection(self):
        """
        Apply refuse reason and change the state to 'rejected' for requests or to 'cancelled' for contracts/amendments
        """
        active_model = self.env.context.get('active_model')
        
        if not active_model or active_model not in ['contract.request', 'amendment.request', 'legal.contract', 'legal.contract.amendment']:
            raise UserError(_('Invalid context: Active model is missing or unsupported.'))
        
        elif active_model == 'contract.request' and self.contract_request_id:
            self.contract_request_id.write({
                'refuse_reason_id': self.refuse_reason_id.id,
                'state': 'rejected'
            })
        
        elif active_model == 'amendment.request' and self.amendment_request_id:
            self.amendment_request_id.write({
                'refuse_reason_id': self.refuse_reason_id.id,
                'state': 'rejected'
            })
        
        elif active_model == 'legal.contract' and self.contract_id:
            self.contract_id.write({
                'cancel_reason_id': self.refuse_reason_id.id,
                'state': 'cancelled'
            })
       
        elif active_model == 'legal.contract.amendment' and self.amendment_id:
            self.amendment_id.write({
                'cancel_reason_id': self.refuse_reason_id.id,
                'state': 'cancelled'
            })

        return {'type': 'ir.actions.act_window_close'}