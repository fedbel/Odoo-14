from odoo import models, fields, api, _
from odoo.tools import date_utils
from odoo.exceptions import ValidationError, UserError
from num2words import num2words
from random import randint
import logging
from odoo.tools import email_normalize
from datetime import timedelta
from dateutil.relativedelta import relativedelta

_logger = logging.getLogger(__name__)

AVAILABLE_PRIORITIES = [
    ('0', 'Low'),
    ('1', 'Normal'),
    ('2', 'Medium'),
    ('3', 'High'),
]

class LegalContract(models.Model):  
    _name = 'legal.contract'
    _inherit = ['mail.thread', 'mail.activity.mixin'] 
    _description = 'Legal Contract'
    _rec_name = "order_number"
    _order = "priority desc, id desc"
    
    active = fields.Boolean('Active', default=True)

    is_legacy = fields.Boolean('Legacy Document', tracking=True)

    legacy_reference = fields.Char('Legacy Reference', tracking=True)    

    request_id = fields.Many2one(
        'contract.request', 
        string="Contract Request", 
        help="Contract request linked to this contract.", 
        ondelete="cascade",
        readonly=True,
    )

    requesting_user_id = fields.Many2one(
        comodel_name="res.users",
        string="Requesting User",
    )
    
    allowed_user_ids = fields.Many2many(
        "res.users",
        string="Allowed Users",
        store=True, 
        readonly=False,
        tracking=True
    )

    company_id = fields.Many2one(
        'res.company', 
        default=lambda self: self.env.company, 
        ondelete='cascade'
    )

    department_id = fields.Many2one(
        "hr.department",
        string="Structure",
        required=True,
        tracking=True,
        ondelete='cascade',
    )

    order_number = fields.Char(
        string='Contract Order',
        default=lambda self: _('New'),
        readonly=True,
    )
    
    contract_type = fields.Selection(
        [
            ('sale', 'Sale'),
            ('purchase', 'Purchase'),
            # ('external', 'External Contract'),
        ],
        required=True,
        tracking=True,
    )
    
    contract_title = fields.Char(
        string="Title of Contract",
        required=True,
        tracking=True,
    )
    is_external = fields.Boolean(string='External')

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
        default='draft',
        tracking=True
    )

    review_period = fields.Integer(
        string="Review Period",
        #default=1,
        tracking=True
    )

    review_start_date = fields.Date(string="Review Start Date", readonly=True)

    review_end_date = fields.Date(
        compute='_compute_review_end_date',
        store=True
    )

    reminder_date = fields.Date(
        compute='_compute_review_reminder_date',
        store=True
    )

    gm_name = fields.Char(string='General Manager Name')
    
    template_id = fields.Many2one(
        'legal.contract.template', 
        ondelete='cascade',
        tracking=True,
    )
    # -------------------------------
    # Amount and payment fields
    # -------------------------------
    currency_id = fields.Many2one(
        'res.currency', 
        string='Currency',
        help='To get currency', 
        required=True,
        default=lambda self: self.env.company.currency_id,
        ondelete='cascade',
        tracking=True,
    )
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
    
    contract_amount = fields.Float(
        string='Untaxed Amount', 
        tracking=True)
    amount_in_letters = fields.Char(
        string="Amount in Letters",
        compute="_compute_amount_in_letters",
    )
    amount_ttc_in_letters = fields.Char(
        string="Amount in Letters",
        compute="_compute_amount_ttc_in_letters",
    )

    current_amount = fields.Float(
        string='Current Amount', 
        hekp='cumulative contractual value',
        compute='_compute_current_amount',
        store=True, 
    )
    vat = fields.Float(
        string='VAT (%)', default=0.0 )

    amount_ttc = fields.Float(
        string='Total Incl. Tax (TTC)', compute='_compute_amount_ttc', store=True, readonly=False, tracking=True)
    unit_price = fields.Monetary(string="Unit Price", min="0.0")
    
    uom_id = fields.Many2one('uom.uom', string= 'Unit of Measure')
    
    quantity = fields.Float(string="Quantity", min=0.0)

    estimated_amount = fields.Monetary('Estimated Amount', compute="_compute_estimated_amount", store=True, readonly=True)
    
    percentage_rate = fields.Float(string="Percentage", min=0.0)

    percentage_base = fields.Char(string="Percentage Base")


    service_base = fields.Text(string='Service')
    
    payment_terms = fields.Selection(
        [
            ("transfer","Transfer"),
            ("certified_check","Certified Check"),
            ("transfer_check","Transfer or Check"),
        ],
        required = True,
        tracking=True,
    )

    payment_period = fields.Integer(
        required = True,
        tracking=True,
    )
    
    contract_period = fields.Integer(string="Period of the Contract", tracking=True,)
    
    period_unit = fields.Selection(
        [
            ('Days', 'Days'),
            ('Months', 'Months'),
            ('Years', 'Years'),
        ], 
        default = "Months", help='To add recurring interval', tracking=True,
    )

    start_date = fields.Date(
        string='Start Date',
        default=lambda self: fields.Date.context_today(self),
        tracking=True
    )
    expiry_date = fields.Date(
        string='Expiry Date', 
        compute='_compute_expiry_date',
        store=True,
        readonly=False,
    )

    end_date = fields.Date(string='End Date',
                           help="End date of the contract", compute='_compute_end_date', store=True, readonly=False)

    
    notice_period = fields.Integer(
        string='Notice Period',
        help='Add expiry notice of contract in days.',
        default=60,
    )

    notice_date = fields.Date(
        string='Reminder Date', 
        compute='_compute_notice_date',
        store=True,
    )
    
    partner_id = fields.Many2one(
        'res.partner', 
        string="Partner",
        required=True,
        ondelete='cascade', 
        tracking=True,
    )
    
    effective_date = fields.Date(
        'Effective Date',
        # default = lambda self: fields.Date.context_today(self) + timedelta(days=30),
        tracking=True, 
    )

    cancellation_period = fields.Integer(
        string="Cancellation Period",
        default=15,
        tracking=True
    )
    
    contract_validation_date = fields.Date(string='Validation Date', readonly=True)


    contract_cancellation_date = fields.Date('Cancellation Date', compute='_compute_contract_cancellation_date', store=True)

    cancellation_warning_date = fields.Date('Cancellation Warning Date', compute='_compute_warning_date', store=True)

    cancellation_warning_sent = fields.Boolean(default=False)

    contract_review_ids = fields.One2many(
        'legal.contract.review', 
        'contract_id', 
        string='Review', 
        tracking=True,
    )
    priority = fields.Selection(AVAILABLE_PRIORITIES, string="Priority", default='0')
    cancel_reason_id = fields.Many2one('refuse.reason', string='Cancel Reason', tracking=True)

    contract_situation = fields.Text(string="Situation")
    contract_observation = fields.Text(string="Observation")

    # -------------------------------
    # amendment fields
    # -------------------------------
        
    amendment_ids = fields.One2many(
        'legal.contract.amendment', 
        'contract_id', 
        string='Avenants', 
        tracking=True,
    )

    legal_amendment_count = fields.Integer(
        compute='_compute_amendment_count',
        store=True,
    )
    amendment_request_ids = fields.One2many('amendment.request', 'contract_id', string='Amendment Requests')

    amendment_request_count = fields.Integer(
        compute='_compute_amendment_request_count',
        store=True,
    )

    # -------------------------------
    # version fields
    # -------------------------------
    
    version_count = fields.Integer(
        string="Version Count", compute='_compute_version_count', store=False
    )

    version_ids = fields.One2many(
        "legal.contract.version",
        "contract_id",
        string="Versions",
        copy=False,
    )
    current_version_number = fields.Integer(string="Current Version Number", default=1)

    # ------------------------------
    # annexes fields
    #-------------------------------

    annex_ids = fields.Many2many('legal.contract.annex', string="Annexes", tracking=True,)

    annex_provided = fields.Boolean(string='Annexes Provided', tracking=True,)

    comments = fields.Text(string='Feedback', help='Feedback about external contracts')
    
    
    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.request_id:
            if self.partner_id != self.request_id.contracting_party_id:
                raise UserError(_('Contract partner has to be the same as the one in the referenced request!'))

    @api.onchange('amendment_ids')
    def _onchange_amendment_ids(self):
        if self.amendment_ids:
            self._create_version()

    
    @api.onchange('request_id')
    def _onchange_request_id(self):
        if self.request_id:
            self.contract_title = self.request_id.contract_title
            self.payment_terms = self.request_id.payment_terms
            self.partner_id = self.request_id.contracting_party_id.id

    @api.depends('expiry_date', 'notice_period')
    def _compute_notice_date(self):
        for contract in self:
            if contract.expiry_date and contract.notice_period:
                contract.notice_date = fields.Date.subtract(contract.expiry_date, days=contract.notice_period)
            else:
                contract.notice_date = None

    @api.depends('contract_amount', 'vat')
    def _compute_amount_ttc(self):
        for rec in self:
            amount = rec.contract_amount or 0.0
            vat = rec.vat or 0.0
            rec.amount_ttc = amount + (amount * vat / 100)


    @api.depends('contract_amount')
    def _compute_amount_in_letters(self):
        for contract in self:
            if contract.contract_amount:
                contract.amount_in_letters = num2words((contract.contract_amount), lang='fr')
    
    @api.depends('amount_ttc')
    def _compute_amount_ttc_in_letters(self):
        for contract in self:
            if contract.amount_ttc:
                contract.amount_ttc_in_letters = num2words((contract.amount_ttc), lang='fr')
    
    @api.depends('unit_price', 'quantity')
    def _compute_estimated_amount(self):
        for rec in self:
            rec.estimated_amount  = rec.unit_price * rec.quantity

    @api.depends('amendment_ids')
    def _compute_amendment_count(self):
        for contract in self:
            contract.legal_amendment_count = len(contract.amendment_ids)
    
    @api.depends('amendment_request_ids')
    def _compute_amendment_request_count(self):
        for contract in self:
            contract.amendment_request_count = len(contract.amendment_request_ids)
    
    @api.depends('review_period','review_start_date')
    def _compute_review_end_date(self):
        for contract in self:
            if contract.review_start_date:
                if contract.review_period:
                    contract.review_end_date = date_utils.add(contract.review_start_date, days=contract.review_period)
            _logger.info("Computed review_end_date:", contract.review_end_date)

    @api.depends('review_end_date')
    def _compute_review_reminder_date(self):
        for contract in self:
            if contract.review_end_date:
                contract.reminder_date = date_utils.subtract(contract.review_end_date, days=1)
            _logger.info("Computed review_reminder_date:", contract.reminder_date)
           
    
    @api.depends('pricing_type', 'contract_amount', 'estimated_amount', 'amendment_ids', 'amendment_ids.amendment_amount', 'amendment_ids.amount_change', 'amendment_ids.state')
    def _compute_current_amount(self):
        for contract in self:
            if contract.pricing_type == 'fixed':
                base_amount = contract.contract_amount
            elif contract.pricing_type == 'unit':
                base_amount = contract.estimated_amount
            else:
                base_amount = 0.0

            # Active or expired amendments
            amendments = contract.amendment_ids.filtered(
                lambda a: a.state in ('active', 'expired') and a.amount_change
            )

            amendments_amount = sum(
                amendments.mapped('amendment_amount')
            )
            contract.current_amount = (
                base_amount + amendments_amount
            )


    @api.depends('start_date','effective_date','contract_period','period_unit')
    def _compute_expiry_date(self):
        """ Compute expiry date """
        if self.effective_date or self.start_date:
            date_start = self.effective_date or self.start_date
            contract_period = self.contract_period
            period_unit = self.period_unit

            if period_unit == 'Days':
                next_schedule = date_utils.add(date_start,
                                            days=int(contract_period))
                self.expiry_date = next_schedule
            
            elif period_unit == 'Months':
                next_schedule = date_utils.add(date_start,
                                            months=int(contract_period))
                self.expiry_date = next_schedule
            
            else:
                next_schedule = date_utils.add(date_start,
                                            years=int(contract_period))
                self.expiry_date = next_schedule

    @api.depends('expiry_date', 'amendment_ids.end_date', 'amendment_ids.state')
    def _compute_end_date(self):
        for contract in self:
            dates = []
            if contract.expiry_date:
                dates.append(contract.expiry_date)
            
            if contract.amendment_ids:
                active_amendments = contract.amendment_ids.filtered(
                    lambda a: a.state == 'active' and a.end_date
                )
                if active_amendments:
                    dates.extend(active_amendments.mapped('end_date'))
                
            contract.end_date = max(dates) if dates else False

    @api.depends("version_ids")
    def _compute_version_count(self):
        for record in self:
            record.version_count = len(record.version_ids)

    @api.depends("contract_validation_date", "cancellation_period")
    def _compute_contract_cancellation_date(self):
        for contract in self:
            if contract.contract_validation_date and contract.cancellation_period:
                contract.contract_cancellation_date = date_utils.add(contract.contract_validation_date, days=int(contract.cancellation_period))
            _logger.info("Computed contract_cancellation_date:", contract.contract_cancellation_date)

    @api.depends("contract_cancellation_date")
    def _compute_warning_date(self):
        for contract in self:
            if contract.contract_cancellation_date:
                contract.cancellation_warning_date = contract.contract_cancellation_date - relativedelta(days=3)

    def _create_version(self):
        # self.ensure_one()
        version_data = {
            'contract_id': self.id,
            'version_number': self._get_next_version_number(),
            'change_date': fields.Datetime.now(),
            'company_id': self.company_id.id,
            'department_id': self.department_id.id,
            'order_number': self.order_number,
            'contract_type': self.contract_type,
            'contract_title': self.contract_title,
            'state': self.state,
            'template_id': self.template_id.id,
            'is_external': self.is_external,
            'pricing_type': self.pricing_type,
            'contract_amount': self.contract_amount,
            'vat': self.vat,
            'amount_ttc': self.amount_ttc,
            'unit_price': self.unit_price,
            'uom_id': self.uom_id.id,
            'quantity': self.quantity,
            'percentage_rate': self.percentage_rate,
            'percentage_base': self.percentage_base,
            'service_base': self.service_base,
            'current_amount': self.current_amount,
            'payment_terms': self.payment_terms,
            'payment_period': self.payment_period,
            'contract_period': self.contract_period,
            'period_unit': self.period_unit,
            'expiry_date': self.expiry_date,
            'notice_period': self.notice_period,
            'notice_date': self.notice_date,
            'partner_id': self.partner_id.id,
            'currency_id': self.currency_id.id,
            'effective_date': self.effective_date,
            'amendment_ids': self.amendment_ids.ids if self.amendment_ids else False,
            'review_period':self.review_period,
            'priority': self.priority,
            'annex_ids': [(6, 0, self.annex_ids.ids)],
            'annex_provided': self.annex_provided,
            'cancel_reason_id': self.cancel_reason_id.id,
            'contract_situation': self.contract_situation,
            'contract_observation': self.contract_observation,
            'start_date': self.start_date,
            'expiry_date': self.expiry_date,
            'end_date': self.end_date,
            'effective_date': self.effective_date,

        }
        self.env['legal.contract.version'].create(version_data)

    def cancel_contract(self):
        _logger.info("Starting cancellation process.")
        today = fields.Date.today()
        
        contracts_to_cancel = self.search([
            ('state', '=', 'validated'),
            ('contract_cancellation_date', '<=', today),
            ('effective_date', '=', False),
        ])

        if contracts_to_cancel:
            for contract in contracts_to_cancel:
                try:
                    contract.write({'state': 'cancelled'})
                    request = self.env['contract.request'].search([('id', '=', contract.request_id.id)], limit=1)
                    request.write({'state': 'cancelled'})
                    contract.message_post(
                    body=_(
                        "This contract has been automatically cancelled because no action was taken within {} days of validation."
                        ).format(contract.cancellation_period)
                    )   
                except Exception as e:
                    _logger.error("Failed to cancel contract %s. Error: %s", contract.order_number, str(e))
        
        else:
            _logger.info("Ending cancellation process, no contracts found.")

        return
    
    def send_cancellation_warnings(self):
        today = fields.Date.today()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        
        contracts_to_warn = self.search([
            ('state', '=', 'validated'),
            ('cancellation_warning_sent', '=', False),
            ('cancellation_warning_date', '=', today),
            ('effective_date', '=', False),
        ])
        odoobot = self.env.ref('base.partner_root')
        legal_users = self.env.ref('clm.group_legal_manager').users
        for contract in contracts_to_warn:
            try:
                requesting_user_email = email_normalize(contract.request_id.user_id.work_email or "")

                if not requesting_user_email:
                    _logger.warning("No email for requester in contract %s", contract.order_number)
                    continue

                template = self.env.ref('clm.email_template_contract_cancellation_warning', raise_if_not_found=False)
                if template:
                    email_values = {
                        'email_from': odoobot.email,
                        'email_to': requesting_user_email,
                        'email_cc': ','.join([user.work_email for user in legal_users if user.work_email]),
                    }
                    template.sudo().send_mail(contract.id, force_send=True, email_values=email_values)
                else:
                    _logger.warning("Email template 'clm.email_template_contract_cancellation_warning' not found.")

                _logger.info("Warning sent for contract: %s", contract.order_number)
                    

                contract.cancellation_warning_sent = True

                contract.message_post(body=_(
                    "A warning email has been sent. This contract will be cancelled in 3 days if no action is taken."
                ))
            except Exception as e:
                _logger.error("Failed to send cancellation warning for contract %s: %s", contract.order_number, str(e))
        
    def activate_contracts(self):
        _logger.info("Starting the process to activate contracts.")
        today = fields.Date.today()

        validated_contracts = self.search([
            ('state', '=', 'validated'),
            ('effective_date', '<=', today),
        ])


        if validated_contracts:
            for contract in validated_contracts:
                try:
                    contract.write({'state': 'active'})
                    _logger.info("Internal contract %s activated.", contract.order_number)
                except Exception as e:
                    _logger.error("Failed to activate internal contract %s. Error: %s", contract.order_number, str(e))
            _logger.info("Contract activation process completed.")
        else:
            _logger.info("Ending contract activation process")


    
    def _get_next_version_number(self):
        last_version = self.env['legal.contract.version'].search(
            [('contract_id', '=', self.id)], limit=1, order='version_number desc')
        return (last_version.version_number if last_version else 0) + 1


    def deactivate_expired_contracts(self):
        _logger.info("Starting the process to deactivate expired contracts.")
        today = fields.Date.today()

        contracts_to_expire = self.search([
            ('state', '=', 'active'),
            ('end_date', '<=', today),
            ('end_date', '!=', False),
        ])

        if contracts_to_expire:
            for contract in contracts_to_expire:
                try:
                    contract.write({'state': 'expired'})
                    _logger.info("Contract %s set to expired state (end date reached).", contract.order_number)
                except Exception as e:
                    _logger.error(
                        "Failed to set contract %s to expired. Error: %s",
                        contract.order_number, str(e)
                    )
        else:
            _logger.info("No contracts to deactivate. Process completed.")

    

    def _notify_users_on_notice_date(self):  
        today = fields.Date.today()
        contracts = self.search([('notice_date', '=', today)])

        if contracts:
            legal_users = self.env.ref('clm.group_legal_manager').users

            if legal_users:
                odoobot = self.env.ref('base.partner_root')
                
                for contract in contracts:
                    template = self.env.ref('clm.email_template_contract_notice_date', raise_if_not_found=False)
                    requesting_user_email = email_normalize(contract.request_id.user_id.work_email or "")
                    if template:
                        email_values = {
                            'email_from': odoobot.email,
                            'email_to': requesting_user_email,
                            'email_cc': ','.join([user.work_email for user in legal_users if user.work_email]),
                        }
                        try:
                            template.sudo().send_mail(contract.id, force_send=True, email_values=email_values)
                            _logger.info("Notification sent for contract: %s", contract.order_number)
                        except Exception as e:
                            _logger.error("Failed to send notification for contract: %s. Error: %s", contract.order_number, str(e))
            else:
                _logger.info("No users found in the legal manager group.")
        else:
            _logger.info("No contracts found with today's notice date.")

    # notify users before review period end date
    def _review_period_exceeding_soon_alert(self):
        _logger.info("Starting notification process.")
        
        today = fields.Date.today()

        contracts = self.search(
            [
                ('state', '=', 'review'),
                ('reminder_date', '=', today)
            ]
        )

        if contracts and len(contracts) > 0:
            dg_dep_id = int(self.env['ir.config_parameter'].sudo().get_param('clm.gm_department_id', 0))
            djur_dep_id = int(self.env['ir.config_parameter'].sudo().get_param('clm.legal_department_id', 0))

            gm_mail = self.env['hr.department'].browse(dg_dep_id).manager_id.work_email if dg_dep_id else ""
            djur_manager_mail = self.env['hr.department'].browse(djur_dep_id).manager_id.work_email if djur_dep_id else ""

            base_email_cc_normalized = {email_normalize(email) for email in [djur_manager_mail, gm_mail] if email}
            email_cc = base_email_cc_normalized.copy()
    
            odoobot = self.env.ref('base.partner_root')

            for contract in contracts:
                manager_email = email_normalize(contract.request_id.user_id.employee_id.parent_id.work_email or "")
                requesting_user_email = email_normalize(contract.request_id.user_id.work_email or "")

                if manager_email:
                    email_cc.add(manager_email)

                template = self.env.ref('clm.email_template_contract_review_ending', raise_if_not_found=False)
                if template:
                    email_values = {
                        'email_from': odoobot.email,
                        'email_to': requesting_user_email,
                        'email_cc': ','.join(email_cc),
                    }
                    try:
                        template.sudo().send_mail(contract.id, force_send=True, email_values=email_values)
                    except Exception as e:
                        _logger.error(f"Error occurred while sending email for contract {contract.order_number}: {e}")
        else:
            _logger.info("No contracts found.")


    def _cancel_contracts_with_expired_review(self):
        today = fields.Date.today()
        contracts = self.search([
            ('state', '=', 'review'),
            ('review_end_date', '<', today)
        ])
        if contracts and len(contracts) > 0:
            for contract in contracts:
                contract.write({'state': 'cancelled'})
                contract.message_post(
                    body=_(
                        "The contract has been automatically cancelled since the review end date was exceeded, and no action was taken."
                    )
                )
        else:
            _logger.info("No contracts found, ending cancellation process.")



        
    @api.model
    def create(self, vals):
        if vals.get('order_number', _('New')) == _('New'):
            vals['order_number'] = self.env['ir.sequence'].next_by_code('legal.contract') or _('New')
        dg_dep_id = int(self.env['ir.config_parameter'].sudo().get_param('clm.gm_department_id', 0))
        vals['gm_name'] = self.env['hr.department'].browse(dg_dep_id).manager_id.name if dg_dep_id else ""

        record = super(LegalContract, self).create(vals)
        record._create_version()
        return record

    
    def write(self, vals):
        for record in self:
            result = super(LegalContract, self).write(vals)
            record._create_version()
        return result


    
    def unlink(self):
        for contract in self:
            if contract.state == 'active':
                raise UserError(_("Contracts in active state cannot be deleted. Please archive or cancel them instead."))
        return super(LegalContract, self).unlink()

    
    @api.constrains('order_number')
    def _check_unique_order_number(self):
        for record in self:
            if self.sudo().search([('order_number', '=', record.order_number), ('id', '!=', record.id)]):
                raise ValidationError(_("Order Number must be unique!"))

    @api.constrains('review_period')
    def _check_review_period(self):
        for rec in self:
            if rec.review_period <= 0:
                raise ValidationError(_("Review period must be greater than 0."))
    
    @api.constrains('contract_amount')
    def _check_contract_amount(self):
        for rec in self:
            if rec.pricing_type == 'fixed' and rec.contract_amount <= 0.0:
                raise ValidationError(_("Contract Amount must be greater than 0."))
   
    @api.constrains('percentage_rate')
    def _check_percentage_rate(self):
        for rec in self:
            if rec.pricing_type == 'percentage' and rec.percentage_rate <= 0.0:
                raise ValidationError(_("Percentage rate must be greater than 0."))
   
    @api.constrains('unit_price')
    def _check_unit_price(self):
        for rec in self:
            if rec.pricing_type == 'unit' and rec.unit_price <= 0.0:
                raise ValidationError(_("Unit price rate must be greater than 0."))
        
    @api.constrains('payment_period')
    def _check_payment_period(self):
        for rec in self:
            if rec.payment_period <=0:
                raise ValidationError(_("Payment Period must be greater than 0."))
    
    @api.constrains('contract_period')
    def _check_contract_period(self):
        for rec in self:
            if rec.contract_period <= 0 :
                raise ValidationError(_("Contract Period must be greater than 0."))
    

    def action_notify_participants(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        odoobot = self.env.ref('base.partner_root')
        for rec in self:
            if not rec.allowed_user_ids:
                continue

            contract_url = f"{base_url}/web#id={rec.id}&model={self._name}"

            for user in rec.allowed_user_ids:
                # already_notified = self.env['mail.message'].search([
                #     ('model', '=', rec._name),
                #     ('res_id', '=', rec.id),
                #     ('message_type', '=', 'comment'),
                #     ('subject', '=', f"Contract Review - {rec.order_number}"),
                #     ('email_from', 'ilike', user.work_email),
                # ], limit=1)

                # if already_notified:
                #     continue

                email_values = {
                    'email_from': odoobot.email,
                    'email_to': user.work_email,
                    'subject': f"Contract Review - {rec.order_number}",
                    'body_html': f"""
                        <p>Dear {user.name},</p>
                        <p>
                            You have been added as a participant to review the contract entitled 
                            <strong>{rec.contract_title}</strong>.<br/>
                            Kindly submit your comments before <strong>{rec.review_end_date.strftime('%d-%m-%Y')}</strong>.
                        </p>
                        <a href="{contract_url}" style="
                            display: inline-block;
                            background-color: #875a7b;
                            color: #fff;
                            padding: 8px 16px;
                            text-decoration: none;
                            border-radius: 5px;
                            font-weight: bold;">
                            View Contract
                        </a>
                        <p>Best regards,</p>
                    """
                }

                try:
                    self.env['mail.mail'].sudo().create(email_values).send()
                except Exception as e:
                    _logger.error(
                        f"Error notifying {user.name} for contract {rec.order_number}: {e}"
                    )

    
    def action_request_change(self):
        self.message_post(
                body=_("Contract set back to draft following a change request."),
                message_type='notification'
            )
        return self.write({'state': 'draft'})
    
    def action_contract_draft(self):
        return self.write({'state': 'draft'})
    
    def action_contract_active(self):
        return self.write({'state': 'active'})
    
    def action_reopen_contract(self):
        if self.state != 'validated' :
            raise ValidationError(_("Only validated contracts can be reopened."))
        self.write({'state': 'reopened'})
        self.message_post(body=_("The contract has been reopened for modifications."))
    
    def action_send_for_review(self):
        self.review_start_date = fields.Date.today()
        self._compute_review_end_date()
        odoobot = self.env.ref('base.partner_root')
        
        if self.requesting_user_id and self.requesting_user_id not in self.allowed_user_ids :
            self.activity_schedule(
                    'mail.mail_activity_data_todo', 
                    self.review_end_date, 
                    user_id=self.requesting_user_id.id,
                    summary=_('Contract Draft Review. '),
                    note=_('Kindly review the contract for further validation'),
                    )
        
        if self.allowed_user_ids:
            for user in self.allowed_user_ids:
                self.activity_schedule(
                    'mail.mail_activity_data_todo', 
                    self.review_end_date, 
                    user_id=user.id,
                    summary=_('Contract Draft Review.'),
                    note=_('Kindly review the contract for further validation.'))
        
        legal_users = self.env.ref('clm.group_legal_manager').users
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        contract_url = f"{base_url}/web#id={self.id}&model={self._name}"
            
        try:
            email_values = {
                'subject': f"Contract draft review - {self.order_number}",
                'email_from': odoobot.email,
                'email_to': self.requesting_user_id.work_email,
                'email_cc': ','.join([user.work_email for user in legal_users if user.work_email and user.work_email != self.requesting_user_id.work_email]),
                'body_html': f"""
                    <p>Dear {self.requesting_user_id.name},</p>
                    <p>Please review the draft for the contract titled '<strong>{self.contract_title}</strong>'.</p>
                    <p>If no action is taken by the <strong>{self.review_end_date}</strong>, the drat will be automatically validated.</p>
                    <p>
                        <a href="{contract_url}" style="
                            display: inline-block;
                            background-color: #875a7b;
                            color: #fff;
                            padding: 8px 16px 8px 16px;
                            text-decoration: none;
                            border-radius: 5px;
                            font-weight: bold;">
                            View Contract
                        </a>
                    </p>
                    <p>Best regards.</p>
                    
                """,
                'state': 'outgoing',
            }
        
        
            self.env['mail.mail'].sudo().create(email_values).send()
        except Exception as e:
            _logger.error("Failed to send review notification for the amendment %s: %s", self.order_number, str(e))

        return self.write({'state': 'review'})
    
       
        
    
    def action_contract_validation(self,force_validate=False):
        if not force_validate:
            if self.annex_ids and not self.annex_provided:
                raise ValidationError(_("Please make sure annexes are provided before validating the contract!"))
            if self.department_id != self.env.user.department_id:
                raise ValidationError(_("Draft could only be validated by members of the structure:  %s", self.department_id.name))
            
        self.contract_validation_date = fields.Date.today()
        return self.write({'state': 'validated'})
    
    def action_contract_cancelled(self):
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Cancel Reason'),
            'res_model': 'legal.refuse.reason',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
                'active_model': self._name 
                },
        }
    


    def action_request_reject(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Refuse Reason'),
            'res_model': 'legal.refuse.reason',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_contract_request_id': self.id,
                'active_model': self._name 
                },
        }
    
    
    def action_create_amendment_request(self):
        context = {
            'default_department_id': self.department_id.id,
            'default_contract_id': self.id,
            'default_end_date': self.expiry_date + timedelta(days = 365),
        }

        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Amendment Request',
            'res_model': 'amendment.request',
            'view_mode': 'form',
            'view_type': 'form',
            'context': context,
            'target': 'current',
        }
    
    def action_view_versions(self):
        self.ensure_one()
        return {
            "contract_title": _("Contract Versions"),
            'type': 'ir.actions.act_window',
            'name': 'Legal Contract Versions',
            'view_mode': 'tree,form',
            'res_model': 'legal.contract.version',
            'domain': [('contract_id', '=', self.id)],
            'context': {'default_contract_id': self.id, 'create': False},
            "target": "current",
        }  

class ContractAnnex(models.Model):
    _name = "legal.contract.annex"
    _description = "Contract Annex"

    def _get_default_color(self):
        return randint(1, 11)

    name = fields.Char("Tag Name", required=True)
    color = fields.Integer(string='Color Index', default=_get_default_color)
    