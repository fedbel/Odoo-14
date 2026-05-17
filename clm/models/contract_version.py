from odoo import fields, models, api, _
from odoo.exceptions import UserError

AVAILABLE_PRIORITIES = [
    ('0', 'Low'),
    ('1', 'Normal'),
    ('2', 'Medium'),
    ('3', 'High'),
]
class ContractVersion(models.Model):
    _name = "legal.contract.version"
    _description = "Contract Version"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "name"

    name = fields.Char(
        string="Name", 
        compute="_compute_name", 
        store=True
    )
    
    version_number = fields.Integer(
        string="Version Number", 
        required=True
    )

    contract_id = fields.Many2one(
        "legal.contract",
        auto_join=True, 
        index=True, 
        ondelete="cascade", 
        required=True)
    
    change_date = fields.Datetime(
        string="Change Date",
        required=True,
    )

    user_id = fields.Many2one(
        comodel_name="res.users",
        string="User",
        index=True,
        default=lambda self: self.env.user,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Structure",
        tracking=True,
        ondelete='cascade',
    )
    is_external = fields.Boolean()

    company_id = fields.Many2one(
        'res.company',
        ondelete='cascade'
    )
    
    order_number = fields.Char(
        string='Contract Order', 
    )

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('review', 'Review'),
            ('reopened', 'Reopened'),
            ('validated', 'Validated'),
            ('active', 'Active'),
            ('expired', 'Expired'),
            ('cancelled', 'Cancelled'),
        ],
        string='State',
    )

    
    contract_type = fields.Selection(
        [
            ('sale', 'Sale'),
            ('purchase', 'Purchase')
        ], 
    )

    review_period = fields.Integer(
        string="Review Period",
    )

    
    contract_title = fields.Char()
    
    
    template_id = fields.Many2one(
        'legal.contract.template', 
        ondelete='cascade',
    )

    
    start_date = fields.Date(
        string='Start Date',
    )
    expiry_date = fields.Date(
        string='Expiry Date', 
    )

    end_date = fields.Date(string='End Date',
                           help="End date of the contract")
    # -------------------------------
    # Amount and payment fields
    # -------------------------------
    pricing_type = fields.Selection([
        ('fixed', 'Fixed Amount'),
        ('percentage', 'Percentage Based'),
        ('unit', 'Unit Based'),
        ('service', 'Service Based'),
    ],
        default="fixed",
        string='Pricing Type',
        required=True,
        tracking=True,)
    
    contract_amount = fields.Float()
    
    vat = fields.Float()
    
    amount_ttc = fields.Float()
    
    current_amount = fields.Float()
    
    currency_id = fields.Many2one(
        'res.currency',
        ondelete='cascade',
    )
    unit_price = fields.Monetary(string="Unit Price", min="0.0")
    
    uom_id = fields.Many2one('uom.uom', string= 'Unit of Measure')
    
    quantity = fields.Float(string="Quantity", min=0.0)

    estimated_amount = fields.Monetary('Estimated Amount', compute="_compute_estimated_amount", store=True, readonly=True)
    
    percentage_rate = fields.Float(string="Percentage", min=0.0)

    percentage_base = fields.Char(string="Percentage Base")


    service_base = fields.Text(string='Service')

    payment_terms = fields.Selection(
        related = 'contract_id.payment_terms',
        store = True,
    )
    payment_period = fields.Integer()
        
    contract_period = fields.Integer()
    
    period_unit = fields.Selection(
        related='contract_id.period_unit',
        store=True,
    )

    delivery_time = fields.Char(
        string='Delivery'
    )
    expiry_date = fields.Date()
    
    notice_period = fields.Integer()

    notice_date = fields.Date()
    
    partner_id = fields.Many2one(
        'res.partner', 
        ondelete='cascade', 
    )
    date = fields.Date(
        string='Date',
        default=fields.Date.context_today,
    )
    
    effective_date = fields.Date(
        'Effective Date'
    )
    # -------------------------------
    # avenant fields
    # -------------------------------
    amendment_ids = fields.One2many(
        'legal.contract.amendment', 
        'contract_version_id', 
        string='Avenants', 
        tracking=True,
    )
    
    priority = fields.Selection(AVAILABLE_PRIORITIES, "Priority", default='0')

    annex_ids = fields.Many2many('legal.contract.annex', string="Annexes", tracking=True,)

    annex_provided = fields.Boolean(string='Annexes Provided', tracking=True,)

    cancel_reason_id = fields.Many2one('refuse.reason', string='Cancel Reason', tracking=True)

    contract_situation = fields.Text(string="Situation", tracking=True)
    
    contract_observation = fields.Text(string="Observation", tracking=True)


    @api.depends("contract_id.contract_title", "version_number")
    def _compute_name(self):
        for record in self:
            record.name = "{} - {}".format(
                record.contract_id.contract_title, record.version_number
            )
    
    def view_contract_version_button(self):
        return {
            'type':'ir.actions.act_window',
            'name':self.name,
            'res_model':'legal.contract.version',
            'view_mode':'form',
            'view_id':self.env.ref('clm.view_legal_contract_version_form').id,
            'target':'current',
            'res_id':self.id
        }