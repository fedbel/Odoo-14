from odoo import models, fields, api, _
from odoo.exceptions import UserError

class LegalContractTemplate(models.Model):
    _name = 'legal.contract.template'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Custom legal contract template.'

    contract_ids = fields.One2many(
        'legal.contract',
        'template_id',
        string="Associated Contracts"
    )
    name = fields.Char(required=True)

    template_type = fields.Selection([
        ('sale', 'Sale'),
        ('purchase', 'Purchase'),
        # ('external', 'External'),
        ('amendment', 'Amendment'),
    ], required=True)

    template_field_id = fields.Many2one(
        'legal.contract.template.fields', 
        string='Field to add', 
        domain="[('template_type','=', template_type)]",
        ondelete='cascade',
    )

    template = fields.Html(
        tracking=True, 
    )

    template_version_ids = fields.One2many(
        'legal.template.version',
        'template_id',
        string="Template Versions",
        readonly=True
    )
    
     
    version_count = fields.Integer(string="Version Count", compute='_compute_template_version_ids_count', store=False)

    def _get_next_version_number(self):
        last_version = self.env['legal.template.version'].search(
            [('template_id', '=', self.id)], limit=1, order='version_number desc')
        return (last_version.version_number if last_version else 0) + 1

    def add_legal_contract_field(self):
        self.template = self.template + \
            '{' + self.template_field_id.name + \
            '}' if self.template else self.template
        
    def _create_version(self):
        version_data = {
            'template_id': self.id,
            'version_number': self._get_next_version_number(),
            'template': self.template,
        }
        self.env['legal.template.version'].create(version_data)

    @api.depends("template_version_ids")
    def _compute_template_version_ids_count(self):
        for record in self:
            record.version_count = len(record.template_version_ids)
    
    @api.model
    def create(self, vals):
        record = super(LegalContractTemplate, self).create(vals)
        record._create_version()
        return record

    def write(self, vals):
        for record in self:
            active_contracts = record.contract_ids.filtered(lambda c: c.state == 'active')
            if active_contracts:
                raise UserError(_("This template cannot be edited because it is associated with active contracts."))
            result = super(LegalContractTemplate, record).write(vals)
            record._create_version()
        return result
    
    def unlink(self):
        for record in self:
            active_contracts = record.contract_ids.filtered(lambda c: c.state == 'active')
            if active_contracts:
                raise UserError(_("This template cannot be deleted because it is associated with active contracts."))
        return super(LegalContractTemplate, self).unlink()
    
    def action_view_template_versions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Template Versions',
            'view_mode': 'tree,form',
            'res_model': 'legal.template.version',
            'domain': [('template_id', '=', self.id)],
            'context': {'default_template_id': self.id},
        }


class LegalContractTemplateFields(models.Model):
    _name = 'legal.contract.template.fields'
    _description = 'Fields to insert in custom contract template'
    _order = 'sequence'

    name = fields.Char(required=True)
    field_name = fields.Char(required=True)
    template_type = fields.Selection(
        [
        ('sale', 'Sale'),
        ('purchase', 'Purchase'),
        # ('external', 'External'),
        ('amendment', 'Amendment'),
        ],
        required=True)
    description = fields.Text()
    sequence = fields.Integer()


class TemplateVersion(models.Model):
    _name = 'legal.template.version'
    _description = 'Legal Template Version'
    _rec_name = "change_date"

    template_id = fields.Many2one('legal.contract.template', ondelete='cascade', required=True, string="Template")
    version_number = fields.Integer(string="Version Number", required=True)
    change_date = fields.Datetime(string="Change Date", default=fields.Datetime.now, required=True)
    user_id = fields.Many2one('res.users', string="Changed By", default=lambda self: self.env.user, required=True)
    template = fields.Html(string="Template", required=True)